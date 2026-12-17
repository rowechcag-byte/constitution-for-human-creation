"""Build the public website (site/) from the Markdown files in this repo.

Run: python3 scripts/build_site.py   (needs: pip install markdown)
"""
import datetime, html, json, pathlib, re, shutil
from urllib.parse import quote
import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "site"
REPO = "https://github.com/rowechcag-byte/constitution-for-human-creation"
SITE = "https://chcag.org"
DEFAULT_DESC = "Constitution for Human Creation: eight plain foundational principles for AI, a living constitution open for public feedback."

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
    ("docs/videos.md", "videos.html", "Videos", "en"),
    ("docs/shop.md", "shop.html", "Shop", "en"),
]
LINKS = {pathlib.PurePosixPath(src).name: out for src, out, _, _ in PAGES}
LINKS["LICENSE"] = "https://creativecommons.org/licenses/by/4.0/"

# Per-page flag: "Share this page" row on News/media pages only.
SHARE = {"blog.html", "videos.html", "open-letter.html", "press.html"}

# Prev/next page turners. Each value is a dict with optional "prev" and/or "next"
# entries of (href, label). English Principles ↔ Constitution only, for now.
PAGE_TURN = {
    "principles.html": {"next": ("constitution.html", "The Constitution")},
    "constitution.html": {"prev": ("principles.html", "Foundational Principles")},
}

CSS = """
:root{--ink:#1d2430;--muted:#5b6575;--accent:#1f4e79;--gold:#e0b033;--bg:#fbfaf7;--line:#e3e0d8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.65 Georgia,'Times New Roman',serif}
header{background:var(--accent);color:#fff;padding:18px 20px}
header a.brand{color:#fff;text-decoration:none;font-weight:bold;font-size:1.15em;display:flex;align-items:center;gap:.55em;max-width:100%}
header a.brand img{width:36px;height:36px;flex-shrink:0;display:block}
header a.brand span{line-height:1.25}
header nav{margin-top:8px;display:flex;flex-wrap:wrap;gap:2px 14px;font:15px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
header nav a{color:#dfe9f5;text-decoration:none;white-space:nowrap}
main{overflow-wrap:anywhere}
header nav a.on,header nav a:hover{color:#fff;text-decoration:underline}
header nav details.dd{position:relative}
header nav summary{list-style:none;cursor:pointer;color:#dfe9f5;white-space:nowrap}
header nav summary::-webkit-details-marker{display:none}
header nav summary::after{content:" \\25BE";font-size:.8em}
header nav summary.on,header nav summary:hover{color:#fff;text-decoration:underline}
header nav .menu{position:absolute;z-index:10;top:100%;left:0;min-width:200px;background:#fff;border:1px solid var(--line);border-radius:6px;box-shadow:0 6px 18px rgba(0,0,0,.15);padding:6px 0}
header nav .menu a{display:block;color:var(--ink);padding:6px 14px}
header nav .menu a:hover{background:#f1efe9;color:var(--accent);text-decoration:none}
main{max-width:760px;margin:0 auto;padding:28px 20px 48px}
h1,h2,h3{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.25;color:var(--accent)}
h1{font-size:1.9em;margin-top:.2em}
a{color:var(--accent)}
table{border-collapse:collapse;width:100%;font-size:.9em;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
code{background:#efece4;padding:1px 4px;border-radius:3px;font-size:.9em}
hr{border:0;border-top:1px solid var(--line);margin:2em 0}
video,.blog-video{max-width:min(100%,420px);height:auto;display:block;margin:1.25em auto;background:#000}
video.blog-video-wide,.blog-video-wide{max-width:min(100%,720px)}
blockquote{border-left:4px solid var(--line);margin:1em 0;padding:.2em 1em;color:var(--muted)}
.share{margin:2.4em 0 0;padding-top:1.25em;border-top:1px solid var(--line)}
.share-label{margin:0 0 .65em;font:600 14px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--accent)}
.share-list{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.share-btn{display:inline-flex;align-items:center;gap:.4em;margin:0;padding:.42em .8em;border:1px solid var(--accent);border-radius:999px;background:#fff;color:var(--accent);font:600 13px/1.2 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;text-decoration:none;cursor:pointer}
.share-btn:hover,.share-btn:focus-visible{background:var(--accent);color:#fff;border-color:var(--accent)}
.share-btn:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.share-btn svg{flex-shrink:0;display:block}
@media (min-width:641px){.share-list>li:has(.share-native){display:none}}
footer{border-top:1px solid var(--line);color:var(--muted);font:14px/1.6 system-ui,sans-serif;text-align:center;padding:20px}
footer a{color:var(--muted)}
.page-turn{margin:2.4em 0 0;padding-top:1.4em;border-top:1px solid var(--line);display:flex;flex-wrap:wrap;gap:12px}
.page-turn-start{justify-content:flex-start}
.page-turn-end{justify-content:flex-end}
.page-turn-both{justify-content:space-between}
.page-turn a,a.btn{display:inline-flex;align-items:center;justify-content:center;gap:.45em;padding:.75em 1.2em;background:var(--accent);color:#fff;text-decoration:none;border-radius:8px;font:600 16px/1.3 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:inset 0 -3px 0 var(--gold);max-width:100%}
.page-turn a:hover,.page-turn a:focus-visible,a.btn:hover,a.btn:focus-visible{background:#163a5c;color:#fff}
.page-turn a:focus-visible,a.btn:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
@media (max-width:640px){.page-turn a,a.btn{width:100%}}
.appt{margin:1.75em 0;padding:1.2em 1.15em 1.35em;border:1px solid var(--line);border-radius:8px;background:#fff}
.appt h2{margin:.1em 0 .55em;font-size:1.25em}
.appt p{margin:.45em 0}
.appt p:last-child{margin:1em 0 0}
.video-feature{margin:1.4em 0 2.4em;padding:1.1em 1.15em 1.3em;border:1px solid var(--line);border-radius:8px;background:#fff}
.video-feature h2,.video-all h2{margin-top:.1em}
.video-title{font:600 1.2em/1.3 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--accent);margin:.6em 0 .2em}
p.video-title{font-size:1.1em}
.video-title a{color:inherit;text-decoration:none}
.video-title a:hover,.video-title a:focus-visible{text-decoration:underline}
.video-num{color:var(--gold)}
.video-meta{margin:.1em 0 .4em;color:var(--muted);font:14px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.video-desc{margin:.3em 0 .8em}
.video-feature video,.video-item video{margin:.9em auto 1em}
.video-list{list-style:none;margin:0;padding:0}
.video-item{padding:1.1em 0 1.4em;border-top:1px solid var(--line)}
.video-above-note{margin:.4em 0 0;font:600 15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.video-feature .share,.video-item .share{margin-top:1em;padding-top:.9em}
.appt p.leads-to{margin:.9em 0 .45em;color:var(--muted);font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.appt p.leads-to + p{margin-top:.2em}
dialog.leave{border:1px solid var(--line);border-top:4px solid #1a436e;border-radius:8px;background:#fff;color:var(--ink);padding:1.2em 1.2em 1.35em;width:min(92vw,460px);box-shadow:0 12px 36px rgba(0,0,0,.25);font:18px/1.65 Georgia,'Times New Roman',serif}
dialog.leave::backdrop{background:rgba(26,67,110,.55)}
dialog.leave h2{margin:.1em 0 .5em;font-size:1.3em;color:#1a436e}
dialog.leave p{margin:.45em 0}
dialog.leave .leave-actions{display:flex;flex-wrap:wrap;gap:10px;margin:1.2em 0 0}
dialog.leave a.btn{background:#1a436e}
dialog.leave a.btn:hover,dialog.leave a.btn:focus-visible{background:#143456}
button.btn.btn-secondary{display:inline-flex;align-items:center;justify-content:center;padding:.75em 1.2em;background:#fff;color:#1a436e;border:1px solid #1a436e;border-radius:8px;font:600 16px/1.3 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-shadow:inset 0 -3px 0 var(--gold);cursor:pointer;max-width:100%}
button.btn.btn-secondary:hover,button.btn.btn-secondary:focus-visible{background:#f1efe9}
button.btn.btn-secondary:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
@media (max-width:640px){dialog.leave .leave-actions{flex-direction:column}dialog.leave .leave-actions .btn{width:100%}}
@media print{header nav,.share,.page-turn{display:none}footer a[href^="http"]::after{content:" (" attr(href) ")";word-break:break-all}}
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
    ("News", [("Blog", "blog.html"), ("Videos", "videos.html"), ("Open letter", "open-letter.html"), ("Press", "press.html")]),
    ("Shop", "shop.html"),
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


def first_paragraph(text):
    """First prose paragraph after the H1, used for meta descriptions."""
    started, buf = False, []
    for line in text.splitlines():
        if not started:
            if re.match(r"^#\s+", line):
                started = True
            continue
        if re.match(r"^#{1,6}\s+", line) or line.strip() in ("---", "***", "___"):
            if buf:
                break
            continue
        if line.strip().startswith("<"):
            if buf:
                break
            continue
        if not line.strip():
            if buf:
                break
            continue
        buf.append(line.strip())
    para = " ".join(buf)
    para = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", para)
    para = re.sub(r"[*_`]+", "", para)
    para = re.sub(r"\s+", " ", para).strip()
    if len(para) > 300:
        para = para[:297].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    # Skip document header/metadata lines so other pages keep the generic description.
    if re.match(
        r"^(Website|Founder|Version|Date|Status|Author|Audience|Also called|Working title|"
        r"También llamado|Fundador)\b",
        para,
        re.I,
    ):
        return ""
    return para


# ---------------------------------------------------------------------------
# Videos page (videos.html).
#
# HOW TO ADD A NEW VIDEO
#   1. Put the files in docs/videos/  (name.mp4, name.jpg poster, optional name.vtt).
#   2. Add ONE entry at the END of VIDEOS below.
# The build sorts the list by "filmed" date (oldest first), so the entry with the
# latest filmed date automatically goes into the "Most recent" spot at the top
# and is appended at the bottom of "All videos (in the order filmed)".
# If two videos were filmed on the same day, the one later in this list counts
# as newer.
#
# Fields:
#   slug        anchor id, used in share links: https://chcag.org/videos.html#slug
#   title       heading shown for the video
#   filmed      filmed date, YYYY-MM-DD (sets the order)
#   posted      date it went public on the site, YYYY-MM-DD, or None to hide it
#   description one line under the title
#   mp4, poster file paths relative to the site root
#   captions    .vtt path, or None. The track is never on by default (captions
#               are burned into the picture).
#   wide        True for widescreen (up to 720px), False for vertical (up to 420px)
# ---------------------------------------------------------------------------
VIDEOS = [
    {
        "slug": "why-i-started",
        "title": "Why I started Constitution for Human Creation",
        "filmed": "2026-11-29",
        "posted": None,
        "description": "Why I started Constitution for Human Creation: the people who do the work should help write the AI rules for their own field.",
        "mp4": "videos/why-i-started.mp4",
        "poster": "videos/why-i-started.jpg",
        "captions": None,
        "wide": False,
    },
    {
        "slug": "eight-foundational-principles",
        "title": "Our eight Foundational Principles in 90 seconds",
        "filmed": "2026-12-05",
        "posted": "2026-12-07",
        "description": "Our eight Foundational Principles for AI, in about 90 seconds.",
        "mp4": "videos/eight-foundational-principles.mp4",
        "poster": "videos/eight-foundational-principles.jpg",
        "captions": "videos/eight-foundational-principles.vtt",
        "wide": True,
    },
]

VIDEOS_MARKER = "<!-- videos -->"


def _fmt_date(iso):

    d = datetime.date.fromisoformat(iso)
    return "%s %d, %d" % (d.strftime("%B"), d.day, d.year)


def _video_dates(v):
    parts = ["Filmed " + _fmt_date(v["filmed"])]
    if v.get("posted") and v["posted"] != v["filmed"]:
        parts.append("Posted " + _fmt_date(v["posted"]))
    return " \u00b7 ".join(parts)


def _video_player(v):
    cls = "blog-video blog-video-wide" if v.get("wide") else "blog-video"
    track = ""
    if v.get("captions"):
        track = '\n  <track kind="captions" src="%s" srclang="en" label="English">' % html.escape(v["captions"], quote=True)
    mp4 = html.escape(v["mp4"], quote=True)
    return (
        '<video controls preload="metadata" poster="%s" width="720" class="%s">\n'
        '  <source src="%s" type="video/mp4">%s\n'
        '  Your browser does not support the video tag. <a href="%s">Download the video</a>.\n'
        '</video>'
    ) % (html.escape(v["poster"], quote=True), cls, mp4, track, mp4)


def videos_sections():
    """Build the "Most recent" and "All videos (in the order filmed)" sections."""
    if not VIDEOS:
        return ""
    ordered = sorted(enumerate(VIDEOS), key=lambda iv: (iv[1]["filmed"], iv[0]))
    ordered = [v for _, v in ordered]
    latest = ordered[-1]
    e = html.escape

    def heading(v, tag, prefix=""):
        slug = e(v["slug"], quote=True)
        return '<%s class="video-title">%s<a href="#%s">%s</a></%s>' % (
            tag, prefix, slug, e(v["title"]), tag)

    def meta(v):
        return '<p class="video-meta">%s</p>' % e(_video_dates(v))

    def share(v):
        return share_bar(v["title"], "%s/videos.html#%s" % (SITE, v["slug"]), label="Share this video")

    top = (
        '<section class="video-feature" id="%s" aria-labelledby="most-recent">\n'
        '<h2 id="most-recent">Most recent</h2>\n%s\n%s\n<p class="video-desc">%s</p>\n%s\n%s\n</section>'
    ) % (e(latest["slug"], quote=True), heading(latest, "h3"), meta(latest),
         e(latest["description"]), _video_player(latest), share(latest))

    items = []
    for n, v in enumerate(ordered, 1):
        num = '<span class="video-num">%d.</span> ' % n
        if v is latest:
            # The player is in the "Most recent" spot above; don't embed it twice.
            items.append(
                '<li class="video-item video-item-above"><p class="video-title">%s<a href="#%s">%s</a></p>\n'
                '%s\n<p class="video-desc">%s</p>\n'
                '<p class="video-above-note"><a href="#%s">Watch it above, in Most recent \u2191</a></p>\n%s</li>'
                % (num, e(v["slug"], quote=True), e(v["title"]), meta(v), e(v["description"]),
                   e(v["slug"], quote=True), share(v))
            )
        else:
            items.append(
                '<li class="video-item" id="%s">%s\n%s\n<p class="video-desc">%s</p>\n%s\n%s</li>'
                % (e(v["slug"], quote=True), heading(v, "h3", num), meta(v), e(v["description"]),
                   _video_player(v), share(v))
            )
    allt = (
        '<section class="video-all" aria-labelledby="all-videos">\n'
        '<h2 id="all-videos">All videos (in the order filmed)</h2>\n'
        '<ol class="video-list">\n%s\n</ol>\n</section>'
    ) % "\n".join(items)
    return top + "\n" + allt


_ICON = {
    "X": '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M18.24 2H21.5l-7.5 8.57L22.5 22h-6.29l-4.93-6.45L5.5 22H2.24l8.03-9.17L1.5 2h6.45l4.45 5.9L18.24 2zm-1.1 18h1.75L7.01 3.9H5.14L17.14 20z"/></svg>',
    "Facebook": '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M22 12.07C22 6.48 17.52 2 11.93 2S1.86 6.48 1.86 12.07c0 5.02 3.66 9.18 8.44 9.93v-7.02H7.9v-2.91h2.4V9.84c0-2.37 1.41-3.68 3.57-3.68 1.03 0 2.12.18 2.12.18v2.34h-1.2c-1.18 0-1.54.73-1.54 1.48v1.78h2.63l-.42 2.91h-2.21V22c4.78-.75 8.44-4.91 8.44-9.93z"/></svg>',
    "LinkedIn": '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.85 0-2.13 1.45-2.13 2.94v5.67H9.37V9h3.41v1.56h.05c.47-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12zM7.12 20.45H3.56V9h3.56v11.45zM22.23 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.46c.98 0 1.77-.77 1.77-1.73V1.73C24 .77 23.21 0 22.23 0z"/></svg>',
    "Email": '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 2v.51l-8 5.33-8-5.33V6h16zM4 18V8.76l7.47 4.98a1 1 0 0 0 1.06 0L20 8.76V18H4z"/></svg>',
    "Copy link": '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M10.6 13.4a1 1 0 0 1 0-1.4l3.18-3.18a2.5 2.5 0 0 1 3.54 3.54l-1.4 1.4a1 1 0 1 1-1.42-1.42l1.4-1.4a.5.5 0 0 0-.7-.7L12 12a1 1 0 0 1-1.4 1.4zm2.8-2.8a1 1 0 0 1 0 1.4L10.22 15.18a2.5 2.5 0 1 1-3.54-3.54l1.4-1.4a1 1 0 1 1 1.42 1.42l-1.4 1.4a.5.5 0 0 0 .7.7L12 12a1 1 0 0 1 1.4-1.4z"/></svg>',
    "Share": '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M18 8a3 3 0 1 0-2.83-4H15a3 3 0 0 0 .22 1.14L8.9 8.36A3 3 0 0 0 6 7a3 3 0 1 0 2.83 4H9a3 3 0 0 0-.22-1.14l6.32-3.22A3 3 0 0 0 18 8zm-12 9a3 3 0 0 0 2.78-1.86l6.32 3.22A3 3 0 0 0 15 19a3 3 0 1 0 3-3 3 3 0 0 0-2.78 1.86L8.9 14.64A3 3 0 0 0 9 13a3 3 0 0 0-.22-1.14 3.01 3.01 0 0 0-3.22 5.14z"/></svg>',
}


def share_bar(title, page_url, label="Share this page"):
    q_title, q_url = quote(title, safe=""), quote(page_url, safe="")
    x = f"https://x.com/intent/post?text={q_title}&url={q_url}&via=Rowechcag"
    fb = f"https://www.facebook.com/sharer/sharer.php?u={q_url}"
    li = f"https://www.linkedin.com/sharing/share-offsite/?url={q_url}"
    em = f"mailto:?subject={q_title}&body={q_url}"

    def link(href, label, social=True):
        extra = ' target="_blank" rel="noopener"' if social else ""
        return (
            f'<li><a class="share-btn" href="{html.escape(href, quote=True)}"{extra} '
            f'aria-label="Share on {label}">{_ICON[label]}<span>{label}</span></a></li>'
            if social else
            f'<li><a class="share-btn" href="{html.escape(href, quote=True)}" '
            f'aria-label="Share by email">{_ICON[label]}<span>{label}</span></a></li>'
        )

    copy = (
        f'<li><button type="button" class="share-btn share-copy" data-url="{html.escape(page_url, quote=True)}" '
        f'aria-label="Copy link">{_ICON["Copy link"]}<span class="share-copy-label">Copy link</span></button></li>'
    )
    esc_label = html.escape(label, quote=True)
    native = (
        f'<li><button type="button" class="share-btn share-native" hidden '
        f'aria-label="{esc_label}">{_ICON["Share"]}<span>Share</span></button></li>'
    )
    script = (
        "<script>(function(){var root=document.currentScript.previousElementSibling;"
        "var n=root&&root.querySelector('.share-native');"
        "var mobile=window.matchMedia('(max-width: 640px)').matches||window.matchMedia('(pointer: coarse)').matches;if(n&&navigator.share&&mobile){n.hidden=false;n.addEventListener('click',function(){"
        "navigator.share({title:%s,url:%s}).catch(function(){})})}"
        "var c=root&&root.querySelector('.share-copy');"
        "if(c){c.addEventListener('click',function(){var u=c.getAttribute('data-url')||'';"
        "var lab=c.querySelector('.share-copy-label');"
        "function done(){if(!lab)return;lab.textContent='Copied';c.setAttribute('aria-label','Copied');"
        "setTimeout(function(){lab.textContent='Copy link';c.setAttribute('aria-label','Copy link')},2000)}"
        "if(navigator.clipboard&&navigator.clipboard.writeText){"
        "navigator.clipboard.writeText(u).then(done).catch(function(){})}})}"
        "})();</script>"
    ) % (json.dumps(title), json.dumps(page_url))
    items = "".join([
        link(x, "X"),
        link(fb, "Facebook"),
        link(li, "LinkedIn"),
        link(em, "Email", social=False),
        copy,
        native,
    ])
    return (
        f'<div class="share" role="region" aria-label="{esc_label}">'
        f'<p class="share-label">{esc_label}</p>'
        f'<ul class="share-list">{items}</ul>'
        "</div>"
        + script
    )


def page_turn(out):
    """Prev/next buttons at the end of main, when PAGE_TURN lists this page."""
    step = PAGE_TURN.get(out)
    if not step:
        return ""
    prev, nxt = step.get("prev"), step.get("next")
    if prev and nxt:
        align = "page-turn-both"
    elif nxt:
        align = "page-turn-end"
    else:
        align = "page-turn-start"
    parts = []
    if prev:
        href, label = prev
        esc_label = html.escape(label)
        parts.append(
            f'<a href="{html.escape(href, quote=True)}" aria-label="Back: {esc_label}">'
            f'<span aria-hidden="true">←</span> Back: {esc_label}</a>'
        )
    if nxt:
        href, label = nxt
        esc_label = html.escape(label)
        parts.append(
            f'<a href="{html.escape(href, quote=True)}" aria-label="Next: {esc_label}">'
            f'Next: {esc_label} <span aria-hidden="true">→</span></a>'
        )
    return f'<nav class="page-turn {align}" aria-label="Continue reading">{"".join(parts)}</nav>'


def render(src, out, label, lang):
    text = (ROOT / src).read_text(encoding="utf-8")
    text = loosen_lists(text)
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    body = re.sub(r'href="([^"]+)"', fix_links, body)
    if VIDEOS_MARKER in body:
        body = body.replace(VIDEOS_MARKER, videos_sections())
    title_m = re.search(r"^#\s+(.+)$", text, re.M)
    title = title_m.group(1).strip() if title_m else label
    full_title = title if title == "Constitution for Human Creation" else title + " | Constitution for Human Creation"
    page_url = f"{SITE}/{out}"
    desc = first_paragraph(text) or DEFAULT_DESC
    og_type = "article" if out in SHARE else "website"
    nav = build_nav(out)
    share = share_bar(full_title, page_url) if out in SHARE else ""
    turn = page_turn(out)
    if lang == "es":
        footer = f"""<footer>Texto bajo licencia <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>. Puedes copiarlo, traducirlo y adaptarlo libremente, citando a la Constitución para la Creación Humana.<br>
Fuente y comentarios: <a href="{REPO}">GitHub</a> · <a href="{REPO}/issues">abrir un issue</a><br>
¿Prefieres no dar tu nombre? Escribe a <a href="mailto:feedback@chcag.org">feedback@chcag.org</a>.</footer>"""
    else:
        footer = f"""<footer>Text licensed under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Copy, translate, and adapt it freely with credit to Constitution for Human Creation.<br>
Source and feedback: <a href="{REPO}">GitHub</a> · <a href="{REPO}/issues">open an issue</a><br>
Prefer not to be named? Email <a href="mailto:feedback@chcag.org">feedback@chcag.org</a>.</footer>"""
    esc_title = html.escape(full_title)
    esc_desc = html.escape(desc, quote=True)
    esc_url = html.escape(page_url, quote=True)
    page = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc_title}</title>
<meta name="description" content="{esc_desc}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="icon" href="favicon.ico" sizes="16x16 32x32 48x48">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta property="og:title" content="{esc_title}">
<meta property="og:url" content="{esc_url}">
<meta property="og:description" content="{esc_desc}">
<meta property="og:type" content="{og_type}">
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
{turn}
{share}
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
