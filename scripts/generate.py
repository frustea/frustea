"""Render the neofetch-style profile card as dark_mode.svg and light_mode.svg.

Live numbers come from the GitHub GraphQL API. Needs GH_TOKEN (or
GITHUB_TOKEN) in the environment; the daily workflow supplies it.
"""
import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = "frustea"
BORN_ON_GITHUB = dt.date(2014, 7, 1)
WIDTH = 60  # characters in the info column

THEMES = {
    "dark": dict(bg="#161b22", border="#30363d", text="#c9d1d9", key="#ffa657",
                 value="#a5d6ff", dots="#616e7f", art="#c9d1d9", add="#3fb950", head="#ffa657"),
    "light": dict(bg="#f6f8fa", border="#d0d7de", text="#24292f", key="#953800",
                  value="#0a3069", dots="#c2cfde", art="#24292f", add="#1a7f37", head="#953800"),
}


# --------------------------------------------------------------- data
def gql(query, **variables):
    token = os.environ.get("GH_TOKEN") or os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-card"},
    )
    out = json.load(urllib.request.urlopen(req))
    if "errors" in out:
        raise RuntimeError(out["errors"])
    return out["data"]


def stats():
    d = gql("""query($login:String!){ user(login:$login){
        followers{totalCount}
        repositories(ownerAffiliations:OWNER, privacy:PUBLIC, first:100){
          totalCount nodes{stargazerCount}}
        repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,REPOSITORY]){totalCount}
    }}""", login=USER)["user"]

    commits = 0
    contributions_year = 0
    today = dt.datetime.now(dt.timezone.utc)
    for year in range(BORN_ON_GITHUB.year, today.year + 1):
        start = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc)
        end = min(dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), today)
        c = gql("""query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
            contributionsCollection(from:$from,to:$to){
              totalCommitContributions restrictedContributionsCount
              contributionCalendar{totalContributions}}}}""",
                login=USER, **{"from": start.isoformat(), "to": end.isoformat()})
        cc = c["user"]["contributionsCollection"]
        commits += cc["totalCommitContributions"]
        if year == today.year:
            contributions_year = cc["contributionCalendar"]["totalContributions"]

    return dict(
        repos=d["repositories"]["totalCount"],
        contributed=d["repositoriesContributedTo"]["totalCount"],
        stars=sum(n["stargazerCount"] for n in d["repositories"]["nodes"]),
        followers=d["followers"]["totalCount"],
        commits=commits,
        contrib_year=contributions_year,
    )


def uptime(since, today):
    y = today.year - since.year - ((today.month, today.day) < (since.month, since.day))
    anniv = since.replace(year=since.year + y)
    m = (today.year - anniv.year) * 12 + today.month - anniv.month - (today.day < anniv.day)
    d = (today - (anniv.replace(year=anniv.year + (anniv.month + m - 1) // 12,
                                 month=(anniv.month + m - 1) % 12 + 1))).days
    return f"{y} years, {m} months, {d} days"


# --------------------------------------------------------------- layout
# A line is a list of (text, role) spans. Roles map to theme colours.
def kv(key, value, width=WIDTH):
    """'. Key: ....... value' padded with dot leaders to `width`."""
    fill = width - len(key) - len(value) - 5
    return [(". ", "dots"), (key, "key"), (":", "text"), (" " + "." * max(fill, 1) + " ", "dots"),
            (value, "value")]


def kv2(k1, v1, k2, v2, split=36):
    """Two key/values on one line, separated by ' | '."""
    left = kv(k1, v1, split)
    right = kv(k2, v2, WIDTH - split - 2)[1:]  # drop the leading '. '
    return left + [(" | ", "text")] + right


def header(title):
    return [(title + " ", "head"), ("—" * (WIDTH - len(title) - 1), "dots")]


def blank():
    return [("", "text")]


def info_lines(s, today):
    return [
        header("ali@rad"),
        kv("OS", "Physicist -> AI Scientist"),
        kv("Uptime", uptime(BORN_ON_GITHUB, today)),
        kv("Host", "San Francisco, CA"),
        kv("Kernel", "Classical & Quantum Machine Learning"),
        kv("Focus", "LLMs, RL & post-training"),
        blank(),
        kv("Languages.Programming", "Python, C++, MATLAB, R"),
        kv("Languages.ML", "PyTorch, JAX, TensorFlow, HF"),
        kv("Languages.Quantum", "Qiskit, PennyLane, TFQ"),
        kv("Languages.Math", "Mathematica, LaTeX"),
        blank(),
        kv("Hobbies.Sky", "Nightscape & astrophotography"),
        kv("Hobbies.Cat", "Assisting Sleepy Coder"),
        blank(),
        header("- Contact"),
        kv("Website", "alirad.space"),
        kv("LinkedIn", "alierad"),
        kv("X", "alirad"),
        blank(),
        header("- GitHub Stats"),
        kv2("Repos", f"{s['repos']} {{Contributed: {s['contributed']}}}", "Stars", f"{s['stars']:,}"),
        kv2("Commits", f"{s['commits']:,}", "Followers", f"{s['followers']:,}"),
        kv("Contributions this year", f"{s['contrib_year']:,}"),
    ]


def render(theme, art, lines):
    t = THEMES[theme]
    fs, lh, cw = 15, 20, 9.0  # font size, line height, monospace char width (approx.)
    art_x, info_x, top = 18, 18 + 46 * cw, 32
    rows = max(len(art), len(lines))
    h = top + rows * lh + 14
    w = int(info_x + WIDTH * cw + 22)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" font-family="ConsolasFallback,Consolas,Menlo,monospace" '
           f'width="{w}px" height="{h}px" font-size="{fs}px">',
           "<style>@font-face{src:local('Consolas'),local('Consolas Bold');font-family:'ConsolasFallback';"
           "font-display:swap;-webkit-size-adjust:109%;size-adjust:109%;}"
           + "".join(f".{k}{{fill:{v}}}" for k, v in t.items() if k not in ("bg", "border"))
           + "text,tspan{white-space:pre}</style>",
           f'<rect width="{w}px" height="{h}px" fill="{t["bg"]}" rx="15"/>',
           f'<text x="{art_x}" y="{top}" class="art">']
    for i, row in enumerate(art):
        out.append(f'<tspan x="{art_x}" y="{top + i * lh}">{escape(row)}</tspan>')
    out.append("</text>")
    out.append(f'<text x="{info_x}" y="{top}" fill="{t["text"]}">')
    for i, spans in enumerate(lines):
        y = top + i * lh
        parts = "".join(f'<tspan class="{role}">{escape(txt)}</tspan>' for txt, role in spans)
        out.append(f'<tspan x="{info_x}" y="{y}">{parts}</tspan>')
    out.append("</text></svg>")
    return "\n".join(out)


def main():
    today = dt.date.today()
    art = (ROOT / "ascii_art.txt").read_text().rstrip("\n").split("\n")
    lines = info_lines(stats(), today)
    for theme in THEMES:
        (ROOT / f"{theme}_mode.svg").write_text(render(theme, art, lines))
    print(f"wrote dark_mode.svg and light_mode.svg ({len(lines)} info lines, {len(art)} art rows)")


if __name__ == "__main__":
    main()
