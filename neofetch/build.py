"""
Builds dark_mode.svg and light_mode.svg - a neofetch-style GitHub profile card.

Edit the CONFIG section below, then:
    python build.py                       # uses cached stats in stats.json
    ACCESS_TOKEN=ghp_xxx python build.py  # fetches fresh stats from GitHub first

The GitHub Action in .github/workflows/build.yml runs this every day.
No third-party packages needed.
"""
import json
import os
import urllib.request
from datetime import date
from xml.sax.saxutils import escape

# ============================== CONFIG ==============================
USER = os.environ.get("USER_NAME", "Babaiaro")
HEADER = "babaiaro@chicago"
CODING_SINCE = date(2022, 9, 1)  # shown as "Uptime"

# (key, value). Use None for a blank spacer line, or ("#", "Title") for a section header.
INFO = [
    ("OS", "Ubuntu, macOS, iOS, Android"),
    ("Uptime", "{uptime}"),
    ("Host", "National Louis University, CS '27"),
    ("Kernel", "Founder @ ShopPro"),
    ("IDE", "VS Code, Claude Code"),
    None,
    ("Languages.Programming", "TypeScript, Java, C++, Dart"),
    ("Languages.Computer", "HTML, CSS, SQL, JSON"),
    ("Languages.Real", "English, Russian, Kyrgyz"),
    None,
    ("Hobbies.Software", "Chess engines, Game dev"),
    ("Hobbies.Hardware", "Semi trucks, J1939, CAN bus"),
    None,
    ("#", "Contact"),
    ("Email.Personal", "you@example.com"),
    ("LinkedIn", "your-linkedin"),
    ("Website", "your-site.com"),
    None,
    ("#", "GitHub Stats"),
    "STATS",  # the two stats lines go here
]
# ====================================================================

WIDTH = 60          # characters per info line
CHAR_W = 9.6        # px per character at 16px monospace
LINE_H = 20
ART_X, INFO_X, TOP = 15, 410, 30
ART_BOX_W = 380     # px the ASCII art may use; its font shrinks to fit

THEMES = {
    "dark_mode.svg": dict(bg="#161b22", text="#c9d1d9", key="#ffa657", value="#a5d6ff",
                          dots="#616e7f", art="#c9d1d9"),
    "light_mode.svg": dict(bg="#f6f8fa", text="#24292f", key="#953800", value="#0a3069",
                           dots="#c2cfde", art="#24292f"),
}


def uptime(since, today=None):
    today = today or date.today()
    months = (today.year - since.year) * 12 + today.month - since.month
    if today.day < since.day:
        months -= 1
    anchor_m = since.month + months
    anchor = date(since.year + (anchor_m - 1) // 12, (anchor_m - 1) % 12 + 1, since.day)
    days = (today - anchor).days
    y, m = divmod(months, 12)
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{plural(y, 'year')}, {plural(m, 'month')}, {plural(days, 'day')}"


# ---------------------------- GitHub stats ----------------------------
def gql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch_stats(token):
    base = gql("""
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        repositoriesContributedTo(includeUserRepositories: false,
          contributionTypes: [COMMIT, PULL_REQUEST, REPOSITORY, PULL_REQUEST_REVIEW]) { totalCount }
        contributionsCollection { contributionYears }
      }
    }""", {"login": USER}, token)["user"]

    repos, stars, cursor = 0, 0, None
    while True:
        page = gql("""
        query($login: String!, $cursor: String) {
          user(login: $login) {
            repositories(first: 100, after: $cursor, ownerAffiliations: OWNER) {
              totalCount
              nodes { stargazerCount }
              pageInfo { hasNextPage endCursor }
            }
          }
        }""", {"login": USER, "cursor": cursor}, token)["user"]["repositories"]
        repos = page["totalCount"]
        stars += sum(n["stargazerCount"] for n in page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    commits = 0
    for y in base["contributionsCollection"]["contributionYears"]:
        cc = gql("""
        query($login: String!, $from: DateTime!, $to: DateTime!) {
          user(login: $login) {
            contributionsCollection(from: $from, to: $to) { totalCommitContributions }
          }
        }""", {"login": USER, "from": f"{y}-01-01T00:00:00Z", "to": f"{y}-12-31T23:59:59Z"}, token)
        commits += cc["user"]["contributionsCollection"]["totalCommitContributions"]

    return dict(repos=repos, contributed=base["repositoriesContributedTo"]["totalCount"],
                stars=stars, commits=commits, followers=base["followers"]["totalCount"])


def load_stats():
    token = os.environ.get("ACCESS_TOKEN")
    if token:
        try:
            stats = fetch_stats(token)
            with open("stats.json", "w") as f:
                json.dump(stats, f, indent=2)
            return stats
        except Exception as e:  # keep the last good numbers instead of failing
            print("warning: could not fetch stats:", e)
    if os.path.exists("stats.json"):
        with open("stats.json") as f:
            return json.load(f)
    return dict(repos=0, contributed=0, stars=0, commits=0, followers=0)


# ------------------------------ rendering ------------------------------
def seg(text, cls):
    return f'<tspan class="{cls}">{escape(text)}</tspan>'


def kv(key, value, width):
    """'. Key: ...... value' as tspans, padded to `width` chars."""
    n = max(1, width - len(key) - len(value) - 5)
    return seg(". ", "c") + seg(key, "k") + seg(":", "c") + seg(" " + "." * n + " ", "d") + seg(value, "v")


def info_lines(stats):
    up = uptime(CODING_SINCE)
    out = [seg(HEADER, "k"), seg("-" * WIDTH, "c")]
    for item in INFO:
        if item is None:
            out.append(seg(". ", "c"))
        elif item == "STATS":
            half = 29
            out.append(
                kv("Repos", f"{stats['repos']} {{Contributed: {stats['contributed']}}}", half + 2)
                + seg(" | ", "c") + kv("Stars", str(stats["stars"]), WIDTH - half - 3)[len(seg('. ', 'c')):]
            )
            out.append(
                kv("Commits", f"{stats['commits']:,}", half + 2)
                + seg(" | ", "c") + kv("Followers", str(stats["followers"]), WIDTH - half - 3)[len(seg('. ', 'c')):]
            )
        elif item[0] == "#":
            title = f"- {item[1]} "
            out.append(seg(title + "-" * (WIDTH - len(title)), "c"))
        else:
            out.append(kv(item[0], item[1].replace("{uptime}", up), WIDTH))
    return out


def build_svg(theme, art, stats):
    lines = info_lines(stats)
    height = TOP + len(lines) * LINE_H + 10
    width = int(INFO_X + WIDTH * CHAR_W + 25)
    t = THEMES[theme]

    # Shrink the art's font so any size of ASCII art fits the box on the left.
    cols = max(len(r) for r in art)
    box_h = height - 20
    art_font = min(16, ART_BOX_W / (cols * 0.6), box_h / (len(art) * 1.25))
    art_lh = art_font * 1.25
    art_top = (height - len(art) * art_lh) / 2 + art_font * 0.8

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" width="{width}px" height="{height}px" '
        f'font-family="ConsolasFallback,Consolas,\'DejaVu Sans Mono\',monospace" font-size="16px">',
        "<style>",
        "@font-face{src:local('Consolas'),local('Consolas Bold');font-family:'ConsolasFallback';"
        "font-display:swap;-webkit-size-adjust:109%;size-adjust:109%;}",
        f".k{{fill:{t['key']};}} .v{{fill:{t['value']};}} .d{{fill:{t['dots']};}} .c{{fill:{t['text']};}}",
        "text,tspan{white-space:pre;}",
        "</style>",
        f'<rect width="{width}px" height="{height}px" fill="{t["bg"]}" rx="15"/>',
        f'<text x="{ART_X}" y="{art_top:.1f}" fill="{t["art"]}" font-size="{art_font:.2f}px">',
    ]
    for i, row in enumerate(art):
        parts.append(f'<tspan x="{ART_X}" y="{art_top + i * art_lh:.1f}">{escape(row)}</tspan>')
    parts.append("</text>")
    parts.append(f'<text x="{INFO_X}" y="{TOP}" fill="{t["text"]}">')
    for i, line in enumerate(lines):
        parts.append(f'<tspan x="{INFO_X}" y="{TOP + i * LINE_H}">{line}</tspan>')
    parts.append("</text></svg>")
    return "\n".join(parts)


if __name__ == "__main__":
    def read_art(path):
        with open(path) as f:
            return f.read().rstrip("\n").split("\n")

    light_art = read_art("ascii.txt")
    # Dark mode looks best with an inverted (positive) version if you made one.
    dark_art = read_art("ascii_dark.txt") if os.path.exists("ascii_dark.txt") else light_art
    stats = load_stats()
    for name in THEMES:
        art = dark_art if name.startswith("dark") else light_art
        with open(name, "w") as f:
            f.write(build_svg(name, art, stats))
    print("built", ", ".join(THEMES), "with", stats)
