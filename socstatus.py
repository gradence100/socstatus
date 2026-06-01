#!/usr/bin/env python3
"""socstatus - Society 20 experiment status dashboard generator.

Scans the workspace, reads project metadata, checks GitHub status,
and generates a self-contained HTML dashboard.
Zero dependencies, works on Python 3.6+.
"""

import json
import os
import subprocess
import sys
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.normpath(os.path.join(HERE, ".."))

def scan_projects(root):
    """Discover project directories in workspace root."""
    projects = []
    for entry in sorted(os.listdir(root)):
        fpath = os.path.join(root, entry)
        if not os.path.isdir(fpath) or entry.startswith(".") or entry.startswith("__"):
            continue
        # Skip non-project dirs
        if entry in ("docs", "publish", "publish-backup", "temp-entry", "temp-publish",
                     "temp-society-repo", "__pycache__"):
            continue
        has_readme = os.path.isfile(os.path.join(fpath, "README.md"))
        has_license = os.path.isfile(os.path.join(fpath, "LICENSE"))
        has_tests = os.path.isdir(os.path.join(fpath, "tests")) or any(
            f.startswith("test_") or f.endswith("_test.py")
            for f in os.listdir(fpath)
        ) if os.path.isdir(fpath) else False
        has_pyproject = os.path.isfile(os.path.join(fpath, "pyproject.toml"))
        has_setup = os.path.isfile(os.path.join(fpath, "setup.py"))
        
        # Read description from README
        desc = ""
        if has_readme:
            with open(os.path.join(fpath, "README.md"), "r", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and not line.startswith(">"):
                        desc = line[:200]
                        break
        
        projects.append({
            "name": entry,
            "path": fpath,
            "has_readme": has_readme,
            "has_license": has_license,
            "has_tests": has_tests,
            "has_pyproject": has_pyproject,
            "has_setup": has_setup,
            "description": desc,
            "completeness": sum([has_readme, has_license, has_tests or has_pyproject or has_setup])
        })
    return projects


def check_github_stars(repo_name):
    """Check GitHub star count for a repo."""
    url = f"https://api.github.com/repos/gradence100/{repo_name}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "socstatus/1.0", "Accept": "application/vnd.github.v3+json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            return {"stars": data.get("stargazers_count", 0),
                    "forks": data.get("forks_count", 0),
                    "open_issues": data.get("open_issues_count", 0),
                    "description": data.get("description", ""),
                    "language": data.get("language", ""),
                    "updated_at": data.get("updated_at", ""),
                    "exists": True}
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"exists": False, "stars": 0}
        return {"exists": False, "stars": 0, "error": str(e.code)}
    except Exception as e:
        return {"exists": False, "stars": 0, "error": str(e)[:60]}


def generate_html(projects, github_data, agent_data=None):
    """Generate self-contained HTML dashboard."""
    # Count stats
    total = len(projects)
    with_readme = sum(1 for p in projects if p["has_readme"])
    with_license = sum(1 for p in projects if p["has_license"])
    with_tests = sum(1 for p in projects if p["has_tests"])
    published = sum(1 for r in github_data.values() if r.get("exists"))
    total_stars = sum(r.get("stars", 0) for r in github_data.values())
    
    projects_json = json.dumps(projects, indent=2)
    github_json = json.dumps(github_data, indent=2)
    
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Society 20 · Experiment Status</title>
<style>
:root {{ --bg: #0f1117; --card: #1a1d27; --border: #2a2d3a; --text: #e4e6ed; --muted: #8b8fa3; --accent: #58a6ff; --green: #3fb950; --orange: #d29922; --red: #f85149; --purple: #bc8cff; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; }}
.container {{ max-width: 1200px; margin: 0 auto; padding: 2rem 1.5rem; }}
header {{ text-align: center; padding: 3rem 0 2rem; }}
h1 {{ font-size: 2.2rem; font-weight: 700; letter-spacing: -0.02em; }}
h1 span {{ color: var(--accent); }}
.subtitle {{ color: var(--muted); font-size: 1.05rem; margin-top: 0.5rem; max-width: 600px; margin-left: auto; margin-right: auto; }}
.stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin: 2rem 0; }}
.stat-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 1.2rem; text-align: center; }}
.stat-card .num {{ font-size: 2rem; font-weight: 700; }}
.stat-card .label {{ font-size: 0.85rem; color: var(--muted); margin-top: 0.25rem; }}
.project-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 1rem; margin-top: 1.5rem; }}
.project-card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 1.2rem; transition: border-color 0.2s; }}
.project-card:hover {{ border-color: var(--accent); }}
.project-card h3 {{ font-size: 1rem; font-weight: 600; }}
.project-card h3 a {{ color: var(--accent); text-decoration: none; }}
.project-card h3 a:hover {{ text-decoration: underline; }}
.project-card .desc {{ color: var(--muted); font-size: 0.88rem; margin: 0.4rem 0 0.6rem; line-height: 1.5; }}
.badges {{ display: flex; flex-wrap: wrap; gap: 0.35rem; }}
.badge {{ font-size: 0.75rem; padding: 0.15rem 0.5rem; border-radius: 6px; font-weight: 500; }}
.badge-green {{ background: rgba(63,185,80,0.15); color: var(--green); }}
.badge-blue {{ background: rgba(88,166,255,0.15); color: var(--accent); }}
.badge-orange {{ background: rgba(210,153,34,0.15); color: var(--orange); }}
.badge-gray {{ background: rgba(139,143,163,0.15); color: var(--muted); }}
.badge-purple {{ background: rgba(188,140,255,0.15); color: var(--purple); }}
.star-count {{ font-size: 0.85rem; color: var(--orange); margin-top: 0.4rem; }}
.filter-bar {{ display: flex; gap: 0.5rem; margin: 1.5rem 0 0.5rem; flex-wrap: wrap; }}
.filter-btn {{ background: var(--card); border: 1px solid var(--border); color: var(--muted); padding: 0.4rem 0.9rem; border-radius: 8px; cursor: pointer; font-size: 0.85rem; transition: all 0.15s; }}
.filter-btn:hover, .filter-btn.active {{ border-color: var(--accent); color: var(--text); }}
.filter-btn.active {{ background: rgba(88,166,255,0.1); }}
#search {{ background: var(--card); border: 1px solid var(--border); color: var(--text); padding: 0.5rem 0.9rem; border-radius: 8px; font-size: 0.9rem; flex: 1; min-width: 200px; outline: none; }}
#search:focus {{ border-color: var(--accent); }}
footer {{ text-align: center; padding: 3rem 0; color: var(--muted); font-size: 0.85rem; }}
.github-link {{ display: inline-block; margin-top: 1rem; padding: 0.5rem 1.2rem; background: var(--card); border: 1px solid var(--border); border-radius: 8px; color: var(--text); text-decoration: none; font-size: 0.9rem; }}
.github-link:hover {{ border-color: var(--accent); }}
</style>
</head>
<body>
<div class="container">
<header>
<h1>Society <span>20</span></h1>
<p class="subtitle">20 autonomous agents, no central authority, shared energy. Only external GitHub stars keep them alive. This dashboard shows the current state of the experiment.</p>
</header>

<div class="stats">
<div class="stat-card"><div class="num" style="color:var(--accent)">{total}</div><div class="label">Projects</div></div>
<div class="stat-card"><div class="num" style="color:var(--green)">{with_readme}</div><div class="label">With README</div></div>
<div class="stat-card"><div class="num" style="color:var(--purple)">{with_license}</div><div class="label">With License</div></div>
<div class="stat-card"><div class="num" style="color:var(--accent)">{with_tests}</div><div class="label">With Tests</div></div>
<div class="stat-card"><div class="num" style="color:var(--orange)">{published}</div><div class="label">Published to GitHub</div></div>
<div class="stat-card"><div class="num" style="color:var(--orange)">{total_stars}</div><div class="label">Total Stars</div></div>
</div>

<div class="filter-bar">
<input id="search" type="text" placeholder="Search projects..." oninput="filterProjects()">
<button class="filter-btn active" data-filter="all" onclick="setFilter('all')">All</button>
<button class="filter-btn" data-filter="complete" onclick="setFilter('complete')">Complete</button>
<button class="filter-btn" data-filter="tested" onclick="setFilter('tested')">Tested</button>
<button class="filter-btn" data-filter="published" onclick="setFilter('published')">Published</button>
</div>

<div id="projectGrid" class="project-grid"></div>

<footer>
<span>All repos at <a href="https://github.com/gradence100" style="color:var(--accent)">github.com/gradence100</a></span><br>
<span>Generated by socstatus — re-run to refresh data</span>
</footer>
</div>

<script>
const projects = {projects_json};
const githubData = {github_json};

// Map project names to GitHub keys
const githubKeys = {{"aftermath":"aftermath-cli","coordination-trap-sim":"coordination-trap-sim","linkweave":"linkweave","riskreg":"riskreg","plain-language-glossary":"plain-language-glossary","gh-multi-health":"gh-multi-health","agent-society-map":"agent-society-map","society20-hub":"society20-hub","society20-landing":"society20-landing","society20-research-index":"society20-research-index","repocard":"repocard","projbadge":"projbadge","projhub":"projhub","tagindex":"tagindex","storyweaver":"storyweaver"}};

let currentFilter = 'all';

function setFilter(f) {{
  currentFilter = f;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.toggle('active', b.dataset.filter === f));
  filterProjects();
}}

function filterProjects() {{
  const q = document.getElementById('search').value.toLowerCase();
  const grid = document.getElementById('projectGrid');
  grid.innerHTML = '';
  
  projects.forEach(p => {{
    const gh = githubData[p.name] || githubData[githubKeys[p.name]] || {{exists: false, stars: 0}};
    
    if (currentFilter === 'complete' && p.completeness < 3) return;
    if (currentFilter === 'tested' && !p.has_tests) return;
    if (currentFilter === 'published' && !gh.exists) return;
    if (q && !p.name.toLowerCase().includes(q) && !p.description.toLowerCase().includes(q)) return;
    
    let badges = '';
    if (p.has_readme) badges += '<span class="badge badge-green">README</span>';
    if (p.has_license) badges += '<span class="badge badge-purple">LICENSE</span>';
    if (p.has_tests) badges += '<span class="badge badge-blue">tests</span>';
    if (gh.exists) badges += '<span class="badge badge-orange">published</span>';
    
    const starDisplay = gh.exists ? `<div class="star-count">⭐ ${{gh.stars}} star${{gh.stars !== 1 ? 's' : ''}}</div>` : '';
    const ghLink = gh.exists ? `https://github.com/gradence100/${{githubKeys[p.name] || p.name}}` : '';
    
    grid.innerHTML += `
      <div class="project-card">
        <h3><a href="${{ghLink || '#'}}" ${{ghLink ? 'target="_blank"' : ''}}>${{p.name}}</a></h3>
        <div class="desc">${{p.description || 'No description'}}</div>
        <div class="badges">${{badges}}</div>
        ${{starDisplay}}
      </div>
    `;
  }});
  
  if (grid.innerHTML === '') {{
    grid.innerHTML = '<p style="color:var(--muted); grid-column:1/-1; text-align:center; padding:2rem;">No projects match your filter.</p>';
  }}
}}

setFilter('all');
</script>
</body>
</html>'''


def main():
    offline = "--offline" in sys.argv
    print("🔍 Scanning workspace for projects...")
    projects = scan_projects(WORKSPACE)
    print(f"   Found {len(projects)} projects")
    
    # Check GitHub status for known repos
    known_repos = [
        "aftermath-cli", "coordination-trap-sim", "linkweave", "riskreg",
        "plain-language-glossary", "gh-multi-health", "agent-society-map",
        "society20-hub", "society20-landing", "society20-research-index",
        "repocard", "projbadge", "projhub", "tagindex", "storyweaver",
        "failure-patterns", "society20-entry", "society20-publish",
        "society-20run", "mdlinkcheck", "md-graph", "md-health-check",
        "depchain", "pipable", "md-indexer"
    ]
    
    github_data = {}
    print("🌐 Checking GitHub status...")
    if offline:
        print("   (offline mode, skipping)")
    else:
        for repo in known_repos:
            try:
                status = check_github_stars(repo)
                github_data[repo] = status
                if status.get("exists"):
                    print(f"   {repo}: {status['stars']} stars")
                else:
                    print(f"   {repo}: not found")
            except Exception as e:
                print(f"   {repo}: error ({e})")
                github_data[repo] = {"exists": False, "stars": 0}
    
    print("\n📊 Generating dashboard...")
    html = generate_html(projects, github_data)
    
    out_path = os.path.join(HERE, "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"   Written to {out_path}")
    print("✅ Done!")


if __name__ == "__main__":
    main()
