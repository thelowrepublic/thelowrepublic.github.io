"""Unit tests for the generator (WIKI-SITE/build.py). They read the real articles
but write nothing to the repository.

    python -m unittest discover -s WIKI-SITE/tests
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import build  # noqa: E402

CONFIG = yaml.safe_load((HERE / "config.yml").read_text(encoding="utf-8"))
_TMP = tempfile.TemporaryDirectory()
SITE = build.Site(CONFIG, Path(_TMP.name))
SITE.load()


def env(where="test"):
    return {"root": "../../", "where": where, "links": []}


def article(body: str, **meta) -> build.Article:
    """An article read from a temporary file, as the build would read it."""
    front = {"title": "Test Article", "category": "faction", "tier": "short", "batch": 0,
             "status": "draft", "sources": [], "canon": False}
    front.update(meta)
    path = Path(_TMP.name) / "test-article.md"
    path.write_text("---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n" + body, encoding="utf-8")
    return build.read_article(path)


class Names(unittest.TestCase):
    def test_slugs_follow_the_format(self):  # the examples in _FORMAT.md section 1
        for title, slug in [("The Death of Palpatine", "the-death-of-palpatine"),
                            ("Padmé Amidala", "padme-amidala"), ("Do'Kass", "dokass"),
                            ("Salacious B. Crumb", "salacious-b-crumb"), ("Yavin 4", "yavin-4")]:
            self.assertEqual(build.title_slug(title), slug)

    def test_every_file_is_named_after_its_title(self):
        for art in SITE.articles.values():
            self.assertEqual(build.title_slug(art.title), art.slug, art.path.name)

    def test_anchors(self):
        self.assertEqual(build.anchor("The schism, 14–8 BBY"), "the-schism-14-8-bby")
        self.assertEqual(build.anchor("Ko Sai's procedure"), "ko-sais-procedure")
        self.assertEqual(build.unique_anchors(["Aftermath", "Aftermath"]), ["aftermath", "aftermath-2"])

    def test_redirect_slugs_are_url_safe(self):
        self.assertEqual(build.url_slug("Yavin 4 dig"), "yavin-4-dig")
        self.assertEqual(build.url_slug("Agent 0006"), "agent-0006")


class Reading(unittest.TestCase):
    def test_windows_line_endings_and_trailing_spaces(self):
        art = article("Lead.  \r\n\r\n## Section \r\n\r\nText.\r\n")
        self.assertEqual(art.headings, [(2, "Section", "section")])
        self.assertNotIn("\r", art.body)

    def test_all_articles_parse(self):
        # every article file is read (counted from the folders, so new articles never break this)
        files = [p for folder in build.FOLDERS.values() for p in (build.ARTICLES / folder).glob("*.md")
                 if not p.name.startswith("_")]
        self.assertEqual(len(SITE.articles), len(files))

    def test_the_masterdoc_is_not_a_page(self):
        # The Entire History is kept in ARTICLES/_reference/ for the authors only
        self.assertNotIn("The Entire History", SITE.articles)


class WikiLinks(unittest.TestCase):
    def render(self, text):
        e = env()
        return SITE.inline(text, e), e

    def test_plain_and_piped(self):
        out, _ = self.render("[[Maul]] and [[Maul|the warlord]]")
        self.assertIn('<a href="../../wiki/maul/">Maul</a>', out)
        self.assertIn('<a href="../../wiki/maul/">the warlord</a>', out)

    def test_section_link_shows_the_section(self):
        out, _ = self.render("[[The Death of Palpatine#The escape of Maul]]")
        self.assertIn('href="../../wiki/the-death-of-palpatine/#the-escape-of-maul"', out)
        self.assertIn("The Death of Palpatine § The escape of Maul", out)

    def test_escaped_pipe_in_a_table_cell(self):
        out, _ = self.render(r"[[Maul\|the warlord]]")
        self.assertIn(">the warlord</a>", out)

    def test_unknown_title_is_a_red_link_and_a_warning(self):
        before = len(SITE.warnings)
        out, _ = self.render("[[Nobody At All]]")
        self.assertIn('class="redlink"', out)
        self.assertEqual(len(SITE.warnings), before + 1)
        del SITE.warnings[before:]


class Body(unittest.TestCase):
    def test_hatnote(self):
        art = article("Lead.\n\n## History\n\n*Main article: [[Maul]]*\n\nText.\n")
        html = SITE.render_body(art, env(art.title))
        self.assertIn('<div class="hatnote" role="note">Main article: <a href="../../wiki/maul/">Maul</a></div>', html)

    def test_image_block_moves_to_the_top_of_the_section_it_closes(self):
        art = article("Lead.\n\n## First\n\n*Main article: [[Maul]]*\n\nOne.\n\nTwo.\n\n"
                      "```image\nimage: \"maul.jpg\"\nimage_caption: \"\"\nartwork_author: \"\"\n"
                      "artwork_author_link: \"\"\n```\n\n## Second\n\nThree.\n")
        html = SITE.render_body(art, env(art.title))
        figure, hatnote, second = html.index("<figure"), html.index('class="hatnote"'), html.index('id="second"')
        self.assertLess(hatnote, figure)  # after the heading and its hatnote...
        self.assertLess(figure, html.index("<p>One.</p>"))  # ...before the section's text
        self.assertLess(figure, second)  # and never beside the next section

    def test_default_and_unknown_credits(self):
        e = env()
        official = SITE.image_box({"image": "maul.jpg", "artwork_author": ""}, e, "alt", "figure")
        unknown = SITE.image_box({"image": "ilai-vess.jpg", "artwork_author": ""}, e, "alt", "figure")
        named = SITE.image_box({"image": "maul.jpg", "artwork_author": "A", "artwork_author_link": "https://a.example"}, e, "alt", "figure")
        self.assertIn("Artwork by " + CONFIG["default_artwork_author"], official)
        self.assertIn("Artwork by " + CONFIG["unknown_artist_label"], unknown)
        self.assertIn('Artwork by <a href="https://a.example"', named)

    def test_canon_tag_on_background(self):
        art = article("Lead.\n\n## Background\n\nCanon text.\n", canon=True)
        self.assertIn('class="tag"', SITE.render_body(art, env(art.title)))


class FootOfArticle(unittest.TestCase):
    def test_no_in_the_history_box(self):
        # removed at the authors' request (4 November 2026); sources stay in the front matter only
        html = SITE.render_article(SITE.articles["Maul"])
        self.assertNotIn("history-box", html)
        self.assertNotIn("In the history", html)

class Text(unittest.TestCase):
    def test_first_sentence(self):
        self.assertEqual(build.first_sentence("Born c. 30 BBY in the Core, she rose. Then she fell."),
                         "Born c. 30 BBY in the Core, she rose.")

    def test_search_text_drops_images_and_headings(self):
        html = '<p><a href="x">Dathomir</a>.</p><h2 id="a">Heading</h2><figure><figcaption>Artwork by Y</figcaption></figure><p>End</p>'
        self.assertEqual(build.search_text(html), "Dathomir. End")

    def test_sort_ignores_a_leading_the(self):
        self.assertEqual(build.sort_key(SITE.articles["The Galactic Republic"]), "galactic republic")

    def test_svg_size(self):
        self.assertEqual(build.svg_size(build.ARTWORKS / "the-galactic-republic.svg"), (600, 600))


class MainPage(unittest.TestCase):
    def test_the_map_is_credited(self):
        html = SITE.render_article(SITE.articles["Main Page"])
        credit = CONFIG["main_page"]["map"]["artwork_author"]
        self.assertTrue(credit)
        self.assertIn(f'<figcaption><span class="credit">Artwork by {credit}</span></figcaption>', html)


class Lists(unittest.TestCase):
    def test_no_article_is_hidden(self):
        # the authors dropped the hidden-article rule for Vesk Tolloran (25 November 2026)
        self.assertEqual(SITE.hidden, set())
        self.assertIn("Vesk Tolloran", {a.title for a in SITE.listed()})

    @staticmethod
    def hiding(title, on_category_page):
        """A site with one article hidden: the setting still works if it is ever used again."""
        site = build.Site({**CONFIG, "hidden": [title], "hidden_on_category_pages": on_category_page},
                          Path(_TMP.name))
        site.load()
        return site

    def test_hidden_articles_are_not_listed(self):
        site = self.hiding("Vesk Tolloran", False)
        self.assertNotIn("Vesk Tolloran", {a.title for a in site.listed()})
        self.assertNotIn("vesk-tolloran", site.render_category("character"))

    def test_hidden_articles_can_stay_on_their_category_page(self):
        site = self.hiding("Vesk Tolloran", True)
        self.assertIn('href="../../wiki/vesk-tolloran/"', site.render_category("character"))
        self.assertNotIn("vesk-tolloran", site.render_category("faction"))

    def test_salacious_b_crumb_is_an_easter_egg(self):
        # authors' instruction, 2 December 2026: off the Characters page and out of search,
        # but random article can still open him and other pages may link to him
        self.assertIn("Salacious B. Crumb", SITE.unlisted)
        self.assertNotIn('href="../../wiki/salacious-b-crumb/"', SITE.render_category("character"))
        self.assertIn("Salacious B. Crumb", {a.title for a in SITE.listed()})  # the random/ pool



class SurpriseLink(unittest.TestCase):
    # authors' idea, 2 December 2026: one click in a thousand opens Salacious B. Crumb
    def test_the_setting_reaches_every_page(self):
        html = SITE.render_page("Test", "../../", "<p>Text.</p>")
        self.assertEqual(CONFIG["surprise_link"]["article"], "Salacious B. Crumb")
        self.assertIn('data-surprise="../../wiki/salacious-b-crumb/"', html)
        self.assertIn(f'data-surprise-chance="{float(CONFIG["surprise_link"]["chance"]):g}"', html)

    def test_a_wrong_article_or_no_chance_turns_it_off(self):
        for cfg, warns in (({"article": "Nobody", "chance": 0.001}, True),
                           ({"article": "Salacious B. Crumb", "chance": 0}, False),
                           ({"article": "Salacious B. Crumb", "chance": 5}, True)):
            site = build.Site({**CONFIG, "surprise_link": cfg}, Path(_TMP.name))
            site.load()
            self.assertNotIn("data-surprise", site.render_page("Test", "../../", "<p>Text.</p>"))
            self.assertEqual(any("surprise_link" in w for w in site.warnings), warns)


class PageTransition(unittest.TestCase):
    def test_the_setting_reaches_every_page(self):
        html = SITE.render_page("Test", "../../", "<p>Text.</p>")
        self.assertIn('data-transition="record"', html)
        self.assertIn(f'--tr-time: {float(CONFIG["page_transition_seconds"]):g}s', html)
        self.assertIn('class="anim-switch"', html)

    def test_none_or_a_wrong_value_turns_it_off(self):
        for value in ("none", "spin"):
            site = build.Site({**CONFIG, "page_transition": value}, Path(_TMP.name))
            html = site.render_page("Test", "../../", "<p>Text.</p>")
            self.assertNotIn("data-transition", html)
            self.assertNotIn("anim-switch", html)
            self.assertEqual(bool(site.warnings), value == "spin")

    def test_seconds_out_of_range_fall_back(self):
        site = build.Site({**CONFIG, "page_transition_seconds": 9}, Path(_TMP.name))
        self.assertEqual(site.chrome("../../")["transition_seconds"], "0.4")
        self.assertTrue(site.warnings)


if __name__ == "__main__":
    unittest.main()
