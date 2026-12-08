"""Refresh the marked blocks in README.md. A source that fails keeps its old block."""
import html, json, os, re, urllib.request

UA = {"User-Agent": "chris-fountoulis-readme/1.0"}
GH = {**UA, "Accept": "application/vnd.github+json"}
if os.environ.get("GITHUB_TOKEN"):
    GH["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

POSTS = "https://growthofinfluence.com/wp-json/wp/v2/posts?per_page=5&_fields=title,link&categories_exclude=14"  # 14 = TIL letters
REPOS = ["chris-fountoulis/ai-search-landscape", "growthofinfluence/agency-os", "growthofinfluence/agency-guardrails"]


def get(url, headers):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def clean_title(raw):
    t = html.unescape(re.sub(r"<[^>]*>", "", raw))  # rendered titles can carry inline HTML
    t = re.sub(r"\s*[\u2013\u2014]\s*", ": ", t)  # house rule: no en or em dashes
    t = re.sub(r"\s*[\u2600-\u27bf\ufe0f\u200d\U0001f000-\U0001faff]+", "", t).strip()  # house rule: no emoji
    return t.replace("<", "&lt;").replace("[", "\\[").replace("]", "\\]")


def articles():
    posts = json.loads(get(POSTS, UA))
    if not posts:
        raise ValueError("no posts returned")
    return "\n".join(f"- [{clean_title(p['title']['rendered'])}]({p['link']})" for p in posts)


def releases(old_block):
    old = {m.group(1): m.group(0) for m in re.finditer(r"^- \[([\w.-]+) v.*$", old_block, re.M)}
    out = []
    for repo in REPOS:
        name = repo.split("/")[1]
        try:
            rel = json.loads(get(f"https://api.github.com/repos/{repo}/releases/latest", GH))
            out.append(f"- [{name} {rel['tag_name']}]({rel['html_url']}) ({rel['published_at'][:10]})")
        except Exception as e:  # keep this repo's old line, refresh the others
            print(f"RELEASES {repo}: kept old line ({e})")
            if name in old:
                out.append(old[name])
    if not out:
        raise ValueError("no release lines")
    return "\n".join(out)


def stats():
    md = get("https://raw.githubusercontent.com/chris-fountoulis/ai-search-landscape/main/STATS.md", UA)

    def rows(heading):
        section = md.split(heading, 1)[1]
        return re.search(r"^\| Rows \| (\d+) \|", section, re.M).group(1)

    return (f"{rows('## AI Search Optimization Companies')} AI search optimization companies and "
            f"{rows('## AI Agent Companies')} AI agent products")


def block(text, key):
    m = re.search(rf"<!--{key}:START-->(.*?)<!--{key}:END-->", text, re.S)
    return m.group(1) if m else ""


def replace(text, key, fn):
    try:
        body = fn()
    except Exception as e:
        print(f"{key}: kept old block ({e})")
        return text
    sep = "" if key == "STATS" else "\n"
    new, n = re.subn(rf"(<!--{key}:START-->).*?(<!--{key}:END-->)",
                     lambda m: m.group(1) + sep + body + sep + m.group(2), text, flags=re.S)
    if n == 0:
        print(f"{key}: marker not found in README.md")
    return new


text = open("README.md", encoding="utf-8").read()
new = text
for key, fn in [("ARTICLES", articles), ("RELEASES", lambda: releases(block(text, "RELEASES"))), ("STATS", stats)]:
    new = replace(new, key, fn)
if new != text:
    open("README.md", "w", encoding="utf-8").write(new)
    print("README updated")
else:
    print("no change")
