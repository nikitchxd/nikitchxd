import html
import json
import os
import sys
import textwrap
import urllib.request

USERNAME = os.environ.get("ANIMEON_USER", "nikitchxd")
OUT_PATH = os.environ.get("ANIMEON_OUT", "assets/animeon.svg")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; github-profile-card/1.0)"}
CARD_W = 540


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def wrap_lines(text, width=44):
    text = " ".join((text or "").split())
    if not text:
        return [""]
    return textwrap.wrap(text, width=width, break_long_words=True, break_on_hyphens=False) or [text]


def is_fully_watched(entry):
    if entry.get("status") != "completed":
        return False
    tot = int(entry.get("episodes_total") or 0)
    if tot <= 0:
        return False
    usr = int(entry.get("user_episodes") or 0)
    watched_list = entry.get("watched_episodes") or entry.get("user_watched_episodes") or []
    return usr >= tot or len(watched_list) >= tot


def render_svg(profile, watchlist, history):
    stats = profile.get("stats") or {}
    is_online = bool(profile.get("is_online"))
    now_watching = profile.get("currently_watching")
    hours = float(stats.get("watched_hours") or 0.0)

    entries = watchlist.get("entries") or []
    watching_count = sum(1 for e in entries if e.get("status") == "watching")
    completed_count = sum(1 for e in entries if e.get("status") == "completed")
    planned_count = sum(1 for e in entries if e.get("status") == "planned")
    if completed_count == 0:
        completed_count = int(stats.get("anime_completed") or 0)

    fully_completed = [e for e in entries if is_fully_watched(e)]
    fully_completed.sort(key=lambda e: e.get("updated_at") or "", reverse=True)
    recent_three = fully_completed[:3]

    events = history.get("events") or []
    last_event = events[0] if events else None

    # Online/Offline badge
    if is_online:
        on_bg, on_stroke, on_dot, on_fg, on_label = "#162436", "#3d5a7a", "#8ba3bf", "#c9d1d9", "ОНЛАЙН"
    else:
        on_bg, on_stroke, on_dot, on_fg, on_label = "#161b22", "#262c36", "#586069", "#8b949e", "ОФФЛАЙН"

    # Now-watching pill + box
    parts = []
    y = 76

    if isinstance(now_watching, dict) and now_watching.get("anime_title"):
        live_bg, live_stroke, live_dot, live_fg = "#162436", "#3d5a7a", "#8ba3bf", "#8ba3bf"
        live_pill = "СМОТРИТ СЕЙЧАС"
        nw_lines = wrap_lines(now_watching.get("anime_title"), width=46)
        ep_val = now_watching.get("episode") or now_watching.get("episode_num")
        ep_str = f"Серия {ep_val}" if ep_val not in (None, "", 0) else "В эфире"
        box_h = 36 + len(nw_lines) * 17
        parts.append(
            f'<g transform="translate(22, {y})">'
            f'<rect width="{CARD_W - 44}" height="{box_h}" rx="8" fill="#131922" stroke="#2d4158" stroke-width="1"/>'
            f'<rect x="12" y="10" width="128" height="20" rx="10" fill="{live_bg}" stroke="{live_stroke}" stroke-width="1"/>'
            f'<circle cx="24" cy="20" r="3.5" fill="{live_dot}"/>'
            f'<text x="33" y="24" fill="{live_fg}" font-size="10" font-weight="700" letter-spacing="0.6" font-family="Segoe UI, Ubuntu, Sans-Serif">{live_pill}</text>'
            f'<rect x="{CARD_W - 44 - 88}" y="10" width="76" height="20" rx="10" fill="#1b232e" stroke="#30363d" stroke-width="1"/>'
            f'<text x="{CARD_W - 44 - 50}" y="24" text-anchor="middle" fill="#c9d1d9" font-size="10.5" font-weight="600" font-family="Consolas, monospace">{html.escape(ep_str)}</text>'
        )
        ty = 48
        for line in nw_lines:
            parts.append(f'<text x="14" y="{ty}" fill="#e6edf3" font-size="13" font-weight="600" font-family="Segoe UI, Ubuntu, Sans-Serif">{html.escape(line)}</text>')
            ty += 17
        parts.append("</g>")
        y += box_h + 16
    else:
        live_bg, live_stroke, live_dot, live_fg = "#161b22", "#262c36", "#484f58", "#8b949e"
        live_pill = "СЕЙЧАС НЕ СМОТРИТ"
        if last_event and last_event.get("anime_title"):
            sub_lines = wrap_lines(last_event.get("anime_title"), width=46)
            lep = int(last_event.get("episode_num") or 0)
            ep_str = f"Серия {lep}" if lep > 0 else "история"
            box_h = 36 + len(sub_lines) * 17
            parts.append(
                f'<g transform="translate(22, {y})">'
                f'<rect width="{CARD_W - 44}" height="{box_h}" rx="8" fill="#11161d" stroke="#21262d" stroke-width="1"/>'
                f'<rect x="12" y="10" width="144" height="20" rx="10" fill="{live_bg}" stroke="{live_stroke}" stroke-width="1"/>'
                f'<circle cx="24" cy="20" r="3.5" fill="{live_dot}"/>'
                f'<text x="33" y="24" fill="{live_fg}" font-size="10" font-weight="600" letter-spacing="0.4" font-family="Segoe UI, Ubuntu, Sans-Serif">{live_pill}</text>'
                f'<rect x="{CARD_W - 44 - 92}" y="10" width="80" height="20" rx="10" fill="#161b22" stroke="#262c36" stroke-width="1"/>'
                f'<text x="{CARD_W - 44 - 52}" y="24" text-anchor="middle" fill="#8b949e" font-size="10.5" font-family="Consolas, monospace">{html.escape(ep_str)}</text>'
            )
            ty = 48
            for line in sub_lines:
                parts.append(f'<text x="14" y="{ty}" fill="#9da7b3" font-size="12.5" font-weight="500" font-family="Segoe UI, Ubuntu, Sans-Serif">{html.escape(line)}</text>')
                ty += 17
            parts.append("</g>")
            y += box_h + 16
        else:
            box_h = 44
            parts.append(
                f'<g transform="translate(22, {y})">'
                f'<rect width="{CARD_W - 44}" height="{box_h}" rx="8" fill="#11161d" stroke="#21262d" stroke-width="1"/>'
                f'<rect x="12" y="12" width="144" height="20" rx="10" fill="{live_bg}" stroke="{live_stroke}" stroke-width="1"/>'
                f'<circle cx="24" cy="22" r="3.5" fill="{live_dot}"/>'
                f'<text x="33" y="26" fill="{live_fg}" font-size="10" font-weight="600" letter-spacing="0.4" font-family="Segoe UI, Ubuntu, Sans-Serif">{live_pill}</text>'
                f'<text x="168" y="26" fill="#6e7681" font-size="11.5" font-family="Segoe UI, Ubuntu, Sans-Serif">активных просмотров пока нет</text>'
                '</g>'
            )
            y += box_h + 16

    # Section title for 3 completed 100% anime
    parts.append(
        f'<text x="24" y="{y}" fill="#8ba3bf" font-size="11" font-weight="700" letter-spacing="1.1" font-family="Segoe UI, Ubuntu, Sans-Serif">ПОСЛЕДНИЕ ПРОСМОТРЕННЫЕ · 100%</text>'
    )
    y += 12

    if recent_three:
        for item in recent_three:
            title_lines = wrap_lines(item.get("anime_title"), width=44)
            tot = int(item.get("episodes_total") or 0)
            score = int(item.get("user_score") or 0)
            meta = f"{tot}/{tot} · ★ {score}" if score > 0 else f"{tot}/{tot} · 100%"
            row_h = max(38, 18 + len(title_lines) * 16)
            parts.append(
                f'<g transform="translate(22, {y})">'
                f'<rect width="{CARD_W - 44}" height="{row_h}" rx="7" fill="#161b22" stroke="#21262d" stroke-width="1"/>'
            )
            ty = 21
            for idx, line in enumerate(title_lines):
                parts.append(f'<text x="14" y="{ty}" fill="#c9d1d9" font-size="12.5" font-weight="500" font-family="Segoe UI, Ubuntu, Sans-Serif">{html.escape(line)}</text>')
                ty += 16
            parts.append(
                f'<text x="{CARD_W - 44 - 14}" y="21" text-anchor="end" fill="#8ba3bf" font-size="11" font-family="Consolas, monospace">{html.escape(meta)}</text>'
                f'<rect x="1" y="{row_h - 3}" width="{CARD_W - 46}" height="2" rx="1" fill="#4a607a"/>'
                '</g>'
            )
            y += row_h + 8
    else:
        parts.append(
            f'<g transform="translate(22, {y})">'
            f'<rect width="{CARD_W - 44}" height="38" rx="7" fill="#161b22" stroke="#21262d" stroke-width="1"/>'
            f'<text x="{(CARD_W - 44) // 2}" y="23" text-anchor="middle" fill="#8b949e" font-size="12" font-family="Segoe UI, Ubuntu, Sans-Serif">нет тайтлов со 100% просмотром</text>'
            '</g>'
        )
        y += 46

    total_h = y + 14
    summary = f"смотрю {watching_count} · завершено {completed_count} · в планах {planned_count} · {hours:.1f} ч"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_W}" height="{total_h}" viewBox="0 0 {CARD_W} {total_h}" fill="none">
  <defs>
    <linearGradient id="accentTop" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#4a607a" stop-opacity="0"/>
      <stop offset="50%" stop-color="#8ba3bf" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="#4a607a" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="{CARD_W}" height="{total_h}" rx="10" fill="#0d1117" stroke="#21262d" stroke-width="1"/>
  <rect x="24" y="0" width="{CARD_W - 48}" height="2" rx="1" fill="url(#accentTop)"/>
  <text x="24" y="32" fill="#e6edf3" font-size="15.5" font-weight="700" font-family="Segoe UI, Ubuntu, Sans-Serif">AnimeOn <tspan fill="#6e85a3">·</tspan> <tspan fill="#8ba3bf">{html.escape(USERNAME)}</tspan></text>
  <rect x="{CARD_W - 108}" y="16" width="86" height="22" rx="11" fill="{on_bg}" stroke="{on_stroke}" stroke-width="1"/>
  <circle cx="{CARD_W - 94}" cy="27" r="3.5" fill="{on_dot}"/>
  <text x="{CARD_W - 84}" y="31" fill="{on_fg}" font-size="10.5" font-weight="700" letter-spacing="0.5" font-family="Segoe UI, Ubuntu, Sans-Serif">{on_label}</text>
  <text x="24" y="54" fill="#8b949e" font-size="11.5" font-family="Consolas, monospace">{html.escape(summary)}</text>
  {"".join(parts)}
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