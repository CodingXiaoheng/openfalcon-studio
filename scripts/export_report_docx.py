#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parameterized MS-Office-ready Word (.docx) exporter for OpenFalcon Studio reports.

Personal identifiers are strictly injected via CLI flags and never stored in source code.
"""

from __future__ import annotations

import argparse
import io
import os
import re
from pathlib import Path
from typing import Iterable, Optional

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

FONT_EAST_ASIA = "宋体"
FONT_EAST_ASIA_HEAD = "黑体"
FONT_LATIN = "Times New Roman"
FONT_MONO = "Consolas"

COLOR_PRIMARY = RGBColor(0x02, 0x77, 0xBD)
COLOR_TEXT = RGBColor(0x11, 0x18, 0x27)
COLOR_MUTED = RGBColor(0x54, 0x6A, 0x82)
COLOR_CODE = RGBColor(0x02, 0x58, 0x8B)
COLOR_BORDER_HEX = "1E3A5F"
COLOR_HEADER_BG_HEX = "EEF5FC"
COLOR_DROPZONE_BG_HEX = "F7FBFF"
COLOR_DROPZONE_BORDER_HEX = "90B8DC"


def _load_cjk_font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = (
        [
            ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 2),
            ("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc", 0),
            ("/System/Library/Fonts/PingFang.ttc", 0),
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0),
        ]
        if bold
        else [
            ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 2),
            ("/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc", 0),
            ("/System/Library/Fonts/PingFang.ttc", 0),
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
        ]
    )
    for path, idx in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    pass
    return ImageFont.load_default()


def _draw_arrow(
    draw: ImageDraw.ImageDraw,
    p1: tuple[int, int],
    p2: tuple[int, int],
    color: str = "#0277BD",
    width: int = 5,
    both: bool = False,
    dashed: bool = False,
) -> None:
    x1, y1 = p1
    x2, y2 = p2
    if dashed:
        import math

        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist // 18))
        for i in range(0, steps, 2):
            t0 = i / steps
            t1 = min(1.0, (i + 1) / steps)
            sx = int(x1 + (x2 - x1) * t0)
            sy = int(y1 + (y2 - y1) * t0)
            ex = int(x1 + (x2 - x1) * t1)
            ey = int(y1 + (y2 - y1) * t1)
            draw.line([(sx, sy), (ex, ey)], fill=color, width=width)
    else:
        draw.line([p1, p2], fill=color, width=width)

    import math

    def _head(tail: tuple[int, int], tip: tuple[int, int]) -> None:
        ang = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
        alen = 18
        spread = 0.45
        lx = tip[0] - alen * math.cos(ang - spread)
        ly = tip[1] - alen * math.sin(ang - spread)
        rx = tip[0] - alen * math.cos(ang + spread)
        ry = tip[1] - alen * math.sin(ang + spread)
        draw.polygon([tip, (lx, ly), (rx, ry)], fill=color)

    _head(p1, p2)
    if both:
        _head(p2, p1)


def _draw_box(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    title: str,
    lines: list[str],
    fill: str,
    outline: str,
    title_fill: str,
    font_title: ImageFont.FreeTypeFont,
    font_body: ImageFont.FreeTypeFont,
    header_h: int = 44,
    radius: int = 16,
) -> None:
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=3)
    draw.rounded_rectangle((x0, y0, x1, y0 + header_h), radius=radius, fill=title_fill, outline=outline, width=2)
    draw.rectangle((x0 + 2, y0 + header_h // 2, x1 - 2, y0 + header_h), fill=title_fill)
    bbox = draw.textbbox((0, 0), title, font=font_title)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x0 + (x1 - x0 - tw) // 2, y0 + (header_h - th) // 2 - 2), title, fill="#FFFFFF", font=font_title)

    cy = y0 + header_h + 14
    for ln in lines:
        draw.text((x0 + 18, cy), ln, fill="#0C233C", font=font_body)
        cy += 30


def render_architecture_diagram_png() -> bytes:
    """Render crisp 1800x760 PNG three-tier architecture diagram."""
    W, H = 1800, 760
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)

    f_h1 = _load_cjk_font(30, bold=True)
    f_t = _load_cjk_font(22, bold=True)
    f_b = _load_cjk_font(19, bold=False)
    f_s = _load_cjk_font(17, bold=False)

    d.rounded_rectangle((12, 12, W - 12, H - 12), radius=20, fill="#F9FCFF", outline="#CBE0F5", width=3)
    title = "OpenFalcon Studio 三端解耦协同总体架构图"
    tb = d.textbbox((0, 0), title, font=f_h1)
    d.text(((W - (tb[2] - tb[0])) // 2, 28), title, fill="#0C233C", font=f_h1)

    # Tier 1: MiniProgram
    _draw_box(
        d, (46, 118, 436, 560),
        "微信小程序端（6 个原生页面）",
        [
            "• 看板页  dashboard（F1/F2/F8）",
            "• 终端页  terminal（F3/F4）",
            "• 文件页  files（F5 / .amr）",
            "• 许愿页  wish（F4/F6/F7）",
            "• 详情页  wish-detail (?id=)",
            "• 个人页  profile（F9/F10）",
            "",
            "统一拦截封装：utils/request.js",
            "· Bearer JWT 自动注入与 401 清态",
            "· MD3 浅蓝色主题 + 互斥防抖锁",
            "· 零 API Key 残留（符合 R6/V3）",
        ],
        fill="#FFFFFF", outline="#0277BD", title_fill="#0277BD",
        font_title=f_t, font_body=f_b,
    )

    # Tier 2: Backend Container
    d.rounded_rectangle((536, 98, 1270, 620), radius=20, fill="#EFF6FD", outline="#0277BD", width=4)
    d.rounded_rectangle((536, 98, 1270, 148), radius=20, fill="#01579B", outline="#0277BD", width=2)
    d.rectangle((538, 124, 1268, 148), fill="#01579B")
    bt = "FastAPI 后端容器（Docker · network_mode: host · :8000）"
    btb = d.textbbox((0, 0), bt, font=f_t)
    d.text((536 + (734 - (btb[2] - btb[0])) // 2, 110), bt, fill="#FFFFFF", font=f_t)

    _draw_box(
        d, (562, 170, 900, 342),
        "REST API 路由群（7 组）",
        [
            "auth / saved-devices（JWT）",
            "devices / debug（防变砖护栏）",
            "fs / wishes / stats（聚合）",
            "Pydantic 边界校验 · 审计入库",
        ],
        fill="#FFFFFF", outline="#3B82C4", title_fill="#1976D2",
        font_title=f_t, font_body=f_b, header_h=40,
    )
    _draw_box(
        d, (922, 170, 1244, 342),
        "SessionManager 传输抽象",
        [
            "LanPenClient（UDP + 9B帧 WS）",
            "MockPenSandbox（离线 000000）",
            "Weston 480×960 → 960×266",
            "Pillow 无损居中裁切与旋转",
        ],
        fill="#FFFFFF", outline="#3B82C4", title_fill="#1976D2",
        font_title=f_t, font_body=f_b, header_h=40,
    )
    _draw_box(
        d, (562, 368, 900, 588),
        "WishAgent + 预热编译池",
        [
            "Gemini Neon 结构化 JSON 生成",
            "预热 /opt/of-build-pool/template",
            "falcon build + falcon verify",
            "报错诊断回喂（至多 2 轮自愈）",
            "仅通过校验后解锁 .amr 推笔",
        ],
        fill="#FFFFFF", outline="#0F766E", title_fill="#0F766E",
        font_title=f_t, font_body=f_b, header_h=40,
    )
    _draw_box(
        d, (922, 368, 1244, 588),
        "SQLite 3（WAL 持久化）",
        [
            "users（bcrypt 密码哈希）",
            "saved_devices（设备簿 CRUD）",
            "command_logs（护栏拦截审计）",
            "wish_tasks（编译与自愈追踪）",
            "卷挂载：./backend/data/studio.db",
        ],
        fill="#FFFFFF", outline="#B45309", title_fill="#B45309",
        font_title=f_t, font_body=f_b, header_h=40,
    )

    # Tier 3: Hardware Pen
    _draw_box(
        d, (1368, 118, 1754, 480),
        "词典笔 P5 真机（RK3566）",
        [
            "of-agent v0.2.10（Rust musl）",
            "监听：0.0.0.0:18492（免中转）",
            "• UDP OF_DISCOVER_V1 响应",
            "• WS /ws/lan?pin=6位动态码",
            "• Shell Exec / FS / miniapp_cli",
            "• 截屏：/capture 与 weston",
            "• 异常信号看门狗自动回退原厂",
            "  （三重防变砖底线兜底）",
        ],
        fill="#FFFFFF", outline="#15803D", title_fill="#15803D",
        font_title=f_t, font_body=f_b,
    )

    # Cloud LLM node (bottom right)
    _draw_box(
        d, (1368, 520, 1754, 686),
        "Google Gemini 4 Neon API",
        [
            "仅由后端 .env 代理转发",
            "x-goog-api-key 请求头鉴权",
            "局部 GEMINI_PROXY（不串扰LAN）",
        ],
        fill="#FFFBEB", outline="#D97706", title_fill="#D97706",
        font_title=f_t, font_body=f_b, header_h=40,
    )

    # Connectors & labels
    _draw_arrow(d, (438, 330), (532, 330), color="#0277BD", both=True)
    d.text((444, 286), "wx.request\nLAN :8000", fill="#02588B", font=f_s)

    _draw_arrow(d, (1272, 260), (1364, 260), color="#15803D", both=True)
    d.text((1276, 198), "UDP/WS\n9B 帧\n:18492", fill="#15803D", font=f_s)

    _draw_arrow(d, (900, 600), (1364, 600), color="#D97706", both=True, dashed=True)
    d.text((1040, 628), "HTTPS JSON 结构化代码生成 / 诊断自愈回喂", fill="#92400E", font=f_s)

    # Bottom legend
    d.text(
        (46, 650),
        "说明：所有 API 密钥均收口于后端容器 .env；无实体词典笔时可通过 MockPenSandbox（PIN 000000）闭环运行全部功能。",
        fill="#546A82", font=f_s,
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def render_er_diagram_png() -> bytes:
    """Render crisp 1800x780 PNG SQLite ER diagram."""
    W, H = 1800, 780
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)

    f_h1 = _load_cjk_font(30, bold=True)
    f_t = _load_cjk_font(22, bold=True)
    f_b = _load_cjk_font(18, bold=False)
    f_s = _load_cjk_font(17, bold=False)

    d.rounded_rectangle((12, 12, W - 12, H - 12), radius=20, fill="#F9FCFF", outline="#CBE0F5", width=3)
    title = "OpenFalcon Studio SQLite（WAL）数据库实体关系（ER）图"
    tb = d.textbbox((0, 0), title, font=f_h1)
    d.text(((W - (tb[2] - tb[0])) // 2, 26), title, fill="#0C233C", font=f_h1)

    _draw_box(
        d, (60, 260, 410, 468),
        "users（开发者用户表）",
        [
            "PK  id              INTEGER",
            "UK  username        TEXT",
            "    password_hash   TEXT (bcrypt)",
            "    created_at      INTEGER",
        ],
        fill="#FFFFFF", outline="#0277BD", title_fill="#0277BD",
        font_title=f_t, font_body=f_b, header_h=44,
    )

    _draw_box(
        d, (590, 108, 1040, 420),
        "saved_devices（常用设备簿）",
        [
            "PK  id                INTEGER",
            "FK  user_id           INTEGER (0=公共)",
            "    name              TEXT",
            "    host              TEXT (IP/mock)",
            "    port              INTEGER (18492)",
            "    pin_hint          TEXT",
            "    model             TEXT",
            "    last_connected_at INTEGER",
            "    created_at        INTEGER",
        ],
        fill="#FFFFFF", outline="#0F766E", title_fill="#0F766E",
        font_title=f_t, font_body=f_b, header_h=44,
    )

    _draw_box(
        d, (590, 456, 1040, 742),
        "command_logs（命令与护栏审计）",
        [
            "PK  id              INTEGER",
            "FK  user_id         INTEGER",
            "    device_label    TEXT",
            "    cmd             TEXT (<=512)",
            "    exit_code       INTEGER",
            "    duration_ms     INTEGER",
            "    blocked         INTEGER (0/1)",
            "    output_preview  TEXT",
        ],
        fill="#FFFFFF", outline="#B45309", title_fill="#B45309",
        font_title=f_t, font_body=f_b, header_h=44,
    )

    _draw_box(
        d, (1190, 128, 1730, 720),
        "wish_tasks（AI 许愿构建追踪表）",
        [
            "PK  id              INTEGER",
            "FK  user_id         INTEGER",
            "    title           TEXT",
            "    prompt          TEXT (<=1000)",
            "    target_profile  TEXT (p5/x3s/r3...)",
            "    app_id          TEXT (org.openpen.wish.*)",
            "    status          TEXT (pending/succeeded/failed)",
            "    stage_text      TEXT",
            "    heal_rounds     INTEGER (0..2)",
            "    compile_ok      INTEGER (0/1)",
            "    verify_report   TEXT",
            "    vue_source      TEXT",
            "    amr_path        TEXT",
            "    amr_size        INTEGER",
            "    last_shot_b64   TEXT",
            "    error_msg       TEXT",
            "    created_at / updated_at  INTEGER",
        ],
        fill="#FFFFFF", outline="#1D4ED8", title_fill="#1D4ED8",
        font_title=f_t, font_body=f_b, header_h=44,
    )

    # Relationships (1:N)
    d.line([(410, 320), (500, 320), (500, 260), (586, 260)], fill="#0F766E", width=4)
    _draw_arrow(d, (550, 260), (588, 260), color="#0F766E", width=4)
    d.text((426, 286), "1 : N", fill="#0F766E", font=f_s)

    d.line([(410, 390), (500, 390), (500, 596), (586, 596)], fill="#B45309", width=4)
    _draw_arrow(d, (550, 596), (588, 596), color="#B45309", width=4)
    d.text((426, 400), "1 : N", fill="#B45309", font=f_s)

    d.line([(235, 260), (235, 76), (1460, 76), (1460, 124)], fill="#1D4ED8", width=4)
    _draw_arrow(d, (1460, 96), (1460, 126), color="#1D4ED8", width=4)
    d.text((250, 82), "1 : N   提交 / 追踪许愿构建 (user_id)", fill="#1D4ED8", font=f_s)

    d.text(
        (60, 690),
        "注：启用 PRAGMA journal_mode=WAL 与 foreign_keys=ON；\n未登录访客默认使用 user_id=0 公共沙箱空间，确保零门槛演示。",
        fill="#546A82", font=f_s,
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _set_run_font(
    run,
    size_pt: float,
    east_asia: str = FONT_EAST_ASIA,
    latin: str = FONT_LATIN,
    bold: bool = False,
    color: Optional[RGBColor] = None,
) -> None:
    run.font.name = latin
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:eastAsia"), east_asia)
    rFonts.set(qn("w:cs"), latin)


def _set_para_indent_chars(para, first_line_chars: int = 200, first_line_twips: int = 480) -> None:
    pPr = para._p.get_or_add_pPr()
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    ind.set(qn("w:firstLineChars"), str(first_line_chars))
    ind.set(qn("w:firstLine"), str(first_line_twips))


def _set_para_outline_level(para, level: int) -> None:
    pPr = para._p.get_or_add_pPr()
    old = pPr.find(qn("w:outlineLvl"))
    if old is not None:
        pPr.remove(old)
    el = OxmlElement("w:outlineLvl")
    el.set(qn("w:val"), str(level))
    pPr.append(el)


def _set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:shd"))
    if old is not None:
        tcPr.remove(old)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def _set_cell_margins(cell, top: int = 90, bottom: int = 90, left: int = 120, right: int = 120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f"</w:tcMar>"
    )
    tcPr.append(tcMar)


def _set_table_three_line_borders(table) -> None:
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None:
        tblPr.remove(old)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="12" w:space="0" w:color="{COLOR_BORDER_HEX}"/>'
        f'<w:bottom w:val="single" w:sz="12" w:space="0" w:color="{COLOR_BORDER_HEX}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="none"/>'
        f'<w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def _set_row_bottom_border(row, sz: int = 8, color: str = COLOR_BORDER_HEX) -> None:
    for cell in row.cells:
        tcPr = cell._tc.get_or_add_tcPr()
        old = tcPr.find(qn("w:tcBorders"))
        if old is not None:
            tcPr.remove(old)
        tcBorders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f"</w:tcBorders>"
        )
        tcPr.append(tcBorders)


def _set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))


def _add_p_bottom_border(para, color: str = "90B8DC", sz: int = 6) -> None:
    pPr = para._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)


def _add_xml_field(para, field_instr: str, preview_text: str = "", size_pt: float = 10.5, color: Optional[RGBColor] = None) -> None:
    r_begin = para.add_run()
    _set_run_font(r_begin, size_pt, color=color)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld_begin)

    r_instr = para.add_run()
    _set_run_font(r_instr, size_pt, color=color)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_instr} "
    r_instr._r.append(instr)

    r_sep = para.add_run()
    _set_run_font(r_sep, size_pt, color=color)
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    if preview_text:
        r_prev = para.add_run(preview_text)
        _set_run_font(r_prev, size_pt, color=color)

    r_end = para.add_run()
    _set_run_font(r_end, size_pt, color=color)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


INLINE_TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")


def _append_inline_markdown(
    para,
    text: str,
    size_pt: float = 12.0,
    east_asia: str = FONT_EAST_ASIA,
    base_bold: bool = False,
    base_color: RGBColor = COLOR_TEXT,
) -> None:
    parts = INLINE_TOKEN_RE.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = para.add_run(part[2:-2])
            _set_run_font(run, size_pt, east_asia=east_asia, bold=True, color=base_color)
        elif part.startswith("`") and part.endswith("`") and len(part) >= 2:
            run = para.add_run(part[1:-1])
            _set_run_font(
                run,
                max(9.0, size_pt - 1.5),
                east_asia=FONT_EAST_ASIA,
                latin=FONT_MONO,
                bold=base_bold,
                color=COLOR_CODE,
            )
            rPr = run._r.get_or_add_rPr()
            rPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F2F6FA"/>'))
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            label = part[1 : part.index("](")]
            run = para.add_run(label)
            _set_run_font(run, size_pt, east_asia=east_asia, bold=base_bold, color=COLOR_PRIMARY)
        else:
            run = para.add_run(part)
            _set_run_font(run, size_pt, east_asia=east_asia, bold=base_bold, color=base_color)


def _configure_page_a4(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.8)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)


def _enable_update_fields_on_open(doc: Document) -> None:
    settings_el = doc.settings.element
    if settings_el.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings_el.append(uf)


def _configure_base_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_LATIN
    normal.font.size = Pt(12)
    rPr = normal.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), FONT_LATIN)
    rFonts.set(qn("w:hAnsi"), FONT_LATIN)
    rFonts.set(qn("w:eastAsia"), FONT_EAST_ASIA)
    rFonts.set(qn("w:cs"), FONT_LATIN)

    for style_name, sz, ea in (
        ("Heading 1", 16, FONT_EAST_ASIA_HEAD),
        ("Heading 2", 14, FONT_EAST_ASIA_HEAD),
        ("Heading 3", 12, FONT_EAST_ASIA),
    ):
        st = doc.styles[style_name]
        st.font.name = FONT_LATIN
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = COLOR_TEXT
        srPr = st.element.get_or_add_rPr()
        srFonts = srPr.find(qn("w:rFonts"))
        if srFonts is None:
            srFonts = OxmlElement("w:rFonts")
            srPr.insert(0, srFonts)
        srFonts.set(qn("w:ascii"), FONT_LATIN)
        srFonts.set(qn("w:hAnsi"), FONT_LATIN)
        srFonts.set(qn("w:eastAsia"), ea)
        srFonts.set(qn("w:cs"), FONT_LATIN)


def _add_cover_page(
    doc: Document,
    class_name: str,
    student_id: str,
    student_name: str,
    repo_url: str,
    subtitle: str = "开  发  文  档",
) -> None:
    _configure_page_a4(doc.sections[0])

    p_uni = doc.add_paragraph()
    p_uni.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_uni.paragraph_format.space_before = Pt(46)
    p_uni.paragraph_format.space_after = Pt(10)
    r = p_uni.add_run("杭州师范大学  数学学院")
    _set_run_font(r, 22, east_asia=FONT_EAST_ASIA_HEAD, bold=True, color=COLOR_TEXT)

    p_course = doc.add_paragraph()
    p_course.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_course.paragraph_format.space_after = Pt(58)
    r = p_course.add_run("2026—2027 学年第一学期《移动项目开发》课程期末考核")
    _set_run_font(r, 14, east_asia=FONT_EAST_ASIA, bold=False, color=COLOR_MUTED)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(10)
    p_title.paragraph_format.space_after = Pt(12)
    p_title.paragraph_format.line_spacing = 1.35
    r = p_title.add_run("OpenFalcon Studio：\n词典笔开发者移动调试与 AI 轻应用工坊")
    _set_run_font(r, 22, east_asia=FONT_EAST_ASIA_HEAD, bold=True, color=COLOR_PRIMARY)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_before = Pt(18)
    p_sub.paragraph_format.space_after = Pt(88)
    r = p_sub.add_run(subtitle)
    _set_run_font(r, 26, east_asia=FONT_EAST_ASIA_HEAD, bold=True, color=COLOR_TEXT)

    meta_rows = [
        ("项目名称", "OpenFalcon Studio（词典笔移动调试与 AI 轻应用工坊）"),
        ("微信类目", "工具 → 设备管理 / 效率（个人主体可发布范围）"),
        ("专业班级", class_name),
        ("学    号", student_id),
        ("姓    名", student_name),
        ("开源仓库", repo_url),
        ("提交日期", "2026 年 12 月"),
    ]
    tbl = doc.add_table(rows=len(meta_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    col_widths = [Cm(3.6), Cm(10.8)]
    for row_idx, (k, v) in enumerate(meta_rows):
        row = tbl.rows[row_idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = col_widths[0], col_widths[1]
        _set_cell_margins(c0, top=110, bottom=110, left=140, right=100)
        _set_cell_margins(c1, top=110, bottom=110, left=140, right=100)

        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r0 = p0.add_run(f"{k}：")
        _set_run_font(r0, 13, east_asia=FONT_EAST_ASIA, bold=True, color=COLOR_TEXT)

        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = p1.add_run(v)
        _set_run_font(r1, 12.5, east_asia=FONT_EAST_ASIA, bold=False, color=COLOR_TEXT)

        # Underline on right cell only for clean academic cover look
        tcPr = c1._tc.get_or_add_tcPr()
        tcPr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="6B829A"/>'
                f"</w:tcBorders>"
            )
        )
        tcPr0 = c0._tc.get_or_add_tcPr()
        tcPr0.append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="none"/></w:tcBorders>'
        ))

    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_foot.paragraph_format.space_before = Pt(72)
    r = p_foot.add_run("杭州师范大学数学学院制 · 数据科学与大数据技术专业")
    _set_run_font(r, 11, east_asia=FONT_EAST_ASIA, color=COLOR_MUTED)


def _setup_body_section(doc: Document, header_text: str) -> None:
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    _configure_page_a4(sec)
    sec.header.is_linked_to_previous = False
    sec.footer.is_linked_to_previous = False

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run(header_text)
    _set_run_font(hr, 10.5, east_asia=FONT_EAST_ASIA, color=COLOR_MUTED)
    _add_p_bottom_border(hp, color="B8D3EC", sz=6)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_pre = fp.add_run("第 ")
    _set_run_font(r_pre, 10.5, east_asia=FONT_EAST_ASIA, color=COLOR_MUTED)
    _add_xml_field(fp, "PAGE", preview_text="1", size_pt=10.5, color=COLOR_MUTED)
    r_post = fp.add_run(" 页")
    _set_run_font(r_post, 10.5, east_asia=FONT_EAST_ASIA, color=COLOR_MUTED)


def _add_toc_page(doc: Document, md_lines: list[str]) -> None:
    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_before = Pt(12)
    p_t.paragraph_format.space_after = Pt(18)
    r = p_t.add_run("目  录")
    _set_run_font(r, 18, east_asia=FONT_EAST_ASIA_HEAD, bold=True, color=COLOR_TEXT)

    preview_lines: list[str] = []
    for raw in md_lines:
        if raw.startswith("# ") and not raw.startswith("# 《"):
            preview_lines.append(raw[2:].strip())
        elif raw.startswith("## "):
            preview_lines.append("    " + raw[3:].strip())

    # Insert genuine Word TOC field with pre-rendered preview text
    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.line_spacing = 1.5
    r_b = p_toc.add_run()
    _set_run_font(r_b, 11.5)
    fc_b = OxmlElement("w:fldChar")
    fc_b.set(qn("w:fldCharType"), "begin")
    r_b._r.append(fc_b)

    r_i = p_toc.add_run()
    _set_run_font(r_i, 11.5)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    r_i._r.append(instr)

    r_s = p_toc.add_run()
    _set_run_font(r_s, 11.5)
    fc_s = OxmlElement("w:fldChar")
    fc_s.set(qn("w:fldCharType"), "separate")
    r_s._r.append(fc_s)

    for idx, pl in enumerate(preview_lines):
        is_top = not pl.startswith("    ")
        rp = p_toc.add_run(pl + ("\n" if idx < len(preview_lines) - 1 else ""))
        _set_run_font(rp, 12 if is_top else 11, east_asia=FONT_EAST_ASIA, bold=is_top, color=COLOR_TEXT)

    r_e = p_toc.add_run()
    _set_run_font(r_e, 11.5)
    fc_e = OxmlElement("w:fldChar")
    fc_e.set(qn("w:fldCharType"), "end")
    r_e._r.append(fc_e)

    p_tip = doc.add_paragraph()
    p_tip.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tip.paragraph_format.space_before = Pt(18)
    rt = p_tip.add_run("（提示：在 Microsoft Word 中打开时将自动提示更新域；亦可右键目录选择“更新域 → 更新整个目录”刷新准确页码。）")
    _set_run_font(rt, 9.5, east_asia=FONT_EAST_ASIA, color=COLOR_MUTED)

    doc.add_page_break()


def _add_screenshot_dropzone(doc: Document, caption_label: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(14.8)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    _set_cell_shading(cell, COLOR_DROPZONE_BG_HEX)
    _set_cell_margins(cell, top=180, bottom=180, left=180, right=180)

    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:trHeight {nsdecls("w")} w:val="2380" w:hRule="atLeast"/>'))

    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="dashed" w:sz="8" w:space="0" w:color="{COLOR_DROPZONE_BORDER_HEX}"/>'
            f'<w:bottom w:val="dashed" w:sz="8" w:space="0" w:color="{COLOR_DROPZONE_BORDER_HEX}"/>'
            f'<w:left w:val="dashed" w:sz="8" w:space="0" w:color="{COLOR_DROPZONE_BORDER_HEX}"/>'
            f'<w:right w:val="dashed" w:sz="8" w:space="0" w:color="{COLOR_DROPZONE_BORDER_HEX}"/>'
            f"</w:tblBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"【在此处拖入/粘贴实测截图：{caption_label}】")
    _set_run_font(r, 10.5, east_asia=FONT_EAST_ASIA, color=COLOR_MUTED)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)


def _render_markdown_table(doc: Document, table_lines: list[str]) -> None:
    def _split_row(line: str) -> list[str]:
        stripped = line.strip().strip("|")
        return [c.strip() for c in stripped.split("|")]

    if len(table_lines) < 2:
        return
    headers = _split_row(table_lines[0])
    # Skip separator row (---)
    data_rows = []
    for ln in table_lines[2:]:
        cells = _split_row(ln)
        if len(cells) < len(headers):
            cells += [""] * (len(headers) - len(cells))
        data_rows.append(cells[: len(headers)])

    tbl = doc.add_table(rows=1 + len(data_rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    _set_table_three_line_borders(tbl)

    hdr_row = tbl.rows[0]
    _set_row_header(hdr_row)
    _set_row_bottom_border(hdr_row, sz=8, color=COLOR_BORDER_HEX)
    for j, htxt in enumerate(headers):
        c = hdr_row.cells[j]
        _set_cell_shading(c, COLOR_HEADER_BG_HEX)
        _set_cell_margins(c, top=85, bottom=85, left=95, right=95)
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        _append_inline_markdown(p, htxt, size_pt=10.0, east_asia=FONT_EAST_ASIA, base_bold=True, base_color=COLOR_TEXT)

    for i, rvals in enumerate(data_rows):
        row = tbl.rows[i + 1]
        for j, val in enumerate(rvals):
            c = row.cells[j]
            _set_cell_margins(c, top=75, bottom=75, left=95, right=95)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            _append_inline_markdown(p, val, size_pt=9.5, east_asia=FONT_EAST_ASIA, base_color=COLOR_TEXT)
        if i < len(data_rows) - 1:
            _set_row_bottom_border(row, sz=4, color="E2ECF5")

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)


def _render_body_markdown(
    doc: Document,
    md_text: str,
    include_diagrams: bool = True,
    add_dropzones: bool = True,
    skip_first_h1_and_quote: bool = True,
    base_dir: Optional[Path] = None,
) -> None:
    lines = md_text.splitlines()
    n = len(lines)
    i = 0
    in_references = False
    in_screenshot_section = False
    skipped_title = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Skip initial markdown document title & metadata quote (already rendered on cover)
        if skip_first_h1_and_quote and not skipped_title and stripped.startswith("# 《"):
            skipped_title = True
            i += 1
            while i < n and (not lines[i].strip() or lines[i].strip().startswith(">") or lines[i].strip() == "---"):
                i += 1
            continue

        if not stripped or stripped == "---":
            i += 1
            continue

        # Blockquotes (keep as subtle shaded note boxes after cover)
        if stripped.startswith(">"):
            q_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            c = tbl.rows[0].cells[0]
            _set_cell_shading(c, "F4F8FD")
            _set_cell_margins(c, top=80, bottom=80, left=140, right=140)
            c._tc.get_or_add_tcPr().append(
                parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    f'<w:left w:val="single" w:sz="18" w:space="0" w:color="0277BD"/>'
                    f'<w:top w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/>'
                    f"</w:tcBorders>"
                )
            )
            p = c.paragraphs[0]
            p.paragraph_format.line_spacing = 1.4
            _append_inline_markdown(p, "\n".join(q_lines), size_pt=10.5, base_color=COLOR_MUTED)
            sp = doc.add_paragraph()
            sp.paragraph_format.space_after = Pt(4)
            continue

        # Fenced code blocks / mermaid diagrams
        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            i += 1
            block_lines: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                block_lines.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            content = "\n".join(block_lines)
            if lang == "mermaid" and include_diagrams:
                if "flowchart" in content:
                    png = render_architecture_diagram_png()
                    cap = "图 3-1  OpenFalcon Studio 三端解耦协同总体架构图"
                elif "erDiagram" in content:
                    png = render_er_diagram_png()
                    cap = "图 5-1  OpenFalcon Studio SQLite 数据库实体关系（ER）图"
                else:
                    png = b""
                    cap = ""
                if png:
                    p_img = doc.add_paragraph()
                    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_img.paragraph_format.space_before = Pt(6)
                    p_img.paragraph_format.space_after = Pt(4)
                    p_img.add_run().add_picture(io.BytesIO(png), width=Cm(15.2))
                    p_cap = doc.add_paragraph()
                    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_cap.paragraph_format.space_after = Pt(10)
                    rc = p_cap.add_run(cap)
                    _set_run_font(rc, 10.5, east_asia=FONT_EAST_ASIA, bold=True, color=COLOR_MUTED)
                    continue
            # Regular code block fallback
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            c = tbl.rows[0].cells[0]
            _set_cell_shading(c, "F4F7FA")
            _set_cell_margins(c, top=80, bottom=80, left=120, right=120)
            p = c.paragraphs[0]
            p.paragraph_format.line_spacing = 1.2
            rc = p.add_run(content)
            _set_run_font(rc, 9.5, east_asia=FONT_EAST_ASIA, latin=FONT_MONO, color=COLOR_TEXT)
            continue

        # Markdown Tables
        if stripped.startswith("|") and i + 1 < n and lines[i + 1].strip().startswith("|") and "---" in lines[i + 1]:
            tbl_lines: list[str] = []
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            _render_markdown_table(doc, tbl_lines)
            continue

        # Headings
        if stripped.startswith("# "):
            htext = stripped[2:].strip()
            in_references = htext.startswith("九、")
            in_screenshot_section = False
            if htext.startswith(("九、", "十、")):
                doc.add_page_break()
            p = doc.add_paragraph(style="Heading 1")
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.5
            _set_para_indent_chars(p, 0, 0)
            _set_para_outline_level(p, 0)
            _append_inline_markdown(p, htext, size_pt=16.0, east_asia=FONT_EAST_ASIA_HEAD, base_bold=True, base_color=COLOR_TEXT)
            i += 1
            continue

        if stripped.startswith("## "):
            htext = stripped[3:].strip()
            in_screenshot_section = "运行截图" in htext
            if "附录 C" in htext:
                doc.add_page_break()
            p = doc.add_paragraph(style="Heading 2")
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.5
            _set_para_indent_chars(p, 0, 0)
            _set_para_outline_level(p, 1)
            _append_inline_markdown(p, htext, size_pt=14.0, east_asia=FONT_EAST_ASIA_HEAD, base_bold=True, base_color=COLOR_TEXT)
            i += 1
            continue

        if stripped.startswith("### "):
            htext = stripped[4:].strip()
            p = doc.add_paragraph(style="Heading 3")
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.5
            _set_para_indent_chars(p, 0, 0)
            _set_para_outline_level(p, 2)
            _append_inline_markdown(p, htext, size_pt=12.0, east_asia=FONT_EAST_ASIA, base_bold=True, base_color=COLOR_TEXT)
            i += 1
            continue

        # References ([1]...)
        if in_references and re.match(r"^\[\d+\]", stripped):
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.left_indent = Pt(24)
            p.paragraph_format.first_line_indent = Pt(-24)
            _append_inline_markdown(p, stripped, size_pt=12.0, east_asia=FONT_EAST_ASIA)
            i += 1
            continue

        # Standalone Markdown image ![alt](relative/path.png)
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            alt_text, rel_path = m_img.group(1).strip(), m_img.group(2).strip()
            img_file = (base_dir / rel_path) if base_dir is not None else Path(rel_path)
            if img_file.exists():
                with Image.open(img_file) as im_info:
                    iw, ih = im_info.size
                max_w_cm = 15.0
                max_h_cm = 9.8
                width_cm = max_w_cm
                if iw > 0 and ih > 0:
                    height_cm = width_cm * (ih / iw)
                    if height_cm > max_h_cm:
                        width_cm = max_h_cm * (iw / ih)
                if doc.paragraphs:
                    doc.paragraphs[-1].paragraph_format.keep_with_next = True
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(4)
                p_img.paragraph_format.space_after = Pt(2)
                p_img.paragraph_format.keep_with_next = bool(alt_text)
                p_img.add_run().add_picture(str(img_file), width=Cm(width_cm))
                if alt_text:
                    p_cap = doc.add_paragraph()
                    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_cap.paragraph_format.space_before = Pt(0)
                    p_cap.paragraph_format.space_after = Pt(8)
                    rc = p_cap.add_run(alt_text)
                    _set_run_font(rc, 9.5, east_asia=FONT_EAST_ASIA, bold=True, color=COLOR_MUTED)
                i += 1
                continue

        # Ordered / unordered list items
        m_num = re.match(r"^(\d+\.\s+)(.+)$", stripped)
        m_bul = re.match(r"^[-*]\s+(.+)$", stripped)
        if m_num or m_bul:
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.left_indent = Pt(24)
            p.paragraph_format.first_line_indent = Pt(-16)
            txt = (m_num.group(1) + m_num.group(2)) if m_num else ("• " + m_bul.group(1))
            _append_inline_markdown(p, txt, size_pt=12.0, east_asia=FONT_EAST_ASIA)
            next_is_img = (i + 1 < n) and bool(re.match(r"^!\[[^\]]*\]\([^)]+\)$", lines[i + 1].strip()))
            if in_screenshot_section and add_dropzones and "图 10-" in txt and not next_is_img:
                m_fig = re.search(r"图 10-\d+", txt)
                label = m_fig.group(0) if m_fig else "运行截图"
                _add_screenshot_dropzone(doc, label)
            i += 1
            continue

        # Standard body paragraph: 宋体小四 12pt, 1.5x line spacing, first-line indent 2 chars
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        _set_para_indent_chars(p, 200, 480)
        _append_inline_markdown(p, stripped, size_pt=12.0, east_asia=FONT_EAST_ASIA)
        i += 1


def _inject_placeholders(text: str, class_name: str, student_id: str, student_name: str, repo_url: str) -> str:
    out = text
    out = out.replace("数科 24X", class_name)
    out = out.replace("【请填写学号】", student_id)
    out = out.replace("【请填写姓名】", student_name)
    out = out.replace("【推送后填写 GitHub / Gitee 地址】", repo_url)
    out = out.replace("`【班级】-【学号】-【姓名】.zip`", f"`{class_name}-{student_id}-{student_name}.zip`")
    return out


def build_main_report_docx(
    src_md: Path,
    out_path: Path,
    class_name: str,
    student_id: str,
    student_name: str,
    repo_url: str,
) -> None:
    raw = src_md.read_text(encoding="utf-8")
    md_text = _inject_placeholders(raw, class_name, student_id, student_name, repo_url)

    doc = Document()
    _configure_base_styles(doc)
    _enable_update_fields_on_open(doc)

    _add_cover_page(doc, class_name, student_id, student_name, repo_url, subtitle="开  发  文  档")
    _setup_body_section(doc, "《移动项目开发》课程开发文档 —— OpenFalcon Studio")
    _add_toc_page(doc, md_text.splitlines())
    _render_body_markdown(
        doc,
        md_text,
        include_diagrams=True,
        add_dropzones=True,
        skip_first_h1_and_quote=True,
        base_dir=src_md.parent,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))


def build_appendix_c_docx(
    src_md: Path,
    out_path: Path,
    class_name: str,
    student_id: str,
    student_name: str,
    repo_url: str,
) -> None:
    raw = src_md.read_text(encoding="utf-8")
    md_text = _inject_placeholders(raw, class_name, student_id, student_name, repo_url)

    doc = Document()
    _configure_base_styles(doc)
    _configure_page_a4(doc.sections[0])

    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_after = Pt(10)
    r = p_t.add_run("附录 C  功能核验表（提交时自查，答辩时对照）")
    _set_run_font(r, 16, east_asia=FONT_EAST_ASIA_HEAD, bold=True, color=COLOR_TEXT)

    # Strip the top '# 附录 C ...' heading since we rendered a centered title
    lines = md_text.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    _render_body_markdown(
        doc,
        "\n".join(lines),
        include_diagrams=False,
        add_dropzones=False,
        skip_first_h1_and_quote=False,
        base_dir=src_md.parent,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Export OpenFalcon Studio Markdown report to MS-Office-ready .docx")
    parser.add_argument("--class-name", default="数科 24X", help="Class name injected into local deliverables only")
    parser.add_argument("--student-id", default="【请填写学号】", help="Student ID injected into local deliverables only")
    parser.add_argument("--student-name", default="【请填写姓名】", help="Student name injected into local deliverables only")
    parser.add_argument(
        "--repo-url",
        default="https://github.com/CodingXiaoheng/openfalcon-studio",
        help="Public Git repository URL",
    )
    parser.add_argument("--out-dir", default="dist", help="Output directory (git-ignored)")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = repo_root / out_dir

    safe_prefix = re.sub(r"[/\\:*?\"<>|\s]+", "", f"{args.class_name}-{args.student_id}-{args.student_name}")
    report_out = out_dir / f"{safe_prefix}-开发文档.docx"
    appc_out = out_dir / f"{safe_prefix}-附录C功能核验表.docx"

    build_main_report_docx(
        repo_root / "docs/development_report.md",
        report_out,
        args.class_name,
        args.student_id,
        args.student_name,
        args.repo_url,
    )
    build_appendix_c_docx(
        repo_root / "docs/appendix_c_function_checklist.md",
        appc_out,
        args.class_name,
        args.student_id,
        args.student_name,
        args.repo_url,
    )
    print(f"Generated: {report_out} ({report_out.stat().st_size} B)")
    print(f"Generated: {appc_out} ({appc_out.stat().st_size} B)")


if __name__ == "__main__":
    main()
