# The Low Republic wiki: notes for Claude sessions

A minimalist, dark, Wikipedia-like wiki for The Low Republic, a Star Wars alternate universe. Live at https://thelowrepublic.github.io/.

- Articles: Markdown with YAML front matter in `ARTICLES/`. The spec is `ARTICLES/_FORMAT.md`.
- Pictures: `ARTWORKS/`. Artists are recorded in `ARTWORKS/art_credits_links.txt` (Windows line endings).
- Site code: `WIKI-SITE/` (`build.py`, `templates/`, `static/`, `tests/`). Decisions: `WIKI-SITE/GAMEPLAN.md`.
- Story reference: `ARTICLES/_reference/the-entire-history.md`.
- Every push to `main` builds, tests and publishes the site.

## Writing style (authors' rules)

**Write plainly and clearly, like a normal wiki.** Say things directly, in as few words as needed, the way the authors write. No literary flourishes, aphorisms, rhetorical build-ups or sentences that circle around the point.

- Not: "Crimson Dawn is the Collective's trading arm and its main source of money, and trade is the least of what it does. It is also how the Collective listens and how it grows."
- But: "Crimson Dawn is the Collective's trading arm and main source of income, as well as its espionage and recruitment branch."

Also:
- Do not end paragraphs with pointers such as "X has never said / confirmed / denied it". State the facts and let the reader draw the conclusion.
- British spelling. No em dashes. Single quotes for terms and quoted phrases.
- Past tense for events, present tense for the state of things at the end of 2 ABY (the story's present).
- When the authors supply their own text, fix only grammar and spelling and keep their wording. Suggest other changes separately.

## Working with the authors

- Show drafts in chat first. Commit and publish only after the authors approve.
- Pull `main` before starting; the authors also edit the wiki directly.
- Articles on `main` have `status: approved`. Set it when publishing a new article.
- Keep Windows (CRLF) line endings in files that already have them.
- Check every change: `cd WIKI-SITE && python3 build.py && python3 tests/check_site.py && python3 -m unittest discover -s tests`.
