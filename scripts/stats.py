"""Draws assets/readme/status.svg from live GitHub data. Standard library only."""
import json, os, urllib.request, datetime as dt
from collections import Counter
from html import escape

USER = "rudy0senpai"
OUT = "assets/readme/status.svg"

def gql(query, **v):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": v}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]

def fetch():
    uid = gql("query($u:String!){user(login:$u){id}}", u=USER)["user"]["id"]
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).isoformat()
    repos = gql("""query($u:String!,$id:ID!,$since:GitTimestamp!){user(login:$u){
      repositories(first:100,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){nodes{
        stargazerCount primaryLanguage{name}
        defaultBranchRef{target{... on Commit{
          all:history(author:{id:$id}){totalCount}
          recent:history(author:{id:$id},since:$since){totalCount}}}}}}}}""",
        u=USER, id=uid, since=since)["user"]["repositories"]["nodes"]
    commits = [r["defaultBranchRef"]["target"] for r in repos if r["defaultBranchRef"]]
    return {
        "repos": len(repos),
        "commits": sum(c["all"]["totalCount"] for c in commits),
        "recent": sum(c["recent"]["totalCount"] for c in commits),
        "stars": sum(r["stargazerCount"] for r in repos),
        "langs": Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"]).most_common(4),
    }

def render(d):
    s = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 290" font-family="Segoe UI,Helvetica,Arial,sans-serif">',
         '<rect x="2" y="2" width="896" height="286" rx="18" fill="#0d1026" stroke="#5ee7ff" stroke-width="3"/>',
         '<text x="32" y="44" fill="#5ee7ff" font-size="20" font-weight="700" letter-spacing="4">STATUS WINDOW</text>',
         f'<text x="868" y="44" fill="#8b93c9" font-size="14" text-anchor="end">updated {dt.date.today():%d %b %Y}</text>']
    boxes = [("COMMITS", d["commits"]), ("LAST 30 DAYS", d["recent"]), ("REPOSITORIES", d["repos"]), ("STARS", d["stars"])]
    for i, (label, n) in enumerate(boxes):
        x = 32 + i * 212
        s.append(f'<rect x="{x}" y="64" width="200" height="96" rx="12" fill="#171b3d"/>'
                 f'<text x="{x+100}" y="116" fill="#fff" font-size="40" font-weight="800" text-anchor="middle">{n:,}</text>'
                 f'<text x="{x+100}" y="145" fill="#ff7ac6" font-size="13" letter-spacing="2" text-anchor="middle">{label}</text>')
    top = max((n for _, n in d["langs"]), default=1)
    for i, (name, n) in enumerate(d["langs"]):
        y = 184 + i * 26
        s.append(f'<text x="32" y="{y+11}" fill="#e6e8ff" font-size="14">{escape(name)}</text>'
                 f'<rect x="200" y="{y}" width="600" height="12" rx="6" fill="#171b3d"/>'
                 f'<rect x="200" y="{y}" width="{600*n/top:.0f}" height="12" rx="6" fill="#ff7ac6"/>'
                 f'<text x="868" y="{y+11}" fill="#8b93c9" font-size="13" text-anchor="end">{n} repo{"s" if n>1 else ""}</text>')
    return "".join(s) + "</svg>"

def save(d):
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(d))

if __name__ == "__main__":
    save(fetch())
