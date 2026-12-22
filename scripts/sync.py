"""Refresh the managed profile sections from public GitHub repository data."""
import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "vishnuu2007")
LOGOS = {"Python":"python","C":"c","C++":"cplusplus","C#":"csharp",
         "HTML":"html5","CSS":"css3","JavaScript":"javascript",
         "TypeScript":"typescript","React":"react","Java":"openjdk",
         "Go":"go","Rust":"rust","Shell":"gnubash","PHP":"php"}

def api(path, optional=False):
    headers={"Accept":"application/vnd.github+json","User-Agent":"profile-sync"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"]="Bearer "+os.environ["GITHUB_TOKEN"]
    req=urllib.request.Request("https://api.github.com"+path,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=40) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if optional and exc.code==404:
            return None
        raise

def file_content(repo, name):
    result=api(f"/repos/{repo}/contents/{name}",optional=True)
    if not result or result.get("encoding")!="base64":
        return ""
    return base64.b64decode(result["content"]).decode("utf-8",errors="replace")

def stack_for(repo):
    full=repo["full_name"]
    langs=api(f"/repos/{full}/languages")
    stack=list(langs)[:4]
    package=file_content(full,"package.json")
    if package:
        try:
            data=json.loads(package)
            deps={**data.get("dependencies",{}),**data.get("devDependencies",{})}
            for key,label in [("react","React"),("next","Next.js"),("vue","Vue"),("express","Express")]:
                if key in deps: stack.append(label)
        except (ValueError,TypeError):
            pass
    requirements=file_content(full,"requirements.txt")
    if any(line.strip().lower().startswith("flask") for line in requirements.splitlines()):
        stack.append("Flask")
    if any(line.strip().lower().startswith("django") for line in requirements.splitlines()):
        stack.append("Django")
    return list(dict.fromkeys(stack)) or ["—"]

def cell(value):
    return str(value).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","&#124;").replace("\n"," ")

def badge(name):
    label=urllib.parse.quote(name.replace("-","--"),safe="")
    logo=LOGOS.get(name)
    suffix=f"&logo={logo}&logoColor=white" if logo else ""
    return f"![{cell(name)}](https://img.shields.io/badge/{label}-242d60?style=flat-square{suffix})"

def main():
    config=json.loads((ROOT/"profile.json").read_text())
    profile=api(f"/users/{USER}")
    bio=profile.get("bio")
    about=(cell(bio) if bio and bio!=config.get("github_bio_baseline") else config["about"])
    socials=api(f"/users/{USER}/social_accounts")
    linkedin=next((a["url"] for a in socials if urllib.parse.urlparse(a.get("url","")).hostname
                   in ("linkedin.com","www.linkedin.com")),config["linkedin"])
    repos=[]
    page=1
    while True:
        batch=api(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["fork"] and r["name"].lower()!=USER.lower())
        if len(batch)<100: break
        page+=1
    repos.sort(key=lambda r:r["pushed_at"] or "",reverse=True)
    rows=["| Repository | Description | Stack |","| --- | --- | --- |"]
    detected=[]
    for repo in repos:
        stack=stack_for(repo)
        detected.extend(x for x in stack if x!="—")
        rows.append(f'| [{cell(repo["name"])}]({repo["html_url"]}) | {cell(repo["description"] or "No description provided yet.")} | {cell(" · ".join(stack))} |')
    skills=list(dict.fromkeys(config["skills"]+detected))
    sections=("## About\n\n"+about+"\n\n"+
              "[LinkedIn]("+linkedin+")\n\n## Repositories\n\n"+
              "\n".join(rows)+"\n\n## Languages & tools\n\n"+
              " ".join(badge(s) for s in skills))
    readme=ROOT/"README.md"
    original=readme.read_text()
    start="<!-- profile-sync:start -->"
    end="<!-- profile-sync:end -->"
    if start not in original or end not in original:
        raise RuntimeError("README synchronization markers missing")
    before,rest=original.split(start,1)
    _,after=rest.split(end,1)
    readme.write_text(before+start+"\n\n"+sections+"\n\n"+end+after)
    print(f"Synced {len(repos)} repositories and {len(skills)} skills")

if __name__=="__main__":
    main()
