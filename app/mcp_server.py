import os
import json
import httpx
from pathlib import Path
from fastmcp import FastMCP

mcp = FastMCP("github-card-generator")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GOOGLE_CLOUD_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT", "")

STATIC_DIR = Path(__file__).parent / "static" / "cards"
STATIC_DIR.mkdir(parents=True, exist_ok=True)


@mcp.tool()
async def scrape_github(username: str) -> dict:
    """Fetch public GitHub profile and top repos for a username."""
    async with httpx.AsyncClient() as client:
        user_resp = await client.get(
            f"https://api.github.com/users/{username}",
            headers={"Accept": "application/vnd.github+json"},
            timeout=10,
        )
        if user_resp.status_code == 404:
            raise ValueError(f"GitHub user '{username}' not found.")
        user_resp.raise_for_status()
        user = user_resp.json()

        repos_resp = await client.get(
            f"https://api.github.com/users/{username}/repos",
            params={"sort": "stars", "per_page": 6},
            headers={"Accept": "application/vnd.github+json"},
            timeout=10,
        )
        repos_resp.raise_for_status()
        repos = repos_resp.json()

    lang_counts: dict[str, int] = {}
    for r in repos:
        if r.get("language"):
            lang_counts[r["language"]] = lang_counts.get(r["language"], 0) + 1

    top_langs = sorted(lang_counts, key=lambda l: lang_counts[l], reverse=True)

    top_repos = [
        {
            "name": r["name"],
            "stars": r["stargazers_count"],
            "language": r.get("language"),
            "description": r.get("description", ""),
        }
        for r in repos[:6]
    ]

    return {
        "login": user["login"],
        "name": user.get("name") or user["login"],
        "bio": user.get("bio", ""),
        "location": user.get("location", ""),
        "avatar_url": user["avatar_url"],
        "public_repos": user["public_repos"],
        "followers": user["followers"],
        "following": user["following"],
        "top_repos": top_repos,
        "top_languages": top_langs,
    }


@mcp.tool()
async def analyze_profile(github_data: dict) -> dict:
    """Use Gemini 2.5 Flash to analyze a GitHub profile and return vibe, skills, fun fact, and theme."""
    prompt = f"""You are a GitHub profile analyst. Given this developer's GitHub data, return ONLY valid JSON — no markdown, no backticks, no commentary.

Data:
{json.dumps(github_data, indent=2)}

Return exactly:
{{
  "developer_vibe": "one clever sentence describing their personality/focus",
  "top_skills": ["skill1", "skill2", "skill3"],
  "fun_fact": "something clever inferred from their repos/stats",
  "card_theme": "one of: hacker | builder | researcher | designer | open-source-hero"
}}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    async with httpx.AsyncClient() as client:
        resp = await client.post(url, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()

    raw = data["candidates"][0]["content"]["parts"][0]["text"]
    cleaned = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(cleaned)


@mcp.tool()
async def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generate a self-contained HTML dev card string."""
    theme_styles = {
        "hacker": {"bg": "#0d1117", "fg": "#00ff41", "accent": "#39ff14", "surface": "#161b22"},
        "builder": {"bg": "#ffffff", "fg": "#1a1a2e", "accent": "#4361ee", "surface": "#f0f4ff"},
        "researcher": {"bg": "#1a1a2e", "fg": "#e2e8f0", "accent": "#7c3aed", "surface": "#16213e"},
        "designer": {"bg": "#fdf4ff", "fg": "#3b0764", "accent": "#a855f7", "surface": "#f3e8ff"},
        "open-source-hero": {"bg": "#0f172a", "fg": "#f1f5f9", "accent": "#f59e0b", "surface": "#1e293b"},
    }
    theme = analysis.get("card_theme", "builder")
    s = theme_styles.get(theme, theme_styles["builder"])

    skills_html = "".join(
        f'<span style="background:{s["accent"]}22;color:{s["accent"]};padding:4px 12px;border-radius:999px;font-size:12px;margin:3px;">{sk}</span>'
        for sk in analysis.get("top_skills", [])
    )

    repos_html = "".join(
        f"""<div style="background:{s['surface']};border-radius:8px;padding:10px 14px;margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;">
          <div>
            <div style="font-size:13px;font-weight:500;color:{s['fg']};">{r['name']}</div>
            <div style="font-size:11px;color:{s['fg']}88;margin-top:2px;">{(r.get('description') or '')[:60]}</div>
          </div>
          <div style="text-align:right;flex-shrink:0;margin-left:12px;">
            <div style="font-size:11px;color:{s['fg']}66;">{r.get('language') or ''}</div>
            <div style="font-size:11px;color:{s['accent']};margin-top:2px;">★ {r.get('stars', 0)}</div>
          </div>
        </div>"""
        for r in github_data.get("top_repos", [])[:3]
    )

    name = github_data.get("name") or github_data.get("login", username)
    initials = "".join(w[0] for w in name.split()[:2]).upper()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>{name} — GitHub Dev Card</title>
<style>
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: {s['bg']}; display: flex; justify-content: center; align-items: center; min-height: 100vh; padding: 2rem; box-sizing: border-box; }}
</style>
</head>
<body>
<div style="background:{s['surface']};border-radius:16px;padding:2rem;max-width:480px;width:100%;box-shadow:0 8px 32px rgba(0,0,0,0.3);">
  <div style="display:flex;align-items:center;gap:16px;margin-bottom:1.5rem;">
    <img src="{github_data.get('avatar_url', '')}" alt="{name}" onerror="this.style.display='none';document.getElementById('initials').style.display='flex';"
      style="width:72px;height:72px;border-radius:50%;border:2px solid {s['accent']};"/>
    <div id="initials" style="display:none;width:72px;height:72px;border-radius:50%;background:{s['accent']}33;color:{s['accent']};font-size:24px;font-weight:500;align-items:center;justify-content:center;flex-shrink:0;">{initials}</div>
    <div>
      <div style="font-size:20px;font-weight:600;color:{s['fg']};">{name}</div>
      <div style="font-size:13px;color:{s['fg']}88;">@{github_data.get('login', username)}</div>
      {f'<div style="font-size:12px;color:{s["fg"]}66;margin-top:4px;">📍 {github_data.get("location")}</div>' if github_data.get('location') else ''}
    </div>
  </div>
  <div style="font-size:14px;color:{s['fg']}bb;line-height:1.6;font-style:italic;padding:12px;background:{s['bg']};border-radius:8px;border-left:3px solid {s['accent']};margin-bottom:1.25rem;">
    {analysis.get('developer_vibe', '')}
  </div>
  <div style="display:flex;flex-wrap:wrap;gap:4px;margin-bottom:1.25rem;">
    <span style="background:{s['accent']};color:{s['bg']};padding:4px 12px;border-radius:999px;font-size:12px;font-weight:600;">{theme.replace('-', ' ').title()}</span>
    {skills_html}
  </div>
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:1.25rem;">
    <div style="background:{s['bg']};border-radius:8px;padding:12px;text-align:center;">
      <div style="font-size:20px;font-weight:600;color:{s['accent']};">{github_data.get('public_repos', 0)}</div>
      <div style="font-size:11px;color:{s['fg']}66;margin-top:2px;">Repos</div>
    </div>
    <div style="background:{s['bg']};border-radius:8px;padding:12px;text-align:center;">
      <div style="font-size:20px;font-weight:600;color:{s['accent']};">{github_data.get('followers', 0)}</div>
      <div style="font-size:11px;color:{s['fg']}66;margin-top:2px;">Followers</div>
    </div>
    <div style="background:{s['bg']};border-radius:8px;padding:12px;text-align:center;">
      <div style="font-size:20px;font-weight:600;color:{s['accent']};">{github_data.get('following', 0)}</div>
      <div style="font-size:11px;color:{s['fg']}66;margin-top:2px;">Following</div>
    </div>
  </div>
  <div style="font-size:12px;font-weight:500;color:{s['fg']}55;text-transform:uppercase;letter-spacing:0.05em;margin-bottom:8px;">Top Repositories</div>
  {repos_html}
  <div style="border-top:1px solid {s['fg']}11;margin-top:1rem;padding-top:1rem;font-size:12px;color:{s['fg']}55;">
    💡 {analysis.get('fun_fact', '')}
  </div>
</div>
</body>
</html>"""
    return html


@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """Save the HTML card to static/cards/{username}.html and return the relative URL."""
    path = STATIC_DIR / f"{username}.html"
    path.write_text(html, encoding="utf-8")
    return f"/card/{username}"


if __name__ == "__main__":
    mcp.run()
