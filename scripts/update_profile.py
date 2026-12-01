import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = sys.argv[1] if len(sys.argv) > 1 else "manthansharma17"
RED, DEEP, INK, BG, MUTED, TEXT = "#E3162B", "#6B0000", "#0A0000", "#0A0A0A", "#7A7A7A", "#BFBFBF"
FONT = "font-family=\"'Segoe UI', Verdana, sans-serif\""
TITLE_FONT = "font-family=\"Impact, 'Arial Black', sans-serif\""


def load_days():
    raw = json.loads((ROOT / "game/contributions.json").read_text())
    cal = raw["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(date.fromisoformat(d["date"]), d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return cal["totalContributions"], days


def streaks(days):
    today = days[-1][0]
    current, i = 0, len(days) - 1
    if days[i][1] == 0 and days[i][0] == today:
        i -= 1
    while i >= 0 and days[i][1] > 0:
        current += 1
        i -= 1
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    return current, longest


def card(width, height, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="10" fill="{BG}" stroke="{RED}" stroke-opacity=".35"/>'
        f"{body}</svg>\n"
    )


def activity_graph(days):
    recent = days[-31:]
    w, h, left, right, top, bottom = 900, 300, 50, 20, 60, 50
    pw, ph = w - left - right, h - top - bottom
    peak = max(4, -(-max(c for _, c in recent) // 4) * 4)
    step = pw / (len(recent) - 1)
    pts = [(left + i * step, top + ph - c / peak * ph) for i, (_, c) in enumerate(recent)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{left},{top + ph} {line} {left + pw},{top + ph}"
    grid = "".join(
        f'<line x1="{left}" x2="{left + pw}" y1="{top + ph - k / 4 * ph:.1f}" y2="{top + ph - k / 4 * ph:.1f}" stroke="#2A2A2A"/>'
        f'<text x="{left - 10}" y="{top + ph - k / 4 * ph + 4:.1f}" text-anchor="end" fill="{MUTED}" font-size="11" {FONT}>{round(peak * k / 4)}</text>'
        for k in range(5)
    )
    labels = "".join(
        f'<text x="{x:.1f}" y="{top + ph + 22}" text-anchor="{"end" if i == len(recent) - 1 else "start" if i == 0 else "middle"}" fill="{MUTED}" font-size="11" {FONT}>{d.strftime("%d %b")}</text>'
        for i, ((x, _), (d, _)) in enumerate(zip(pts, recent)) if i % 5 == 0 or i == len(recent) - 1
    )
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#FFFFFF"/>' for x, y in pts)
    total = sum(c for _, c in recent)
    body = (
        f'<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient></defs>'
        f'<text x="{left}" y="36" fill="{RED}" font-size="22" {TITLE_FONT}>LAST 31 DAYS</text>'
        f'<text x="{w - right}" y="36" text-anchor="end" fill="{TEXT}" font-size="14" {FONT}>{total} contributions</text>'
        f"{grid}<polygon points=\"{area}\" fill=\"url(#a)\"/>"
        f'<polyline points="{line}" fill="none" stroke="{RED}" stroke-width="2.5" stroke-linejoin="round"/>{dots}{labels}'
    )
    return card(w, h, body)


def streak_card(total, days):
    current, longest = streaks(days)
    stats = [(f"{total:,}", "CONTRIBUTIONS", "in the last year"), (str(current), "CURRENT STREAK", "days in a row"), (str(longest), "LONGEST STREAK", "days in a row")]
    w, h = 495, 195
    col = w / 3
    body = "".join(
        f'<text x="{col * i + col / 2:.1f}" y="88" text-anchor="middle" fill="{"#FFFFFF" if i != 1 else RED}" font-size="{40 if i == 1 else 32}" {TITLE_FONT}>{v}</text>'
        f'<text x="{col * i + col / 2:.1f}" y="122" text-anchor="middle" fill="{RED if i != 1 else TEXT}" font-size="13" font-weight="700" letter-spacing="1.5" {FONT}>{label}</text>'
        f'<text x="{col * i + col / 2:.1f}" y="144" text-anchor="middle" fill="{MUTED}" font-size="11" {FONT}>{sub}</text>'
        for i, (v, label, sub) in enumerate(stats)
    )
    dividers = "".join(f'<line x1="{col * i:.1f}" x2="{col * i:.1f}" y1="40" y2="155" stroke="#2A2A2A"/>' for i in (1, 2))
    return card(w, h, dividers + body)


def describe(e, pushes=1):
    repo = e["repo"]["name"]
    link = f"[{repo.split('/')[-1] if repo.startswith(USER + '/') else repo}](https://github.com/{repo})"
    p, kind = e.get("payload", {}), e["type"]
    if kind == "PushEvent":
        branch = p.get("ref", "").replace("refs/heads/", "")
        times = f"{pushes} times" if pushes > 1 else "code"
        return f"⚡ Pushed {times} to {link}" + (f" `{branch}`" if branch and branch not in ("main", "master") else "")
    if kind == "CreateEvent":
        if p.get("ref_type") == "repository":
            return f"🆕 Created repository {link}"
        return f"🌿 Created {p.get('ref_type')} `{p.get('ref')}` in {link}"
    if kind == "PullRequestEvent":
        pr = p.get("pull_request", {})
        action = "Merged" if p.get("action") == "closed" and pr.get("merged") else p.get("action", "").capitalize()
        return f"🔀 {action} PR [#{pr.get('number')}]({pr.get('html_url')}) in {link}"
    if kind == "IssuesEvent":
        return f"🐞 {p.get('action', '').capitalize()} issue [#{p['issue']['number']}]({p['issue']['html_url']}) in {link}"
    if kind == "IssueCommentEvent":
        return f"💬 Commented on [#{p['issue']['number']}]({p['issue']['html_url']}) in {link}"
    if kind == "ReleaseEvent":
        return f"🚀 Released `{p['release']['tag_name']}` in {link}"
    if kind == "WatchEvent":
        return f"⭐ Starred {link}"
    if kind == "ForkEvent":
        return f"🍴 Forked {link}"
    if kind == "PublicEvent":
        return f"📢 Made {link} public"
    return None


def activity_lines(limit=6):
    path = ROOT / "events.json"
    if not path.exists():
        return []
    events = sorted(json.loads(path.read_text()), key=lambda e: e["created_at"], reverse=True)
    groups = []
    for e in events:
        if e["repo"]["name"] == f"{USER}/{USER}":
            continue
        day = e["created_at"][:10]
        prev = groups[-1] if groups else None
        if prev and e["type"] == "PushEvent" and prev[0]["type"] == "PushEvent" and prev[0]["repo"]["name"] == e["repo"]["name"] and prev[1] == day:
            prev[2] += 1
            continue
        groups.append([e, day, 1])
    lines = []
    for e, day, n in groups:
        text = describe(e, n)
        if text:
            lines.append(f"{len(lines) + 1}. {text} <sub>· {date.fromisoformat(day).strftime('%d %b')}</sub>")
        if len(lines) == limit:
            break
    return lines


def update_readme(lines):
    readme = ROOT / "README.md"
    body = "\n".join(lines) if lines else "_Quiet night. Nothing public in the last few days._"
    text = re.sub(
        r"<!--START_SECTION:activity-->.*?<!--END_SECTION:activity-->",
        f"<!--START_SECTION:activity-->\n{body}\n<!--END_SECTION:activity-->",
        readme.read_text(),
        flags=re.S,
    )
    readme.write_text(text)


if __name__ == "__main__":
    total, days = load_days()
    cards = ROOT / "assets/cards"
    cards.mkdir(parents=True, exist_ok=True)
    (cards / "activity-graph.svg").write_text(activity_graph(days))
    (cards / "streak.svg").write_text(streak_card(total, days))
    update_readme(activity_lines())
