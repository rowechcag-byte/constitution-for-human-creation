"""Build the public website (site/) from the Markdown files in this repo.

Run: python3 scripts/build_site.py   (needs: pip install markdown)
"""
import html, pathlib, re, shutil
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
REPO = "https://github.com/rowechcag-byte/constitution-for-human-creation"

PAGES = [  # (source, output, nav label, lang)
    ("README.md", "index.html", "Home", "en"),
    ("docs/foundational-principles.md", "principles.html", "The Eight Principles", "en"),
    ("docs/constitution.md", "constitution.html", "Full Constitution", "en"),
    ("docs/principios-fundamentales.md", "principios.html", "En español", "es"),
    ("docs/research-brief-frameworks.md", "research-brief.html", "Research brief", "en"),
    ("docs/pilot-sheets.md", "pilot-sheets.html", "Pilots", "en"),
    ("docs/meetings.md", "meetings.html", "Meetings", "en"),
    ("docs/contribute.md", "contribute.html", "Get involved", "en"),
    ("docs/conduct.md", "conduct.html", "Code of Conduct", "en"),
    ("docs/press.md", "press.html", "Press", "en"),
    ("docs/open-letter.md", "open-letter.html", "Open letter", "en"),
    ("docs/blog.md", "blog.html", "Blog", "en"),
]
LINKS = {pathlib.PurePosixPath(src).name: out for src, out, _, _ in PAGES}
LINKS["LICENSE"] = "https://creativecommons.org/licenses/by/4.0/"

CSS = """
:root{--ink:#1d2430;--muted:#5b6575;--accent:#1f4e79;--bg:#fbfaf7;--line:#e3e0d8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.65 Georgia,'Times New Roman',serif}
header{background:var(--accent);color:#fff;padding:18px 20px}
header a.brand{color:#fff;text-decoration:none;font-weight:bold;font-size:1.15em;display:flex;align-items:center;gap:.55em;max-width:100%}
header a.brand img{width:36px;height:36px;flex-shrink:0;display:block}
header a.brand span{line-height:1.25}
nav{margin-top:8px;display:flex;flex-wrap:wrap;gap:2px 14px;font:15px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
nav a{color:#dfe9f5;text-decoration:none;white-space:nowrap}
main{overflow-wrap:anywhere}
nav a.on,nav a:hover{color:#fff;text-decoration:underline}
nav details.dd{position:relative}
nav summary{list-style:none;cursor:pointer;color:#dfe9f5;white-space:nowrap}
nav summary::-webkit-details-marker{display:none}
nav summary::after{content:" \\25BE";font-size:.8em}
nav summary.on,nav summary:hover{color:#fff;text-decoration:underline}
nav .menu{position:absolute;z-index:10;top:100%;left:0;min-width:200px;background:#fff;border:1px solid var(--line);border-radius:6px;box-shadow:0 6px 18px rgba(0,0,0,.15);padding:6px 0}
nav .menu a{display:block;color:var(--ink);padding:6px 14px}
nav .menu a:hover{background:#f1efe9;color:var(--accent);text-decoration:none}
main{max-width:760px;margin:0 auto;padding:28px 20px 48px}
h1,h2,h3{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.25;color:var(--accent)}
h1{font-size:1.9em;margin-top:.2em}
a{color:var(--accent)}
table{border-collapse:collapse;width:100%;font-size:.9em;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
code{background:#efece4;padding:1px 4px;border-radius:3px;font-size:.9em}
hr{border:0;border-top:1px solid var(--line);margin:2em 0}
video,.blog-video{max-width:min(100%,420px);height:auto;display:block;margin:1.25em auto;background:#000}
blockquote{border-left:4px solid var(--line);margin:1em 0;padding:.2em 1em;color:var(--muted)}
footer{border-top:1px solid var(--line);color:var(--muted);font:14px/1.6 system-ui,sans-serif;text-align:center;padding:20px}
footer a{color:var(--muted)}
@media print{nav{display:none}footer a[href^="http"]::after{content:" (" attr(href) ")";word-break:break-all}}
"""

def fix_links(m):
    target = m.group(1)
    if target.startswith(("http", "#", "mailto:")):
        return m.group(0)
    path, _, frag = target.partition("#")
    name = pathlib.PurePosixPath(path).name
    new = LINKS.get(name)
    if not new:
        return m.group(0)
    return 'href="%s%s"' % (new, "#" + frag if frag else "")

LIST_RE = re.compile(r"^\s*([-*+]|\d+\.)\s")

def loosen_lists(text):
    """Python-Markdown needs a blank line before a list; GitHub doesn't."""
    out, prev = [], ""
    for line in text.splitlines():
        if LIST_RE.match(line) and prev.strip() and not LIST_RE.match(prev) and not prev.startswith(("|", "    ")):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out) + "\n"

MENU = [  # top-level tab: (label, href) or (label, [(label, href), ...])
    ("Home", "index.html"),
    ("The Constitution", [("The Eight Principles", "principles.html"), ("Full Constitution", "constitution.html"),
                          ("Research brief", "research-brief.html"), ("Pilots", "pilot-sheets.html")]),
    ("Get involved", [("Ways to help", "contribute.html"), ("Speak for the project", "contribute.html#speak-for-the-project"),
                      ("Print a flyer", "contribute.html#print-a-flyer"), ("Code of Conduct", "conduct.html")]),
    ("Meetings", "meetings.html"),
    ("News", [("Blog", "blog.html"), ("Open letter", "open-letter.html"), ("Press", "press.html")]),
    ("En español", "principios.html"),
]


NAV_JS = '<script>document.addEventListener("click",e=>{document.querySelectorAll("nav details[open]").forEach(d=>{if(!d.contains(e.target))d.removeAttribute("open")})});document.querySelectorAll("nav details").forEach(d=>d.addEventListener("toggle",()=>{if(d.open)document.querySelectorAll("nav details[open]").forEach(o=>{if(o!==d)o.removeAttribute("open")})}))</script>'


def build_nav(out):
    parts = []
    for label, target in MENU:
        if isinstance(target, str):
            on = ' class="on"' if target == out else ""
            parts.append('<a href="%s"%s>%s</a>' % (target, on, html.escape(label)))
        else:
            here = any(h.split("#")[0] == out for _, h in target)
            items = "".join('<a href="%s">%s</a>' % (h, html.escape(l)) for l, h in target)
            parts.append('<details class="dd"><summary%s>%s</summary><div class="menu">%s</div></details>'
                         % (' class="on"' if here else "", html.escape(label), items))
    return "".join(parts)


def render(src, out, label, lang):
    text = (ROOT / src).read_text(encoding="utf-8")
    text = loosen_lists(text)
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    body = re.sub(r'href="([^"]+)"', fix_links, body)
    title_m = re.search(r"^#\s+(.+)$", text, re.M)
    title = title_m.group(1).strip() if title_m else label
    nav = build_nav(out)
    if lang == "es":
        footer = f"""<footer>Texto bajo licencia <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>. Puedes copiarlo, traducirlo y adaptarlo libremente, citando a la Constitución para la Creación Humana.<br>
Fuente y comentarios: <a href="{REPO}">GitHub</a> · <a href="{REPO}/issues">abrir un issue</a><br>
¿Prefieres no dar tu nombre? Escribe a <a href="mailto:feedback@chcag.org">feedback@chcag.org</a>.</footer>"""
    else:
        footer = f"""<footer>Text licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Copy, translate, and adapt it freely with credit to Constitution for Human Creation.<br>
Source and feedback: <a href="{REPO}">GitHub</a> · <a href="{REPO}/issues">open an issue</a><br>
Prefer not to be named? Email <a href="mailto:feedback@chcag.org">feedback@chcag.org</a>.</footer>"""
    page = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title) if title == "Constitution for Human Creation" else html.escape(title) + " | Constitution for Human Creation"}</title>
<meta name="description" content="Constitution for Human Creation: eight plain foundational principles for AI, a living constitution open for public feedback.">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="16x16 32x32 48x48">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta property="og:image" content="https://chcag.org/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="https://chcag.org/og-image.png">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><a class="brand" href="index.html"><img src="assets/logo-c.svg" width="36" height="36" alt=""><span>Constitution for Human Creation</span></a><nav>{nav}</nav></header>
<main>
{body}
</main>
{footer}
{NAV_JS}
</body>
</html>
"""
    (OUT / out).write_text(page, encoding="utf-8")

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    dl = ROOT / "docs" / "downloads"
    if dl.exists():
        shutil.copytree(dl, OUT / "downloads")
    vids = ROOT / "docs" / "videos"
    if vids.exists():
        shutil.copytree(vids, OUT / "videos")
    assets = ROOT / "docs" / "assets"
    if assets.exists():
        shutil.copytree(assets, OUT / "assets")
        for name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "og-image.png"):
            src = assets / name
            if src.exists():
                shutil.copy2(src, OUT / name)
    for p in PAGES:
        render(*p)
    print("built", len(PAGES), "pages into", OUT)

if __name__ == "__main__":
    main()
