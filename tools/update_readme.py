"""Refresh the marked blocks in README.md. A source that fails keeps its old block."""
import html, json, os, re, urllib.request

UA = {"User-Agent": "chris-fountoulis-readme/1.0"}
GH = {**UA, "Accept": "application/vnd.github+json"}
if os.environ.get("GITHUB_TOKEN"):
    GH["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

def get(url, headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")

def articles():
    posts = json.loads(get("https://growthofinfluence.com/wp-json/wp/v2/posts?per_page=5&_fields=title,link", UA))
    return "\n".join(f"- [{html.unescape(p['title']['rendered'])}]({p['link']})" for p in posts)

def releases():
    out = []
    for repo in ["chris-fountoulis/ai-search-landscape", "growthofinfluence/agency-os", "growthofinfluence/agency-guardrails"]:
        rel = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest", GH))
        out.append(f"- [{repo.split('/')[1]} {rel['tag_name']}]({rel['html_url']}) ({rel['published_at'][:10]})")
    return "\n".join(out)

def stats():
    md = get("https://raw.githubusercontent.com/chris-fountoulis/ai-search-landscape/main/STATS.md", UA)
    rows = re.findall(r"^\| Rows \| (\d+) \|", md, re.M)
    return f"{rows[0]} AI search optimization companies and {rows[1]} AI agent products"

def replace(text, key, fn):
    try:
        body = fn()
    except Exception as e:  # keep the old block
        print(f"{key}: kept old block ({e})")
        return text
    inline = key == "STATS"
    sep = "" if inline else "\n"
    return re.sub(rf"(<!--{key}:START-->).*?(<!--{key}:END-->)",
                  lambda m: m.group(1) + sep + body + sep + m.group(2), text, flags=re.S)

text = open("README.md", encoding="utf-8").read()
new = text
for key, fn in [("ARTICLES", articles), ("RELEASES", releases), ("STATS", stats)]:
    new = replace(new, key, fn)
if new != text:
    open("README.md", "w", encoding="utf-8").write(new)
    print("README updated")
else:
    print("no change")
