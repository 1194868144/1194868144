#!/usr/bin/env python3
"""Render honest, self-contained GitHub contribution art with the Python standard library.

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


PALETTE = ("#142D45", "#285168", "#397E87", "#74B5B5", "#F0CD8D")
USERNAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?\Z")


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
            self.cells[key] = (str(attr["data-date"]), str(attr["data-level"]))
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
        "User-Agent": "GitHub-Profile-Contribution-Art/1.0",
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


def text(x: float, y: float, value: str, size: int, fill: str = "#EDF3FA", extra: str = "") -> str:
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" {extra}>{escape(value)}</text>'


def month_labels(days: tuple[Day, ...], origin: date, left: int, top: int, step: int, mobile: bool) -> list[str]:
    candidates = {0: days[0].day}
    for item in days:
        if item.day.day == 1:
            candidates[(item.day - origin).days // 7] = item.day
    positions: list[tuple[int, date]] = []
    for week, value in sorted(candidates.items()):
        if positions and week - positions[-1][0] < (2 if mobile else 3):
            # A partial starting month should not hide the next full month label.
            if len(positions) == 1:
                positions[-1] = (week, value)
            continue
        positions.append((week, value))
    return [text(left + week * step, top - 15, value.strftime("%b"), 20 if mobile else 13, "#B5C8DB", 'class="mono"') for week, value in positions]


def render(calendar: Calendar, mobile: bool, animated: bool) -> str:
    first, last = calendar.days[0].day, calendar.days[-1].day
    if mobile:
        # Seventeen full calendar columns; the last week ends at the source's real final day.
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
    detail = (
        f"数据来源：{calendar.source}。每个格子保留 GitHub 的真实贡献次数和强度等级。"
        "金色光点仅沿有真实贡献的日期移动，不改变格子，也不代表额外贡献。"
        + ("手机视图显示最近 17 周。" if mobile else "桌面视图显示 GitHub 当前最近一年日历。")
    )
    metadata = {
        "source": calendar.source, "username": calendar.username,
        "source_start": first.isoformat(), "source_end": last.isoformat(),
        "source_total": calendar.official_total, "shown_start": days[0].day.isoformat(),
        "shown_end": days[-1].day.isoformat(), "shown_total": shown_total,
        "shown_days": len(days), "active_days": active,
    }
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>', f'<desc id="desc">{escape(detail)}</desc>',
        f'<metadata>{escape(json.dumps(metadata, ensure_ascii=False, sort_keys=True))}</metadata>',
        '<defs><linearGradient id="panel" x2="1" y2="1"><stop stop-color="#0A1A2D"/><stop offset="1" stop-color="#10243A"/></linearGradient></defs>',
        '<style>text{font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}.mono{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}.motion{pointer-events:none}@media(prefers-reduced-motion:reduce){.motion{display:none}}</style>',
        f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="28" fill="url(#panel)" stroke="#29425B"/>',
        '<path d="M32 132H1248" stroke="#24415A" opacity=".5"/>' if not mobile else '<path d="M32 189H688" stroke="#24415A" opacity=".6"/>',
        text(44, 43, "ACTIVITY / CONTRIBUTIONS", 18 if mobile else 12, "#8CD8DC", 'class="mono" letter-spacing="2"'),
        text(44, 88, "真实贡献记录", 32, "#EDF3FA", 'font-weight="700"'),
        text(44, 122 if mobile else 117, span, 22 if mobile else 15, "#B5C8DB", 'class="mono"'),
    ]
    if mobile:
        parts.append(text(44, 165, f"近 {weeks} 周 · {shown_total} 次贡献 · {active} 个活跃日", 26, "#F0CD8D"))
    else:
        parts.extend([
            text(1234, 67, str(shown_total), 42, "#F0CD8D", 'class="mono" text-anchor="end" font-weight="700"'),
            text(1234, 95, f"CONTRIBUTIONS / {active} ACTIVE DAYS", 12, "#B5C8DB", 'class="mono" text-anchor="end"'),
        ])
    parts.extend(month_labels(days, origin, left, top, step, mobile))
    for row, label in ((1, "M"), (3, "W"), (5, "F")):
        parts.append(text(left - 30, top + row * step + cell - 3, label, 18 if mobile else 11, "#B5C8DB", 'class="mono"'))
    points: list[tuple[float, float]] = []
    parts.append('<g id="contribution-grid">')
    for item in days:
        column = (item.day - origin).days // 7
        row = (item.day.weekday() + 1) % 7
        x, y = left + column * step, top + row * step
        tooltip = f"{item.day.isoformat()}: {item.count} contribution{'s' if item.count != 1 else ''}; intensity {item.level}/4"
        parts.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="{4 if mobile else 3}" '
            f'fill="{PALETTE[item.level]}" stroke="#24435B" stroke-opacity=".4" '
            f'data-date="{item.day.isoformat()}" data-count="{item.count}" data-level="{item.level}"><title>{escape(tooltip)}</title></rect>'
        )
        if item.count:
            points.append((x + cell / 2, y + cell / 2))
    parts.append('</g>')
    if animated and len(points) >= 2:
        route = "M" + " L".join(f"{x:g},{y:g}" for x, y in points)
        parts.append('<g class="motion" aria-hidden="true">')
        # A small tail follows the same factual active-day route; underlying cell colors never change.
        for index, radius in reversed(list(enumerate((5.5, 4.5, 3.6, 2.8, 2.0)))):
            opacity = 1 - index * 0.15
            parts.append(
                f'<circle r="{radius:g}" fill="#F0CD8D" opacity="{opacity:g}" stroke="#0A1A2D" stroke-width="1.1">'
                f'<animateMotion path="{route}" dur="24s" begin="{-index*0.16:g}s" repeatCount="indefinite" '
                'keyPoints="0;1;0" keyTimes="0;.5;1" calcMode="linear"/></circle>'
            )
        parts.append('</g>')
    legend_y = 516 if mobile else 350
    legend_font, legend_offset = (20, 16) if mobile else (11, 11)
    parts.append(text(44, legend_y + legend_offset, "LESS", legend_font, "#B5C8DB", 'class="mono"'))
    legend_left, legend_step, legend_size = (112, 28, 20) if mobile else (92, 22, 15)
    for index, color in enumerate(PALETTE):
        parts.append(f'<rect x="{legend_left+index*legend_step}" y="{legend_y}" width="{legend_size}" height="{legend_size}" rx="3" fill="{color}"/>')
    parts.append(text(263 if mobile else 208, legend_y + legend_offset, "MORE", legend_font, "#B5C8DB", 'class="mono"'))
    if mobile:
        parts.append(text(44, 581, "光点仅作动效，格子保留真实贡献强度。", 22, "#EDF3FA"))
        parts.append(text(44, 620, "SOURCE / GITHUB CALENDAR", 20, "#B5C8DB", 'class="mono"'))
    else:
        parts.append(text(1234, legend_y + 12, "金色轨迹仅经过真实活跃日，格子强度始终保留。", 14, "#B5C8DB", 'text-anchor="end"'))
        parts.append(text(44, 397, f"@{calendar.username} / PUBLIC CONTRIBUTIONS", 12, "#B5C8DB", 'class="mono" letter-spacing="1"'))
        parts.append(text(1234, 397, "SOURCE / GITHUB CALENDAR", 12, "#8CD8DC", 'class="mono" text-anchor="end"'))
    parts.append('</svg>')
    svg = "\n".join(parts) + "\n"
    verify_svg(svg, days, animated and len(points) >= 2)
    return svg


def verify_svg(svg: str, expected_days: tuple[Day, ...], has_motion: bool) -> None:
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
    # Prepare and validate all four SVGs before changing any existing output.
    outputs = {}
    for mobile in (False, True):
        for animated in (True, False):
            name = "contributions" + ("-mobile" if mobile else "") + ("" if animated else "-static") + ".svg"
            outputs[name] = render(calendar, mobile, animated)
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
