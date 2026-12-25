"""Build dark_mode.svg and light_mode.svg for the GitHub profile README.

Edit INFO below to change the text. Stats are fetched from GitHub when
GITHUB_TOKEN is set; otherwise the last values in stats.json are used.
Standard library only.
"""
import datetime
import json
import os
import urllib.request
from xml.sax.saxutils import escape

USER = "muhibullamahbub"
TITLE = "sam@muhibullamahbub"

# (label, value) rows. None = blank line. ("# Name",) = section heading.
INFO = [
    ("Name", "Muhibulla Mahbub (SAM)"),
    ("Location", "Dhaka, Bangladesh"),
    ("Uptime", "{uptime}"),
    None,
    ("Languages.Programming", "Python, JavaScript"),
    ("Languages.Markup", "HTML, CSS"),
    ("Languages.Real", "Bangla, English"),
    None,
    ("Projects.CLI", "OMEN (Python, open source)"),
    ("Projects.Concept", "C2E"),
    ("Hobbies.Art", "Pencil & paper drawing"),
    ("Hobbies.Music", "Guitar"),
    None,
    ("# Contact",),
    ("Email", "muhibulla.mahbub@gmail.com"),
    ("Website", "muhibullamahbub.github.io/sam"),
    ("LinkedIn", "muhibulla-mahbub-117637434"),
    ("Linktree", "muhibulla.mahbub"),
    None,
    ("# GitHub Stats",),
    ("Repos", "{repos}"),
    ("Stars", "{stars}"),
    ("Followers", "{followers}"),
    ("Commits", "{commits}"),
    ("Lines of Code", "{loc}"),
]

THEMES = {
    "dark": {"bg": "#161b22", "text": "#c9d1d9", "key": "#bef264",
             "value": "#a5d6ff", "dim": "#616e7f"},
    "light": {"bg": "#f6f8fa", "text": "#24292f", "key": "#4d7c0f",
              "value": "#0a3069", "dim": "#afb8c1"},
}

WIDTH = 58              # characters per info line
CHAR_W = 8.4            # info panel character width in px
ART_W, ART_LH = 4.15, 7.0


def graphql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=60) as res:
        body = json.load(res)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch_stats():
    """Public repositories owned by USER (forks excluded)."""
    user = graphql(
        "query($login:String!){user(login:$login){id createdAt followers{totalCount}}}",
        login=USER)["user"]

    repos, cursor = [], None
    while True:
        page = graphql(
            """query($login:String!,$cursor:String){user(login:$login){
              repositories(first:100,after:$cursor,ownerAffiliations:OWNER,
                           privacy:PUBLIC,isFork:false){
                nodes{name stargazerCount}
                pageInfo{hasNextPage endCursor}}}}""",
            login=USER, cursor=cursor)["user"]["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    commits = added = deleted = 0
    for repo in repos:
        cursor = None
        while True:
            ref = graphql(
                """query($owner:String!,$name:String!,$id:ID!,$cursor:String){
                  repository(owner:$owner,name:$name){defaultBranchRef{target{
                    ... on Commit{history(first:100,after:$cursor,author:{id:$id}){
                      nodes{additions deletions}
                      pageInfo{hasNextPage endCursor}}}}}}}""",
                owner=USER, name=repo["name"], id=user["id"], cursor=cursor
            )["repository"]["defaultBranchRef"]
            if not ref:  # empty repository
                break
            history = ref["target"]["history"]
            for node in history["nodes"]:
                commits += 1
                added += node["additions"]
                deleted += node["deletions"]
            if not history["pageInfo"]["hasNextPage"]:
                break
            cursor = history["pageInfo"]["endCursor"]

    return {
        "created": user["createdAt"][:10],
        "repos": len(repos),
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": user["followers"]["totalCount"],
        "commits": commits,
        "added": added,
        "deleted": deleted,
    }


def uptime(created):
    if not created:
        return "-"
    start = datetime.date.fromisoformat(created)
    today = datetime.date.today()
    months = (today.year - start.year) * 12 + today.month - start.month
    if today.day < start.day:
        months -= 1
    years, months = divmod(months, 12)
    return f"{years}y {months}m on GitHub"


def values(stats):
    def num(key):
        return f"{stats[key]:,}" if key in stats else "-"

    loc = "-"
    if "added" in stats:
        loc = f"{stats['added']:,}++, {stats['deleted']:,}--"
    return {
        "uptime": uptime(stats.get("created")), "repos": num("repos"),
        "stars": num("stars"), "followers": num("followers"),
        "commits": num("commits"), "loc": loc,
    }


def span(cls, text):
    return f'<tspan class="{cls}">{escape(text)}</tspan>'


def line(y, body, chars):
    return (f'<text x="430" y="{y}" textLength="{chars * CHAR_W:.1f}" '
            f'lengthAdjust="spacingAndGlyphs">{body}</text>')


def heading(y, title):
    rule = " " + "\u2500" * (WIDTH - len(title) - 1)
    return line(y, span("key", title) + span("dim", rule), WIDTH)


def render(mode, data):
    theme = THEMES[mode]
    with open(f"ascii_{mode}.txt", encoding="utf-8") as f:
        art = f.read().rstrip("\n").split("\n")
    height = int(len(art) * ART_LH) + 36

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="985" height="{height}" '
        f'viewBox="0 0 985 {height}" font-family="Consolas,Menlo,\'DejaVu Sans Mono\',monospace" '
        'role="img" aria-label="Muhibulla Mahbub (SAM) GitHub profile">',
        f"<style>text{{white-space:pre;fill:{theme['text']};font-size:14px}}"
        f".key{{fill:{theme['key']}}}.value{{fill:{theme['value']}}}"
        f".dim{{fill:{theme['dim']}}}.art{{font-size:6.9px;font-weight:bold}}</style>",
        f'<rect width="985" height="{height}" rx="15" fill="{theme["bg"]}"/>',
    ]
    for i, row in enumerate(art):
        out.append(
            f'<text class="art" xml:space="preserve" x="15" y="{24 + i * ART_LH:.1f}" '
            f'textLength="{len(row) * ART_W:.1f}" lengthAdjust="spacingAndGlyphs">{escape(row)}</text>')

    step = 19.5
    y = (height - step * len(INFO)) / 2 + step / 2
    out.append(heading(round(y - step / 2, 1), TITLE))
    y += step
    for row in INFO:
        if row and row[0].startswith("# "):
            out.append(heading(round(y, 1), "- " + row[0][2:]))
        elif row:
            label, value = row[0], row[1].format(**data)
            dots = WIDTH - len(label) - len(value) - 5
            if dots < 1:
                raise ValueError(f"'{label}' is too long by {1 - dots} characters")
            body = (span("dim", ". ") + span("key", label) + ":"
                    + span("dim", " " + "." * dots + " ") + span("value", value))
            out.append(line(round(y, 1), body, WIDTH))
        y += step
    out.append("</svg>")
    with open(f"{mode}_mode.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if os.environ.get("GITHUB_TOKEN"):
        stats = fetch_stats()
        with open("stats.json", "w") as f:
            json.dump(stats, f, indent=2)
    elif os.path.exists("stats.json"):
        with open("stats.json") as f:
            stats = json.load(f)
    else:
        stats = {}
    for mode in THEMES:
        render(mode, values(stats))


if __name__ == "__main__":
    main()
