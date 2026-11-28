import html
import json
import os
import sys
import urllib.request

USERNAME = os.environ.get("ANIMEON_USER", "nikitchxd")
OUT_PATH = os.environ.get("ANIMEON_OUT", "assets/animeon.svg")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; github-profile-card/1.0)"}


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def shorten(text, max_len):
    text = (text or "").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def render_svg(profile, watchlist, history):
    stats = profile.get("stats") or {}
    is_online = bool(profile.get("is_online"))
    hours = float(stats.get("watched_hours") or 0.0)

    entries = watchlist.get("entries") or []
    watching = [e for e in entries if e.get("status") == "watching"]
    completed_count = sum(1 for e in entries if e.get("status") == "completed")
    planned_count = sum(1 for e in entries if e.get("status") == "planned")
    if completed_count == 0:
        completed_count = int(stats.get("anime_completed") or 0)

    watching.sort(key=lambda e: e.get("updated_at") or "", reverse=True)
    watching_top = watching[:3]

    events = history.get("events") or []
    last_event = events[0] if events else None

    status_dot = "#8ba3bf" if is_online else "#484f58"
    status_text = "online" if is_online else "offline"

    row_y = 66
    rows_svg = []
    if watching_top:
        for item in watching_top:
            title = html.escape(shorten(item.get("anime_title"), 38))
            ep_cur = int(item.get("user_episodes") or item.get("episode_num") or 0)
            ep_tot = int(item.get("episodes_total") or item.get("episodes_aired") or 0)
            score = int(item.get("user_score") or 0)
            ep_label = f"{ep_cur}/{ep_tot}" if ep_tot > 0 else f"ep {ep_cur}"
            if score > 0:
                meta = f"{ep_label}  ·  ★ {score}"
            else:
                meta = ep_label
            pct = 0.0
            if ep_tot > 0 and ep_cur > 0:
                pct = min(1.0, ep_cur / float(ep_tot))
            bar_w = int(round(445 * pct))

            rows_svg.append(
                f'<g transform="translate(24, {row_y})">'
                f'<rect width="447" height="34" rx="6" fill="#161b22" stroke="#21262d" stroke-width="1"/>'
                f'<text x="12" y="21" fill="#c9d1d9" font-size="12" font-family="Segoe UI, Ubuntu, Sans-Serif">{title}</text>'
                f'<text x="435" y="21" text-anchor="end" fill="#8ba3bf" font-size="11" font-family="Consolas, monospace">{html.escape(meta)}</text>'
                f'<rect x="1" y="32" width="445" height="2" rx="1" fill="#21262d"/>'
                + (f'<rect x="1" y="32" width="{bar_w}" height="2" rx="1" fill="#6e85a3"/>' if bar_w > 0 else "")
                + "</g>"
            )
            row_y += 42
    else:
        rows_svg.append(
            f'<g transform="translate(24, {row_y})">'
            '<rect width="447" height="34" rx="6" fill="#161b22" stroke="#21262d" stroke-width="1"/>'
            '<text x="223" y="21" text-anchor="middle" fill="#8b949e" font-size="12" font-family="Segoe UI, Ubuntu, Sans-Serif">no active titles right now</text>'
            "</g>"
        )
        row_y += 42

    last_line = "no recent watch history"
    if last_event:
        lt = shorten(last_event.get("anime_title"), 34)
        lep = int(last_event.get("episode_num") or 0)
        last_line = f"last watched: {lt} · ep {lep}"

    total_h = row_y + 38
    summary = f"watching {len(watching)}  ·  completed {completed_count}  ·  planned {planned_count}  ·  {hours:.1f}h"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="495" height="{total_h}" viewBox="0 0 495 {total_h}" fill="none">
  <rect width="495" height="{total_h}" rx="8" fill="#0d1117"/>
  <text x="24" y="30" fill="#8ba3bf" font-size="15" font-weight="600" font-family="Segoe UI, Ubuntu, Sans-Serif">AnimeOn · {html.escape(USERNAME)}</text>
  <circle cx="431" cy="25" r="4" fill="{status_dot}"/>
  <text x="441" y="29" fill="#8b949e" font-size="11" font-family="Consolas, monospace">{status_text}</text>
  <text x="24" y="50" fill="#8b949e" font-size="11.5" font-family="Consolas, monospace">{html.escape(summary)}</text>
  {"".join(rows_svg)}
  <text x="24" y="{row_y + 18}" fill="#6e7681" font-size="11" font-family="Segoe UI, Ubuntu, Sans-Serif">{html.escape(last_line)}</text>
</svg>
'''


def main():
    base = f"https://animeon.cc/api/users/{USERNAME}"
    profile = fetch_json(base)
    watchlist = fetch_json(base + "/watchlist")
    history = fetch_json(base + "/history")
    svg = render_svg(profile, watchlist, history)
    os.makedirs(os.path.dirname(OUT_PATH) or ".", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    sys.exit(main() or 0)