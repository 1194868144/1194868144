#!/usr/bin/env python3
"""Render real, self-contained GitHub contribution & activity-pulse glass art.

Usage: python3 scripts/render_contributions.py --username 1194868144 --output-dir assets
The public GitHub calendar is the only data source; no token, dependencies or fonts required.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

PALETTE = ("#13233A", "#164E63", "#0891B2", "#22D3EE", "#FCD34D")
USERNAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?\Z")
SANS = 'ui-sans-serif,system-ui,-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif'
MONO = 'ui-monospace,SFMono-Regular,Consolas,monospace'


@dataclass(frozen=True)
class Day:
    day: date
    level: int
    count: int


@dataclass(frozen=True)
class Calendar:
    username: str
    source: str
    days: tuple[Day, ...]
    official_total: int


class CalendarParser(HTMLParser):
    """Join real date/level grid cells to their accessible exact-count tooltips."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cells: dict[str, tuple[str, str]] = {}
        self.tooltips: dict[str, str] = {}
        self.tip_id: str | None = None
        self.tip_text: list[str] = []
        self.in_heading = False
        self.heading: list[str] = []
        self.declared_range: tuple[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if attr.get("data-from") and attr.get("data-to"):
            span = (str(attr["data-from"])[:10], str(attr["data-to"])[:10])
            if self.declared_range is not None and self.declared_range != span:
                raise ValueError("GitHub returned conflicting contribution date ranges")
            self.declared_range = span
        if tag in {"td", "rect"} and attr.get("data-date"):
            key = attr.get("id")
            if not key or key in self.cells or attr.get("data-level") is None:
                raise ValueError("GitHub returned an ambiguous contribution cell")
            self.cells[key] = (str(attr["data-date"]), str(attr.get("data-level")))
        if tag == "tool-tip":
            self.tip_id = attr.get("for")
            self.tip_text = []
        if tag == "h2" and attr.get("id") == "js-contribution-activity-description":
            self.in_heading = True

    def handle_data(self, text: str) -> None:
        if self.tip_id is not None:
            self.tip_text.append(text)
        if self.in_heading:
            self.heading.append(text)

    def handle_endtag(self, tag: str) -> None:
        if tag == "tool-tip":
            if self.tip_id:
                self.tooltips[self.tip_id] = " ".join("".join(self.tip_text).split())
            self.tip_id = None
        if tag == "h2":
            self.in_heading = False


def parse_calendar(html: str, username: str, source: str) -> Calendar:
    parser = CalendarParser()
    parser.feed(html)
    heading = " ".join("".join(parser.heading).split())
    total_match = re.search(r"\b([\d,]+) contributions?\b", heading)
    if not total_match:
        raise ValueError("GitHub contribution total is missing; refusing to invent one")
    days: list[Day] = []
    for cell_id, (day_text, level_text) in parser.cells.items():
        tooltip = parser.tooltips.get(cell_id, "")
        match = re.fullmatch(r"([\d,]+) contributions? on .+\.", tooltip)
        if tooltip.startswith("No contributions on ") and tooltip.endswith("."):
            count = 0
        elif match:
            count = int(match.group(1).replace(",", ""))
        else:
            raise ValueError(f"No unambiguous exact contribution count for {day_text}")
        level = int(level_text)
        if not 0 <= level <= 4 or count < 0 or (count == 0) != (level == 0):
            raise ValueError(f"Inconsistent GitHub contribution level/count for {day_text}")
        days.append(Day(date.fromisoformat(day_text), level, count))
    days.sort(key=lambda item: item.day)
    if not 350 <= len(days) <= 380 or len({item.day for item in days}) != len(days):
        raise ValueError("Expected one complete recent-year calendar with unique dates")
    for previous, current in zip(days, days[1:]):
        if current.day - previous.day != timedelta(days=1):
            raise ValueError("The contribution calendar has missing dates")
    if parser.declared_range != (days[0].day.isoformat(), days[-1].day.isoformat()):
        raise ValueError("Contribution cells do not cover GitHub's declared date range")
    total = int(total_match.group(1).replace(",", ""))
    if sum(item.count for item in days) != total:
        raise ValueError("Daily counts do not match GitHub's published total")
    return Calendar(username, source, tuple(days), total)


def fetch_calendar(username: str) -> Calendar:
    source = f"https://github.com/users/{username}/contributions"
    request = Request(source, headers={
        "User-Agent": "GitHub-Profile-Contribution-Art/2.0",
        "Accept": "text/html",
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "no-cache",
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=40) as response:
                if response.status != 200:
                    raise ValueError("GitHub did not return a complete public calendar")
                html = response.read().decode("utf-8")
            return parse_calendar(html, username, source)
        except (URLError, TimeoutError) as error:
            if attempt == 2:
                raise RuntimeError("Could not fetch GitHub's public calendar; existing art was left intact") from error
            time.sleep(attempt + 1)
    raise AssertionError("Unreachable fetch state")


def text(x: float, y: float, value: str, size: int, fill: str = "#F1F6FC", extra: str = "") -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" {extra}>{escape(value)}</text>'


def glass_defs(uid: str) -> str:
    return (
        "<defs>"
        f'<linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#050B16"/><stop offset="55%" stop-color="#0B172B"/><stop offset="100%" stop-color="#0D1E38"/>'
        "</linearGradient>"
        f'<radialGradient id="{uid}-o1" cx="0.16" cy="0.2" r="0.5"><stop stop-color="#38BDF8" stop-opacity="0.28"/><stop offset="1" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="{uid}-o2" cx="0.86" cy="0.78" r="0.5"><stop stop-color="#A78BFA" stop-opacity="0.24"/><stop offset="1" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="{uid}-gl" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#FFFFFF" stop-opacity="0.14"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0.03"/></linearGradient>'
        f'<linearGradient id="{uid}-st" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#E0F2FE" stop-opacity="0.5"/><stop offset="1" stop-color="#C4B5FD" stop-opacity="0.38"/></linearGradient>'
        "</defs>"
    )


def month_labels(days: tuple[Day, ...], origin: date, left: int, top: int, step: int, mobile: bool) -> list[str]:
    candidates = {0: days[0].day}
    for item in days:
        if item.day.day == 1:
            candidates[(item.day - origin).days // 7] = item.day
    positions: list[tuple[int, date]] = []
    for week, value in sorted(candidates.items()):
        if positions and week - positions[-1][0] < (2 if mobile else 3):
            if len(positions) == 1:
                positions[-1] = (week, value)
            continue
        positions.append((week, value))
    return [text(left + week * step, top - 15, value.strftime("%b"), 20 if mobile else 13, "#B7CBE0", 'class="mono"') for week, value in positions]


def render_calendar(calendar: Calendar, mobile: bool, animated: bool) -> str:
    first, last = calendar.days[0].day, calendar.days[-1].day
    if mobile:
        last_sunday = last - timedelta(days=(last.weekday() + 1) % 7)
        minimum = last_sunday - timedelta(weeks=16)
        days = tuple(item for item in calendar.days if item.day >= minimum)
        width, height, left, top, step, cell = 720, 650, 85, 242, 34, 25
    else:
        days = calendar.days
        width, height, left, top, step, cell = 1280, 424, 80, 174, 21, 15
    origin = days[0].day - timedelta(days=(days[0].day.weekday() + 1) % 7)
    weeks = (days[-1].day - origin).days // 7 + 1
    shown_total = sum(item.count for item in days)
    active = sum(item.count > 0 for item in days)
    span = f"{days[0].day.isoformat()} — {days[-1].day.isoformat()}"
    title = f"{calendar.username} 的真实 GitHub 贡献日历：{span}，{shown_total} 次贡献，{active} 个活跃日。"
    detail = f"数据来源：{calendar.source}。玻璃面板保留真实贡献强度，发光粒子沿活跃日轨迹移动。"
    metadata = {
        "source": calendar.source, "username": calendar.username,
        "source_start": first.isoformat(), "source_end": last.isoformat(),
        "source_total": calendar.official_total, "shown_start": days[0].day.isoformat(),
        "shown_end": days[-1].day.isoformat(), "shown_total": shown_total,
        "shown_days": len(days), "active_days": active,
    }
    uid = f"cg{'m' if mobile else 'd'}{'a' if animated else 's'}"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>', f'<desc id="desc">{escape(detail)}</desc>',
        f'<metadata>{escape(json.dumps(metadata, ensure_ascii=False, sort_keys=True))}</metadata>',
        glass_defs(uid),
        f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}.motion{{pointer-events:none}}@media(prefers-reduced-motion:reduce){{.motion{{display:none}}}}</style>',
        f'<rect width="{width}" height="{height}" rx="26" fill="url(#{uid}-bg)"/>',
        f'<rect width="{width}" height="{height}" rx="26" fill="url(#{uid}-o1)"/>',
        f'<rect width="{width}" height="{height}" rx="26" fill="url(#{uid}-o2)"/>',
        f'<rect x="14" y="14" width="{width-28}" height="{height-28}" rx="20" fill="url(#{uid}-gl)" stroke="url(#{uid}-st)" stroke-width="1.2"/>',
        '<path d="M36 134H1244" stroke="#FFFFFF" stroke-opacity="0.14"/>' if not mobile else '<path d="M36 189H684" stroke="#FFFFFF" stroke-opacity="0.14"/>',
        text(44, 46, "ACTIVITY / CONTRIBUTIONS", 18 if mobile else 12, "#67E8F9", 'class="mono" letter-spacing="2"'),
        text(44, 90, "真实贡献轨迹", 32, "#F1F6FC", 'font-weight="700"'),
        text(44, 124 if mobile else 119, span, 22 if mobile else 15, "#B7CBE0", 'class="mono"'),
    ]
    if mobile:
        parts.append(text(44, 166, f"近 {weeks} 周 · {shown_total} 次贡献 · {active} 个活跃日", 25, "#FCD34D"))
    else:
        parts.extend([
            text(1234, 70, str(shown_total), 42, "#FCD34D", 'class="mono" text-anchor="end" font-weight="700"'),
            text(1234, 98, f"CONTRIBUTIONS / {active} ACTIVE DAYS", 12, "#B7CBE0", 'class="mono" text-anchor="end"'),
        ])
    parts.extend(month_labels(days, origin, left, top, step, mobile))
    for row, label in ((1, "M"), (3, "W"), (5, "F")):
        parts.append(text(left - 30, top + row * step + cell - 3, label, 18 if mobile else 11, "#B7CBE0", 'class="mono"'))
    points: list[tuple[float, float]] = []
    parts.append('<g id="contribution-grid">')
    for item in days:
        column = (item.day - origin).days // 7
        row = (item.day.weekday() + 1) % 7
        x, y = left + column * step, top + row * step
        tooltip = f"{item.day.isoformat()}: {item.count} contribution{'s' if item.count != 1 else ''}; intensity {item.level}/4"
        parts.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="{4 if mobile else 3}" '
            f'fill="{PALETTE[item.level]}" stroke="#67E8F9" stroke-opacity=".22" '
            f'data-date="{item.day.isoformat()}" data-count="{item.count}" data-level="{item.level}"><title>{escape(tooltip)}</title></rect>'
        )
        if item.count:
            points.append((x + cell / 2, y + cell / 2))
    parts.append('</g>')
    if animated and len(points) >= 2:
        route = "M" + " L".join(f"{x:g},{y:g}" for x, y in points)
        parts.append('<g class="motion" aria-hidden="true">')
        for index, radius in reversed(list(enumerate((6.0, 4.8, 3.8, 2.9, 2.1)))):
            opacity = 1 - index * 0.16
            fill = "#FCD34D" if index < 3 else "#67E8F9"
            parts.append(
                f'<circle r="{radius:g}" fill="{fill}" opacity="{opacity:g}" stroke="#050B16" stroke-width="1">'
                f'<animateMotion path="{route}" dur="22s" begin="{-index*0.15:g}s" repeatCount="indefinite" '
                'keyPoints="0;1;0" keyTimes="0;.5;1" calcMode="linear"/></circle>'
            )
        parts.append('</g>')
    legend_y = 516 if mobile else 350
    legend_font, legend_offset = (20, 16) if mobile else (11, 11)
    parts.append(text(44, legend_y + legend_offset, "LESS", legend_font, "#B7CBE0", 'class="mono"'))
    legend_left, legend_step, legend_size = (112, 28, 20) if mobile else (92, 22, 15)
    for index, color in enumerate(PALETTE):
        parts.append(f'<rect x="{legend_left+index*legend_step}" y="{legend_y}" width="{legend_size}" height="{legend_size}" rx="3" fill="{color}"/>')
    parts.append(text(263 if mobile else 208, legend_y + legend_offset, "MORE", legend_font, "#B7CBE0", 'class="mono"'))
    if mobile:
        parts.append(text(44, 581, "粒子沿真实活跃日轨迹流动，格子保留真实强度。", 21, "#F1F6FC"))
        parts.append(text(44, 618, "SOURCE / GITHUB CALENDAR", 18, "#67E8F9", 'class="mono"'))
    else:
        parts.append(text(1234, legend_y + 12, "发光粒子沿真实活跃日轨迹流动，格子强度始终保留。", 14, "#B7CBE0", 'text-anchor="end"'))
        parts.append(text(44, 396, f"@{calendar.username} / PUBLIC CONTRIBUTIONS", 12, "#B7CBE0", 'class="mono" letter-spacing="1"'))
        parts.append(text(1234, 396, "SOURCE / GITHUB CALENDAR", 12, "#67E8F9", 'class="mono" text-anchor="end"'))
    parts.append('</svg>')
    svg = "\n".join(parts) + "\n"
    verify_calendar_svg(svg, days, animated and len(points) >= 2)
    return svg


def compute_activity_metrics(calendar: Calendar) -> dict:
    days = calendar.days
    longest = 0
    running = 0
    for item in days:
        if item.count > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    # Current streak: allow today to have 0 commits if yesterday had > 0
    current = 0
    for idx in range(len(days) - 1, -1, -1):
        if days[idx].count > 0:
            current += 1
        elif idx == len(days) - 1:
            continue
        else:
            break

    recent_30 = sum(d.count for d in days[-30:])
    peak_day = max(days, key=lambda d: (d.count, d.day))

    # Weekly buckets for the last 16 weeks (Sunday-aligned)
    last = days[-1].day
    last_sunday = last - timedelta(days=(last.weekday() + 1) % 7)
    start_sunday = last_sunday - timedelta(weeks=15)
    weekly: list[tuple[str, int]] = []
    for w in range(16):
        ws = start_sunday + timedelta(weeks=w)
        we = ws + timedelta(days=6)
        total_w = sum(d.count for d in days if ws <= d.day <= we)
        weekly.append((ws.strftime("%m/%d"), total_w))

    return {
        "total": calendar.official_total,
        "active_days": sum(1 for d in days if d.count > 0),
        "current_streak": current,
        "longest_streak": longest,
        "recent_30": recent_30,
        "peak_count": peak_day.count,
        "peak_date": peak_day.day.isoformat(),
        "weekly": weekly,
    }


def render_activity_pulse(calendar: Calendar, mobile: bool, animated: bool) -> str:
    m = compute_activity_metrics(calendar)
    w, h = (720, 560) if mobile else (1280, 292)
    uid = f"ap{'m' if mobile else 'd'}{'a' if animated else 's'}"
    title = f"{calendar.username} 的 GitHub 真实活跃度概览"
    desc = f"近一年 {m['total']} 次贡献，最长连击 {m['longest_streak']} 天，近 30 天 {m['recent_30']} 次。"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(desc)}</desc>',
        glass_defs(uid),
        f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}</style>',
        f'<rect width="{w}" height="{h}" rx="24" fill="url(#{uid}-bg)"/>',
        f'<rect width="{w}" height="{h}" rx="24" fill="url(#{uid}-o1)"/>',
        f'<rect width="{w}" height="{h}" rx="24" fill="url(#{uid}-o2)"/>',
        f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="18" fill="url(#{uid}-gl)" stroke="url(#{uid}-st)" stroke-width="1.2"/>',
        text(38, 46, "ACTIVITY PULSE / REAL-TIME METRICS", 16 if mobile else 12, "#67E8F9", 'class="mono" letter-spacing="1.8"'),
        text(38, 82, "我的活跃度仪表盘", 28 if mobile else 26, "#F1F6FC", 'font-weight="700"'),
    ]

    cards = [
        ("年度贡献", f"{m['total']}", f"{m['active_days']} 个活跃日", "#FCD34D"),
        ("当前 / 最长连击", f"{m['current_streak']} / {m['longest_streak']}d", "连续贡献天数", "#67E8F9"),
        ("近 30 天", f"{m['recent_30']}", f"单日峰值 {m['peak_count']} 次", "#C4B5FD"),
    ]

    if mobile:
        for i, (label, val, sub, col) in enumerate(cards):
            cx = 34 + i * 220
            parts.extend([
                f'<rect x="{cx}" y="106" width="206" height="126" rx="14" fill="#FFFFFF" fill-opacity="0.06" stroke="{col}" stroke-opacity="0.38"/>',
                text(cx + 16, 134, label, 16, "#B7CBE0"),
                text(cx + 16, 178, val, 30, col, 'class="mono" font-weight="700"'),
                text(cx + 16, 212, sub, 15, "#B7CBE0"),
            ])
        chart_x, chart_y, chart_w, chart_h = 38, 286, 644, 196
    else:
        for i, (label, val, sub, col) in enumerate(cards):
            cx = 38 + i * 204
            parts.extend([
                f'<rect x="{cx}" y="108" width="190" height="148" rx="14" fill="#FFFFFF" fill-opacity="0.06" stroke="{col}" stroke-opacity="0.38"/>',
                text(cx + 18, 138, label, 14, "#B7CBE0"),
                text(cx + 18, 190, val, 34, col, 'class="mono" font-weight="700"'),
                text(cx + 18, 232, sub, 13, "#B7CBE0"),
            ])
        chart_x, chart_y, chart_w, chart_h = 668, 56, 572, 198

    parts.extend([
        f'<rect x="{chart_x}" y="{chart_y}" width="{chart_w}" height="{chart_h}" rx="14" fill="#FFFFFF" fill-opacity="0.04" stroke="#FFFFFF" stroke-opacity="0.14"/>',
        text(chart_x + 18, chart_y + 28, "近 16 周活跃度脉冲（WEEKLY COMMIT PULSE）", 15 if mobile else 13, "#B7CBE0", 'class="mono"'),
    ])

    weekly = m["weekly"]
    max_w = max((val for _, val in weekly), default=1) or 1
    bar_area_x = chart_x + 22
    bar_area_w = chart_w - 44
    bar_step = bar_area_w / len(weekly)
    bar_w = bar_step * 0.56
    base_y = chart_y + chart_h - 30
    max_bar_h = chart_h - 76

    for idx, (wk_label, val) in enumerate(weekly):
        bh = max(4.0, (val / max_w) * max_bar_h) if val > 0 else 4.0
        bx = bar_area_x + idx * bar_step + (bar_step - bar_w) / 2
        by = base_y - bh
        col = "#FCD34D" if val == max_w and val > 0 else ("#22D3EE" if val > 0 else "#1E3A5F")
        if animated and val > 0:
            parts.append(
                f'<rect x="{bx:.1f}" y="{base_y:.1f}" width="{bar_w:.1f}" height="0" rx="4" fill="{col}" fill-opacity="0.86">'
                f'<animate attributeName="y" from="{base_y:.1f}" to="{by:.1f}" dur="0.7s" begin="{idx*0.03:.2f}s" fill="freeze"/>'
                f'<animate attributeName="height" from="0" to="{bh:.1f}" dur="0.7s" begin="{idx*0.03:.2f}s" fill="freeze"/>'
                f'<title>{wk_label}: {val} contributions</title></rect>'
            )
        else:
            parts.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{col}" fill-opacity="0.86">'
                f'<title>{wk_label}: {val} contributions</title></rect>'
            )
        if idx % 3 == 0 or idx == len(weekly) - 1:
            parts.append(text(bx + bar_w / 2, base_y + 18, wk_label, 12 if mobile else 10, "#B7CBE0", 'class="mono" text-anchor="middle"'))

    parts.append("</svg>")
    svg = "\n".join(parts) + "\n"
    ET.fromstring(svg)
    return svg


def verify_calendar_svg(svg: str, expected_days: tuple[Day, ...], has_motion: bool) -> None:
    root = ET.fromstring(svg)
    namespace = {"s": "http://www.w3.org/2000/svg"}
    cells = root.findall('.//s:g[@id="contribution-grid"]/s:rect', namespace)
    actual = [(cell.attrib["data-date"], int(cell.attrib["data-count"]), int(cell.attrib["data-level"])) for cell in cells]
    expected = [(item.day.isoformat(), item.count, item.level) for item in expected_days]
    if actual != expected:
        raise ValueError("Rendered contribution cells do not match real data")
    if bool(root.findall('.//s:animateMotion', namespace)) != has_motion:
        raise ValueError("Animation presence differs from requested output")
    for element in root.iter():
        name = element.tag.rsplit('}', 1)[-1]
        if name in {"script", "foreignObject", "image", "use"}:
            raise ValueError("Unexpected active or external SVG content")
        if any(key.rsplit('}', 1)[-1] == "href" for key in element.attrib):
            raise ValueError("External links are not permitted in contribution artwork")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", required=True, help="GitHub account whose public data should be drawn")
    parser.add_argument("--output-dir", type=Path, default=Path("assets"))
    parser.add_argument("--snapshot", type=Path, help="Optional local JSON evidence of the fetched public source")
    args = parser.parse_args()
    if not USERNAME.fullmatch(args.username) or "--" in args.username:
        parser.error("Invalid GitHub username")
    calendar = fetch_calendar(args.username)
    outputs = {}
    for mobile in (False, True):
        for animated in (True, False):
            cal_name = "contributions" + ("-mobile" if mobile else "") + ("" if animated else "-static") + ".svg"
            pulse_name = "activity-pulse" + ("-mobile" if mobile else "") + ("" if animated else "-static") + ".svg"
            outputs[cal_name] = render_calendar(calendar, mobile, animated)
            outputs[pulse_name] = render_activity_pulse(calendar, mobile, animated)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        destination = args.output_dir / name
        temporary = destination.with_suffix(".svg.tmp")
        temporary.write_text(content, encoding="utf-8", newline="\n")
        temporary.replace(destination)
    summary = {
        "username": calendar.username, "source": calendar.source,
        "start": calendar.days[0].day.isoformat(), "end": calendar.days[-1].day.isoformat(),
        "total": calendar.official_total, "days": len(calendar.days),
        "active_days": sum(item.count > 0 for item in calendar.days),
        "files": sorted(outputs),
    }
    if args.snapshot:
        snapshot = dict(summary, daily=[{"date": item.day.isoformat(), "count": item.count, "level": item.level} for item in calendar.days])
        args.snapshot.parent.mkdir(parents=True, exist_ok=True)
        args.snapshot.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as error:
        print(f"Contribution artwork was not updated: {error}", file=sys.stderr)
        raise SystemExit(1)
