#!/usr/bin/env python3
"""Render GitHub stats card (light + dark) for the profile README.

Usage:
  GITHUB_TOKEN=... python3 scripts/render_stats.py   # writes assets/stats-{light,dark}.svg
No third-party dependencies — only the Python standard library.
"""
import datetime

import json
import os
import pathlib
import urllib.request

LOGIN = os.environ.get("PROFILE_LOGIN", "Lwn666")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

FONT = "'Noto Sans CJK SC','PingFang SC','Microsoft YaHei',system-ui,-apple-system,'Segoe UI',sans-serif"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(privacy: PUBLIC) { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch():
    token = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    u = data["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    best = cur = active = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            active += 1
            best = max(best, cur)
        else:
            cur = 0
    return {
        "weeks": cal["weeks"],
        "total": cal["totalContributions"],
        "streak": cur,
        "longest": best,
        "active": active,
        "repos": u["repositories"]["totalCount"],
        "followers": u["followers"]["totalCount"],
    }


def level(count, max_count):
    if count <= 0:
        return 0
    if max_count <= 0:
        return 1
    ratio = count / max_count
    if ratio > 0.66:
        return 4
    if ratio > 0.33:
        return 3
    if ratio > 0.12:
        return 2
    return 1


def render(data, dark):
    bg = "#0d1117" if dark else "#ffffff"
    border = "#21262d" if dark else "#d0d7de"
    fg = "#e6edf3" if dark else "#0f172a"
    sub = "#8b949e" if dark else "#57606a"
    empty = "#161b22" if dark else "#ebedf0"
    ramp = (["#1e3a8a", "#2563eb", "#3b82f6", "#60a5fa"] if dark
            else ["#bfdbfe", "#60a5fa", "#3b82f6", "#1d4ed8"])

    weeks = data["weeks"]
    max_count = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=1)

    pad = 28
    cell, gap = 11, 3
    step = cell + gap
    grid_y = 66

    cells = []
    for wi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            row = datetime.date.fromisoformat(day["date"]).weekday()
            lv = level(day["contributionCount"], max_count)
            fill = empty if lv == 0 else ramp[lv - 1]
            x = pad + wi * step
            y = grid_y + row * step
            cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{fill}"/>')

    grid_w = len(weeks) * step - gap
    grid_h = 7 * step - gap

    stats = [
        (f"{data['total']}", "最近一年贡献"),
        (f"{data['streak']} 天", "当前连续"),
        (f"{data['longest']} 天", "最长连续"),
        (f"{data['active']}", "活跃天数"),
        (f"{data['repos']}", "公开仓库"),
    ]
    col_w = (2 * pad + grid_w - pad) / len(stats)
    stat_svg = []
    for i, (val, label) in enumerate(stats):
        cx = pad + col_w * i
        stat_svg.append(
            f'<text x="{cx:.0f}" y="{grid_y + grid_h + 44}" font-family="{FONT}" font-size="24" font-weight="700" fill="{fg}">{val}</text>'
            f'<text x="{cx:.0f}" y="{grid_y + grid_h + 66}" font-family="{FONT}" font-size="12.5" fill="{sub}">{label}</text>'
        )

    width = int(2 * pad + grid_w)
    height = grid_y + grid_h + 92
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none" role="img" aria-label="GitHub stats">
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="14" fill="{bg}" stroke="{border}"/>
  <text x="{pad}" y="40" font-family="{FONT}" font-size="16" font-weight="600" fill="{fg}">@{LOGIN} 的 GitHub</text>
  <text x="{width - pad}" y="40" text-anchor="end" font-family="{FONT}" font-size="12.5" fill="{sub}">最近 52 周</text>
  {''.join(cells)}
  {''.join(stat_svg)}
</svg>
'''


def main():
    data = fetch()
    (OUT / "stats-dark.svg").write_text(render(data, True), encoding="utf-8")
    (OUT / "stats-light.svg").write_text(render(data, False), encoding="utf-8")
    print(f"stats: total={data['total']} streak={data['streak']} longest={data['longest']} active={data['active']} repos={data['repos']}")


if __name__ == "__main__":
    main()
