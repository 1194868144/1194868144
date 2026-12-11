#!/usr/bin/env python3
"""Generate glassmorphism & particle-constellation SVG assets for 1194868144 GitHub profile."""
from __future__ import annotations

from html import escape
import math
from pathlib import Path
import random
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

SANS = "ui-sans-serif,system-ui,-apple-system,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',monospace"

WHITE = "#F1F6FC"
MUTED = "#B7CBE0"
CYAN = "#67E8F9"
TEAL = "#5EEAD4"
BLUE = "#60A5FA"
VIOLET = "#C4B5FD"
GOLD = "#FCD34D"


def save_svg(name: str, width: int, height: int, title: str, desc: str, body: str) -> None:
    content = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">\n'
        f'<title id="title">{escape(title)}</title>\n'
        f'<desc id="desc">{escape(desc)}</desc>\n'
        f'{body}\n</svg>\n'
    )
    ET.fromstring(content)
    (ASSETS / name).write_text(content, encoding="utf-8", newline="\n")


def glass_defs(uid: str) -> str:
    return f"""<defs>
  <linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#050B16"/>
    <stop offset="52%" stop-color="#0B172B"/>
    <stop offset="100%" stop-color="#0D1E38"/>
  </linearGradient>
  <radialGradient id="{uid}-orb1" cx="0.18" cy="0.22" r="0.52">
    <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.34"/>
    <stop offset="60%" stop-color="#2563EB" stop-opacity="0.10"/>
    <stop offset="100%" stop-color="#050B16" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="{uid}-orb2" cx="0.84" cy="0.72" r="0.50">
    <stop offset="0%" stop-color="#A78BFA" stop-opacity="0.30"/>
    <stop offset="55%" stop-color="#06B6D4" stop-opacity="0.10"/>
    <stop offset="100%" stop-color="#050B16" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="{uid}-orb3" cx="0.78" cy="0.18" r="0.36">
    <stop offset="0%" stop-color="#FBBF24" stop-opacity="0.18"/>
    <stop offset="100%" stop-color="#050B16" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="{uid}-glass" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.16"/>
    <stop offset="45%" stop-color="#93C5FD" stop-opacity="0.07"/>
    <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.03"/>
  </linearGradient>
  <linearGradient id="{uid}-stroke" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#E0F2FE" stop-opacity="0.58"/>
    <stop offset="50%" stop-color="#7DD3FC" stop-opacity="0.22"/>
    <stop offset="100%" stop-color="#C4B5FD" stop-opacity="0.45"/>
  </linearGradient>
  <linearGradient id="{uid}-sheen" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
    <stop offset="50%" stop-color="#E0F2FE" stop-opacity="0.12"/>
    <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <filter id="{uid}-blur" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="22"/>
  </filter>
  <filter id="{uid}-glow" x="-40%" y="-40%" width="180%" height="180%">
    <feGaussianBlur stdDeviation="3.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>"""


def particle_field(w: int, h: int, seed: int, count: int, animated: bool) -> str:
    rng = random.Random(seed)
    pts: list[tuple[float, float, float, str, float, float]] = []
    colors = [CYAN, TEAL, VIOLET, GOLD, "#E0F2FE"]
    for _ in range(count):
        x = rng.uniform(28, w - 28)
        y = rng.uniform(24, h - 24)
        r = rng.choice([1.4, 1.8, 2.2, 2.7, 3.2])
        col = rng.choice(colors)
        dur = rng.uniform(4.2, 8.8)
        dx = rng.uniform(-10, 10)
        dy = rng.uniform(-8, 8)
        pts.append((x, y, r, col, dur, dx + dy))

    lines = ['<g class="particles">']
    # Constellation links between close particles
    for i in range(len(pts)):
        x1, y1 = pts[i][0], pts[i][1]
        for j in range(i + 1, len(pts)):
            x2, y2 = pts[j][0], pts[j][1]
            dist = math.hypot(x2 - x1, y2 - y1)
            if dist < (145 if w > 900 else 115):
                op = max(0.06, 0.24 * (1 - dist / 150))
                lines.append(
                    f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                    f'stroke="#7DD3FC" stroke-opacity="{op:.2f}" stroke-width="1"/>'
                )

    for idx, (x, y, r, col, dur, phase) in enumerate(pts):
        begin = f"-{(idx * 0.45) % dur:.2f}s"
        if animated:
            dy = 5.5 if idx % 2 == 0 else -5.5
            lines.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" opacity="0.78">'
                f'<animate attributeName="cy" values="{y:.1f};{y+dy:.1f};{y:.1f}" dur="{dur:.1f}s" begin="{begin}" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.32;0.95;0.32" dur="{dur*0.8:.1f}s" begin="{begin}" repeatCount="indefinite"/>'
                '</circle>'
            )
        else:
            lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" opacity="0.72"/>')
    lines.append("</g>")
    return "\n".join(lines)


def glass_pill(x: float, y: float, text_val: str, color: str, w: int = 160) -> str:
    return (
        f'<g transform="translate({x} {y})">'
        f'<rect x="0" y="0" width="{w}" height="32" rx="16" fill="#FFFFFF" fill-opacity="0.09" stroke="{color}" stroke-opacity="0.5"/>'
        f'<circle cx="16" cy="16" r="3.5" fill="{color}"/>'
        f'<text x="28" y="20.5" font-family="{MONO}" font-size="12.5" fill="{WHITE}" font-weight="600">{escape(text_val)}</text>'
        '</g>'
    )


def build_hero(mobile: bool, animated: bool) -> None:
    w, h = (720, 620) if mobile else (1280, 420)
    uid = f"hg{'m' if mobile else 'd'}{'a' if animated else 's'}"
    pad = 24 if mobile else 32
    gx, gy, gw, gh = pad, pad, w - pad * 2, h - pad * 2

    parts = [
        glass_defs(uid),
        f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}'
        '@media(prefers-reduced-motion:reduce){.anim{display:none}}</style>',
        f'<rect width="{w}" height="{h}" rx="26" fill="url(#{uid}-bg)"/>',
        f'<rect width="{w}" height="{h}" rx="26" fill="url(#{uid}-orb1)"/>',
        f'<rect width="{w}" height="{h}" rx="26" fill="url(#{uid}-orb2)"/>',
        f'<rect width="{w}" height="{h}" rx="26" fill="url(#{uid}-orb3)"/>',
        # Soft blurred aurora blobs behind the glass card
        f'<g filter="url(#{uid}-blur)" opacity="0.55">'
        f'<ellipse cx="{w*0.22:.0f}" cy="{h*0.28:.0f}" rx="{w*0.18:.0f}" ry="{h*0.24:.0f}" fill="#0EA5E9"/>'
        f'<ellipse cx="{w*0.80:.0f}" cy="{h*0.66:.0f}" rx="{w*0.20:.0f}" ry="{h*0.28:.0f}" fill="#8B5CF6"/>'
        '</g>',
        particle_field(w, h, 91 if mobile else 37, 26 if mobile else 38, animated),
        # Main Frosted Glass Card
        f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="24" fill="url(#{uid}-glass)" stroke="url(#{uid}-stroke)" stroke-width="1.4"/>',
        # Top inner specular edge highlight
        f'<path d="M{gx+24} {gy+1.5} H{gx+gw-24}" stroke="#FFFFFF" stroke-opacity="0.45" stroke-width="1.2"/>',
    ]

    if animated:
        parts.append(
            f'<clipPath id="{uid}-clip"><rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" rx="24"/></clipPath>'
            f'<g class="anim" clip-path="url(#{uid}-clip)">'
            f'<rect x="-260" y="{gy}" width="220" height="{gh}" fill="url(#{uid}-sheen)" transform="skewX(-18)">'
            f'<animate attributeName="x" values="-300;{w+320}" dur="7.5s" repeatCount="indefinite"/>'
            '</rect></g>'
        )

    tx = gx + (34 if mobile else 52)
    if mobile:
        parts.extend([
            f'<text x="{tx}" y="82" class="mono" font-size="16" fill="{CYAN}" letter-spacing="2">LUCKY LIU · @1194868144</text>',
            f'<text x="{tx}" y="148" font-size="52" font-weight="800" fill="{WHITE}">我亦无他，</text>',
            f'<text x="{tx}" y="214" font-size="52" font-weight="800" fill="{GOLD}">唯手熟尔。</text>',
            f'<text x="{tx}" y="264" font-size="22" fill="{MUTED}">Java 后端工程师 · AI 工具与工程实践</text>',
            glass_pill(tx, 294, "JAVA BACKEND", GOLD, 166),
            glass_pill(tx + 180, 294, "AI TOOLING", CYAN, 152),
            glass_pill(tx + 346, 294, "CHROME MV3", VIOLET, 156),
        ])
        cx, cy, r = w // 2, 468, 92
    else:
        parts.extend([
            f'<text x="{tx}" y="94" class="mono" font-size="15" fill="{CYAN}" letter-spacing="2">LUCKY LIU · @1194868144</text>',
            f'<text x="{tx}" y="168" font-size="58" font-weight="800" fill="{WHITE}">我亦无他，</text>',
            f'<text x="{tx}" y="238" font-size="58" font-weight="800" fill="{GOLD}">唯手熟尔。</text>',
            f'<text x="{tx}" y="286" font-size="21" fill="{MUTED}">Java 后端工程师 · 保持好奇，沉静生长，构建顺手的工具</text>',
            glass_pill(tx, 316, "JAVA BACKEND", GOLD, 162),
            glass_pill(tx + 176, 316, "AI TOOLING", CYAN, 146),
            glass_pill(tx + 336, 316, "CHROME MV3", VIOLET, 150),
        ])
        cx, cy, r = 1030, 208, 114

    # Right-side orbital glass core with particle satellites
    parts.extend([
        f'<circle cx="{cx}" cy="{cy}" r="{r*1.22:.1f}" fill="#FFFFFF" fill-opacity="0.04" stroke="#7DD3FC" stroke-opacity="0.28" stroke-dasharray="6 6"/>',
        f'<circle cx="{cx}" cy="{cy}" r="{r*0.92:.1f}" fill="none" stroke="{CYAN}" stroke-opacity="0.45" stroke-width="1.5"/>',
        f'<text x="{cx-92}" y="{cy+26}" class="mono" font-size="78" fill="{CYAN}" opacity="0.88">{{</text>',
        f'<text x="{cx+46}" y="{cy+26}" class="mono" font-size="78" fill="{CYAN}" opacity="0.88">}}</text>',
        f'<path d="M{cx-36} {cy+22} L{cx-10} {cy-4} L{cx+8} {cy+10} L{cx+38} {cy-28}" fill="none" stroke="{GOLD}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" filter="url(#{uid}-glow)"/>',
        f'<circle cx="{cx+38}" cy="{cy-28}" r="4.5" fill="{GOLD}"/>',
        f'<text x="{cx}" y="{cy+62}" class="mono" font-size="13" fill="{MUTED}" text-anchor="middle" letter-spacing="1.5">BUILD · MEASURE</text>',
    ])

    if animated:
        parts.append(
            f'<g class="anim" transform="translate({cx} {cy})">'
            f'<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="14s" repeatCount="indefinite"/>'
            f'<circle cx="{r*1.22:.1f}" cy="0" r="5" fill="{GOLD}" filter="url(#{uid}-glow)"/></g>'
            f'<g><animateTransform attributeName="transform" type="rotate" from="180" to="-180" dur="10s" repeatCount="indefinite"/>'
            f'<circle cx="{r*0.92:.1f}" cy="0" r="3.6" fill="{CYAN}" filter="url(#{uid}-glow)"/></g>'
            '</g>'
        )

    name = "hero-glass" + ("-mobile" if mobile else "") + ("" if animated else "-static") + ".svg"
    save_svg(name, w, h, "Lucky Liu · 粒子玻璃主页横幅", "Java 后端工程师 Lucky Liu 的深空玻璃拟态粒子横幅。", "\n".join(parts))


def build_terminal(mobile: bool, static: bool) -> None:
    w, h = (720, 620) if mobile else (1280, 450)
    uid = f"term{'m' if mobile else 'd'}{'s' if static else 'a'}"
    left = 36 if mobile else 52
    parts = [
        glass_defs(uid),
        f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}@media(prefers-reduced-motion:reduce){{.moving{{display:none}}.still{{display:block}}}}@media(prefers-reduced-motion:no-preference){{.still{{display:none}}}}</style>',
        f'<rect width="{w}" height="{h}" rx="22" fill="url(#{uid}-bg)"/>',
        f'<rect width="{w}" height="{h}" rx="22" fill="url(#{uid}-orb1)"/>',
        f'<rect width="{w}" height="{h}" rx="22" fill="url(#{uid}-orb2)"/>',
        particle_field(w, h, 202 if mobile else 101, 18 if mobile else 26, not static),
        # Frosted glass card shell
        f'<rect x="16" y="16" width="{w-32}" height="{h-32}" rx="18" fill="url(#{uid}-glass)" stroke="url(#{uid}-stroke)" stroke-width="1.3"/>',
        f'<path d="M16 68 H{w-16}" stroke="#FFFFFF" stroke-opacity="0.16"/>',
    ]
    for i, c in enumerate(["#FB7185", GOLD, TEAL]):
        parts.append(f'<circle cx="{left+i*22}" cy="42" r="5.5" fill="{c}"/>')
    parts.append(f'<text x="{w/2}" y="48" class="mono" font-size="16" fill="{MUTED}" text-anchor="middle">LuckyLiu.java — Glass Workspace</text>')

    cmd = "~ $ java LuckyLiu --mode=craft"
    if not static:
        parts.append(
            f'<defs><clipPath id="{uid}-type"><rect x="0" y="0" width="0" height="140">'
            '<animate attributeName="width" values="0;0;470;470;0" keyTimes="0;.06;.48;.94;1" dur="8s" repeatCount="indefinite"/>'
            '</rect></clipPath></defs>'
            f'<g class="moving"><text x="{left}" y="116" class="mono" font-size="22" fill="{CYAN}" clip-path="url(#{uid}-type)">{escape(cmd)}</text>'
            f'<rect x="{left}" y="97" width="10" height="22" fill="{CYAN}">'
            f'<animate attributeName="x" values="{left};{left};{left+372};{left+372};{left}" keyTimes="0;.06;.48;.94;1" dur="8s" repeatCount="indefinite"/>'
            '<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>'
            '</rect></g>'
            f'<g class="still"><text x="{left}" y="116" class="mono" font-size="22" fill="{CYAN}">{escape(cmd)}</text></g>'
        )
    else:
        parts.append(f'<text x="{left}" y="116" class="mono" font-size="22" fill="{CYAN}">{escape(cmd)}</text>')

    code_lines = [
        [("final class ", VIOLET), ("LuckyLiu ", GOLD), ("{", WHITE)],
        [("    String ", VIOLET), ("role ", WHITE), ("= ", MUTED), ('"Java Backend &amp; AI Tools";', TEAL)],
        [("    String ", VIOLET), ("focus ", WHITE), ("= ", MUTED), ('"High-Concurrency &amp; Extensions";', CYAN)],
        [("    String ", VIOLET), ("motto ", WHITE), ("= ", MUTED), ('"我亦无他，唯手熟尔。";', GOLD)],
        [("}", WHITE)],
    ]
    for i, spans in enumerate(code_lines):
        y = 166 + i * 42
        row = f'<text x="{left}" y="{y}" class="mono" font-size="22" xml:space="preserve">'
        row += "".join(f'<tspan fill="{c}">{v}</tspan>' for v, c in spans)
        row += "</text>"
        parts.append(row)

    loop_steps = [("阅读原理", GOLD), ("动手重构", CYAN), ("压测验证", TEAL), ("沉淀开源", VIOLET)]
    if mobile:
        parts.append(f'<path d="M{left} 396 H{w-left}" stroke="#FFFFFF" stroke-opacity="0.14"/>')
        parts.append(f'<text x="{left}" y="440" font-size="24" font-weight="700" fill="{WHITE}">工程闭环</text>')
        for i, (label, col) in enumerate(loop_steps):
            bx = left + (i % 2) * 320
            by = 468 + (i // 2) * 52
            parts.append(f'<rect x="{bx}" y="{by}" width="290" height="38" rx="10" fill="#FFFFFF" fill-opacity="0.06" stroke="{col}" stroke-opacity="0.45"/>')
            parts.append(f'<circle cx="{bx+20}" cy="{by+19}" r="4.5" fill="{col}"/>')
            parts.append(f'<text x="{bx+36}" y="{by+25}" font-size="19" fill="{WHITE}">{label}</text>')
    else:
        parts.append(f'<path d="M846 96 V356" stroke="#FFFFFF" stroke-opacity="0.16"/>')
        parts.append(f'<text x="890" y="130" font-size="24" font-weight="700" fill="{WHITE}">工程闭环</text>')
        for i, (label, col) in enumerate(loop_steps):
            y = 178 + i * 52
            parts.append(f'<rect x="888" y="{y-26}" width="318" height="38" rx="10" fill="#FFFFFF" fill-opacity="0.06" stroke="{col}" stroke-opacity="0.38"/>')
            parts.append(f'<circle cx="910" cy="{y-7}" r="5" fill="{col}"/>')
            parts.append(f'<text x="928" y="{y}" font-size="20" fill="{WHITE}">{label}</text>')
        parts.append(f'<path d="M{left} 382 H{w-left}" stroke="#FFFFFF" stroke-opacity="0.14"/>')
        parts.append(f'<text x="{left}" y="414" class="mono" font-size="15" fill="{CYAN}">PROFILE / 1194868144</text>')
        parts.append(f'<text x="{w-left}" y="414" class="mono" font-size="15" fill="{MUTED}" text-anchor="end">GLASS TERMINAL v2</text>')

    name = "terminal" + ("-mobile" if mobile else "") + ("-static" if static else "") + ".svg"
    save_svg(name, w, h, "Lucky Liu 玻璃终端名片", "Java 后端工程师代码名片与工程闭环。", "\n".join(parts))


def build_toolkit(mobile: bool) -> None:
    w, h = (720, 420) if mobile else (1280, 184)
    uid = f"tk{'m' if mobile else 'd'}"
    parts = [
        glass_defs(uid),
        f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}</style>',
        f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-bg)"/>',
        f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-orb1)"/>',
        f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-orb2)"/>',
    ]
    items = [
        ("JAVA", "后端与高并发", GOLD),
        ("AI / MV3", "浏览器扩展与智能体", CYAN),
        ("PYTHON", "自动化与数据渲染", TEAL),
        ("GIT / CI", "工程化与工作流", VIOLET),
    ]
    for i, (title, sub, col) in enumerate(items):
        if mobile:
            col_i, row_i = i % 2, i // 2
            cw, ch = 324, 174
            x = 24 + col_i * 348
            y = 24 + row_i * 196
        else:
            cw, ch = 286, 144
            x = 22 + i * 316
            y = 20
        parts.extend([
            f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="16" fill="url(#{uid}-glass)" stroke="url(#{uid}-stroke)" stroke-width="1.2"/>',
            f'<circle cx="{x+28}" cy="{y+34}" r="6" fill="{col}"/>',
            f'<text x="{x+46}" y="{y+41}" class="mono" font-size="22" font-weight="700" fill="{col}">{escape(title)}</text>',
            f'<text x="{x+28}" y="{y+92}" font-size="20" fill="{WHITE}">{escape(sub)}</text>',
            f'<path d="M{x+24} {y+ch-24} H{x+cw-24}" stroke="{col}" stroke-opacity="0.35" stroke-width="2"/>',
        ])
    save_svg("toolkit-mobile.svg" if mobile else "toolkit.svg", w, h, "技术栈玻璃矩阵", "Java、AI/MV3、Python、Git/CI。", "\n".join(parts))


WORKBENCH = [
    ("workbench-memory", "长期记忆", "obsidian-memory-mcp", "纯 TS 零模型 Obsidian 记忆 MCP（FTS5 + 防臃肿代谢），已适配 dshharness。", BLUE, "NEW · TS MCP"),
    ("workbench-translate", "浏览器插件", "swift-translate", "高并发 SSE 流式双语翻译 & 语境划词取义 Chrome MV3 扩展。", CYAN, "NEW · CHROME MV3"),
    ("workbench-learning", "开源学习", "dsh-learning-coach", "计划驱动的 AI 学习教练工具，内置科目验收与错题跟踪。", GOLD, "LEARNING COACH"),
    ("workbench-plugins", "插件生态", "awesome-dsh-plugin", "DeepSeek Harness 插件精选清单与生态扩展合集。", TEAL, "PLUGIN LIST"),
    ("workbench-profile", "主页实验", "1194868144", "粒子星座 × 玻璃拟态 SVG 与每日真实 GitHub 活跃度渲染。", VIOLET, "GLASS PROFILE"),
]


def build_workbench_cards() -> None:
    for slug, tag_cn, repo, desc, col, badge in WORKBENCH:
        for mobile in (False, True):
            w, h = (720, 250) if mobile else (1280, 172)
            uid = f"{slug}-{'m' if mobile else 'd'}"
            parts = [
                glass_defs(uid),
                f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}</style>',
                f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-bg)"/>',
                f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-orb1)"/>',
                f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-orb2)"/>',
                particle_field(w, h, sum(ord(c) for c in uid), 10 if mobile else 14, False),
                f'<rect x="12" y="12" width="{w-24}" height="{h-24}" rx="16" fill="url(#{uid}-glass)" stroke="url(#{uid}-stroke)" stroke-width="1.2"/>',
            ]
            if mobile:
                parts.extend([
                    f'<circle cx="44" cy="54" r="7" fill="{col}"/>',
                    f'<text x="64" y="62" font-size="28" font-weight="700" fill="{WHITE}">{escape(tag_cn)} · {escape(repo)}</text>',
                    f'<text x="40" y="114" font-size="22" fill="{MUTED}">{escape(desc)}</text>',
                    f'<path d="M40 164 H{w-40}" stroke="#FFFFFF" stroke-opacity="0.14"/>',
                    f'<text x="40" y="206" class="mono" font-size="18" fill="{col}">{escape(badge)}</text>',
                    f'<text x="{w-40}" y="206" font-size="21" fill="{WHITE}" text-anchor="end">查看仓库 ↗</text>',
                ])
            else:
                parts.extend([
                    f'<rect x="34" y="34" width="104" height="104" rx="22" fill="#FFFFFF" fill-opacity="0.06" stroke="{col}" stroke-opacity="0.5"/>',
                    f'<circle cx="86" cy="86" r="16" fill="{col}" fill-opacity="0.24" stroke="{col}" stroke-width="2"/>',
                    f'<circle cx="86" cy="86" r="5" fill="{col}"/>',
                    f'<text x="164" y="64" font-size="27" font-weight="700" fill="{WHITE}">{escape(tag_cn)} · <tspan class="mono" fill="{col}">{escape(repo)}</tspan></text>',
                    f'<text x="164" y="108" font-size="20" fill="{MUTED}">{escape(desc)}</text>',
                    f'<rect x="1032" y="36" width="204" height="32" rx="16" fill="#FFFFFF" fill-opacity="0.07" stroke="{col}" stroke-opacity="0.45"/>',
                    f'<text x="1134" y="57" class="mono" font-size="13" fill="{col}" text-anchor="middle">{escape(badge)}</text>',
                    f'<text x="1234" y="124" font-size="20" fill="{WHITE}" text-anchor="end">查看仓库 ↗</text>',
                ])
            save_svg(slug + ("-mobile" if mobile else "") + ".svg", w, h, f"{tag_cn}：{repo}", desc, "\n".join(parts))


def build_footer_and_divider() -> None:
    save_svg(
        "divider.svg", 1280, 24, "分割线", "发光玻璃分割线",
        '<defs><linearGradient id="dl"><stop stop-color="#38BDF8" stop-opacity="0"/><stop offset="0.5" stop-color="#67E8F9" stop-opacity="0.85"/><stop offset="1" stop-color="#A78BFA" stop-opacity="0"/></linearGradient></defs>'
        '<path d="M0 12 H1280" stroke="url(#dl)" stroke-width="1.5"/>'
        '<path d="M632 12 L640 5 L648 12 L640 19 Z" fill="#FCD34D"/>'
    )
    for mobile in (False, True):
        w, h = (720, 150) if mobile else (1280, 128)
        uid = f"ft{'m' if mobile else 'd'}"
        parts = [
            glass_defs(uid),
            f'<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}</style>',
            f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-bg)"/>',
            f'<rect width="{w}" height="{h}" rx="20" fill="url(#{uid}-orb2)"/>',
            f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="16" fill="url(#{uid}-glass)" stroke="url(#{uid}-stroke)"/>',
            f'<text x="{w/2}" y="{64 if mobile else 56}" font-size="{26 if mobile else 23}" font-weight="700" fill="{GOLD}" text-anchor="middle">心有好奇，行有分寸，日有寸进。</text>',
            f'<text x="{w/2}" y="{104 if mobile else 92}" class="mono" font-size="{16 if mobile else 14}" fill="{MUTED}" text-anchor="middle" letter-spacing="1.5">STAY CURIOUS · BUILD WITH CARE · @1194868144</text>',
        ]
        save_svg("footer-mobile.svg" if mobile else "footer.svg", w, h, "页脚座右铭", "心有好奇，行有分寸，日有寸进。", "\n".join(parts))


if __name__ == "__main__":
    for m in (False, True):
        build_hero(m, True)
        build_hero(m, False)
        build_terminal(m, False)
        build_terminal(m, True)
        build_toolkit(m)
    build_workbench_cards()
    build_footer_and_divider()
    print(f"Generated glassmorphism SVG assets in {ASSETS}")
