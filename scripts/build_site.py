"""Build the project website into site/: the study on one page, and the memo.

The page reads README.md, so the site and the README never disagree. Links to
files the site does not publish (docs, results, scripts, src, tests) are pointed
at GitHub instead, so nothing on the page 404s. The decision memo is published
as its own page from docs/memo.md. Run with `python scripts/build_site.py` and
open site/index.html; GitHub Actions runs the same script on every push to main.
"""

import html
import re
import shutil
from pathlib import Path

import mistune

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
REPO_URL = "https://github.com/ai-with-md/flatwin"
SITE_URL = "https://ai-with-md.github.io/flatwin/"
PROFILE_URL = "https://github.com/ai-with-md"

# Folders the site does not publish. A link into one goes to GitHub instead.
UNPUBLISHED = ("docs/", "results/", "scripts/", "src/", "tests/")

CSS = """
:root {
  color-scheme: dark;
  --bg: #0b0b0f; --surface: #111116; --line: #24232b;
  --ink: #f4f1ea; --ink-2: #b9b5c2; --muted: #85818f; --lime: #d4ff3f; --coral: #f0563f;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body { margin: 0; background: var(--bg); color: var(--ink); line-height: 1.6;
  font-family: "Avenir Next", Avenir, "Segoe UI", system-ui, -apple-system, sans-serif; }
a { color: var(--ink); text-decoration-color: var(--lime); text-underline-offset: 3px; }
a:hover { color: var(--lime); }
.wrap { max-width: 940px; margin: 0 auto; padding: 0 20px 96px; }
header.top { display: flex; justify-content: space-between; align-items: center;
  padding: 22px 0; color: var(--muted); font-size: 15px; font-weight: 600; }
header.top a { text-decoration: none; }
.hero { padding: 56px 0 8px; }
.eyebrow { color: var(--lime); font-weight: 700; letter-spacing: .02em; font-size: 15px; margin: 0 0 14px; }
h1 { font-size: clamp(30px, 4.4vw, 42px); line-height: 1.16; letter-spacing: -.01em; margin: 0 0 18px; }
.lede { color: var(--ink-2); font-size: 19px; margin: 0 0 22px; }
.lede strong { color: var(--ink); }
h2 { font-size: 24px; margin: 48px 0 12px; padding-top: 18px; border-top: 1px solid var(--line); }
h3 { font-size: 19px; margin: 28px 0 8px; }
p, li { color: var(--ink-2); }
strong { color: var(--ink); }
table { width: 100%; border-collapse: collapse; margin: 18px 0 8px; font-size: 15.5px; }
th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { color: var(--muted); font-weight: 600; }
td:first-child { color: var(--ink-2); }
code { font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 14px;
  background: var(--surface); border: 1px solid var(--line); border-radius: 5px; padding: 2px 5px; }
pre { background: var(--surface); border: 1px solid var(--line); border-radius: 10px;
  padding: 14px 16px; overflow-x: auto; }
pre code { background: none; border: 0; padding: 0; }
blockquote { margin: 18px 0; padding-left: 16px; border-left: 3px solid var(--lime); }
ul, ol { padding-left: 22px; }
img { display: block; width: 100%; border: 1px solid var(--line); border-radius: 14px; margin: 10px 0 20px; }
footer { margin-top: 56px; padding-top: 18px; border-top: 1px solid var(--line);
  color: var(--muted); font-size: 14px; }
.memo { max-width: 760px; }
.memo h1 { font-size: clamp(28px, 4vw, 38px); }
.memo h2 { font-size: 22px; margin: 34px 0 10px; }
"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<link rel="canonical" href="{canonical}">
<style>{css}</style>
</head>
<body>
<div class="wrap">
<header class="top"><a href="index.html">flatwin</a><a href="{repo}">GitHub</a></header>
{body}
<footer>Code MIT. All A/B test data is simulated. Tests and results on
<a href="{repo}">GitHub</a>. <a href="{profile}">More work on GitHub</a>.</footer>
</div>
</body>
</html>
"""

TITLE = "flatwin | an AI analyst on a flat A/B test"


def readme_parts(readme: str):
    """The question, the paragraphs under it, and the rest of the README."""
    body = readme.split("\n", 1)[1]
    intro, _, rest = body.partition("\n## ")
    paragraphs = [p.strip() for p in intro.split("\n\n") if p.strip()]
    question = paragraphs[0].strip("*").strip()
    return question, "\n\n".join(paragraphs[1:]), "## " + rest


def to_site(rendered: str) -> str:
    """Send links the site publishes to the site, and the rest to GitHub."""
    rendered = rendered.replace('href="docs/memo.md"', 'href="memo.html"')
    rendered = rendered.replace('src="docs/figures/', 'src="figures/')
    for folder in UNPUBLISHED:
        rendered = rendered.replace(f'href="{folder}', f'href="{REPO_URL}/blob/main/{folder}')
    return rendered


def page(title: str, description: str, canonical: str, body: str) -> str:
    return PAGE.format(
        title=html.escape(title, quote=True),
        description=html.escape(description, quote=True),
        canonical=canonical,
        css=CSS,
        repo=REPO_URL,
        profile=PROFILE_URL,
        body=body,
    )


def build_index() -> None:
    readme = (ROOT / "README.md").read_text()
    question, lede, rest = readme_parts(readme)
    body = (
        '<section class="hero">\n'
        '<p class="eyebrow">Decision-first AI evaluation</p>\n'
        f"<h1>{html.escape(question)}</h1>\n"
        f"{to_site(mistune.html(lede))}\n"
        "</section>\n"
        f"{to_site(mistune.html(rest))}"
    )
    (SITE / "index.html").write_text(page(TITLE, question, SITE_URL, body))


def build_memo() -> None:
    """The one-page decision memo, from docs/memo.md."""
    memo = mistune.html((ROOT / "docs" / "memo.md").read_text())
    body = f'<div class="memo">{memo}\n<p><a href="index.html">Back to the study</a>.</p></div>'
    (SITE / "memo.html").write_text(
        page("Decision memo | flatwin", "Can an AI analyst make the call on an A/B test?",
             SITE_URL + "memo.html", body))


def build_sitemap() -> None:
    urls = "\n".join(f"  <url><loc>{SITE_URL}{name}</loc></url>" for name in ("", "memo.html"))
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n")


def main() -> None:
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    shutil.copytree(ROOT / "docs" / "figures", SITE / "figures")
    build_index()
    build_memo()
    build_sitemap()
    print(f"Built the study page, the memo and the sitemap in {SITE.name}/")


if __name__ == "__main__":
    main()
