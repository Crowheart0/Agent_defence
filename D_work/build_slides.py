# -*- coding: utf-8 -*-
"""Build the final Lab4 Group 6 presentation deck (16:9) with speaker notes."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# ---------- palette ----------
DARK = RGBColor(0x14, 0x26, 0x2D)
TEAL = RGBColor(0x17, 0x63, 0x5F)
TEAL2 = RGBColor(0x26, 0x81, 0x77)
LIGHT = RGBColor(0xF1, 0xF6, 0xF7)
BORDER = RGBColor(0xD7, 0xE1, 0xE5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x4D, 0x62, 0x71)
GREEN_BG = RGBColor(0xDF, 0xF3, 0xEA)
GREEN_TX = RGBColor(0x12, 0x60, 0x3C)
RED_BG = RGBColor(0xFD, 0xE5, 0xE2)
RED_TX = RGBColor(0x9B, 0x2C, 0x20)
AMBER_BG = RGBColor(0xFF, 0xF0, 0xD2)
AMBER_TX = RGBColor(0x87, 0x54, 0x0A)
SOFT_TEAL = RGBColor(0xEA, 0xF5, 0xF2)

FONT = "Microsoft YaHei"
MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

W = 13.333


def add_slide():
    return prs.slides.add_slide(BLANK)


def rect(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE, radius=None):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(0.8)
    shp.shadow.inherit = False
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    return shp


def tb(slide, x, y, w, h, text="", size=12, bold=False, color=DARK, font=FONT,
       align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.05, space_after=2):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = text.split("\n") if isinstance(text, str) else text
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    return box


def rich_text(slide, x, y, w, h, parts, size=12, color=DARK, font=FONT,
              align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line_spacing=1.05, space_after=2):
    """parts: list of paragraphs; each paragraph is list of (text, dict overrides)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(parts):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        if isinstance(para, str):
            para = [(para, {})]
        for text, ov in para:
            r = p.add_run()
            r.text = text
            r.font.name = ov.get("font", font)
            r.font.size = Pt(ov.get("size", size))
            r.font.bold = ov.get("bold", False)
            r.font.color.rgb = ov.get("color", color)
    return box


def header(slide, title, subtitle=None, right_tag="实验四 · 第 6 组", footer="", page=0):
    tb(slide, 0.7, 0.34, 8.4, 0.3, right_tag, size=10.5, color=TEAL, bold=True)
    tb(slide, 0.7, 0.62, 11.9, 0.62, title, size=27, bold=True, color=DARK, line_spacing=0.98)
    if subtitle:
        tb(slide, 0.72, 1.28, 11.9, 0.34, subtitle, size=12.5, bold=True, color=TEAL)
    if footer:
        rect(slide, 0.7, 7.08, 11.93, 0.012, fill=BORDER)
        tb(slide, 0.7, 7.14, 9.0, 0.24, footer, size=9.5, color=MUTED)
        if page:
            tb(slide, 11.4, 7.14, 1.23, 0.24, f"{page:02d} / 08", size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)


def set_cell(cell, text, size=9.5, bold=False, color=DARK, fill=None, font=FONT,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, margins=(0.045, 0.03, 0.045, 0.03),
             line_spacing=1.0):
    cell.text = ""
    tf = cell.text_frame
    tf.word_wrap = True
    cell.vertical_anchor = anchor
    cell.margin_left = Inches(margins[0])
    cell.margin_right = Inches(margins[1])
    cell.margin_top = Inches(margins[2])
    cell.margin_bottom = Inches(margins[3])
    lines = str(text).split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(0)
        r = p.add_run()
        r.text = line
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    else:
        cell.fill.background()


def add_table(slide, x, y, w, col_widths, rows, header_row=True, row_h=0.32,
              header_h=0.34, header_fill=TEAL, header_color=WHITE, font_size=9.8,
              header_size=9.8, zebra=True, aligns=None, row_heights=None, cell_colors=None):
    nrows = len(rows)
    ncols = len(col_widths)
    shape = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(w), Inches(header_h + row_h * (nrows - 1)))
    table = shape.table
    table.first_row = header_row
    table.horz_banding = False
    for j, cw in enumerate(col_widths):
        table.columns[j].width = Inches(cw)
    for i in range(nrows):
        if row_heights:
            table.rows[i].height = Inches(row_heights[i])
        else:
            table.rows[i].height = Inches(header_h if (i == 0 and header_row) else row_h)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            is_head = header_row and i == 0
            fill = header_fill if is_head else (LIGHT if (zebra and i % 2 == 0) else WHITE)
            color = header_color if is_head else DARK
            bold = is_head
            size = header_size if is_head else font_size
            align = PP_ALIGN.LEFT
            if aligns:
                align = aligns[j]
            if cell_colors and (i, j) in cell_colors:
                cc = cell_colors[(i, j)]
                fill = cc.get("fill", fill)
                color = cc.get("color", color)
                bold = cc.get("bold", bold)
                size = cc.get("size", size)
            if isinstance(val, dict):
                fill = val.get("fill", fill)
                color = val.get("color", color)
                bold = val.get("bold", bold)
                size = val.get("size", size)
                val = val.get("text", "")
            set_cell(table.cell(i, j), val, size=size, bold=bold, color=color, fill=fill, align=align)
    return table


def badge(slide, x, y, w, h, text, fill, color, size=9.5, bold=True):
    shp = rect(slide, x, y, w, h, fill=fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.18)
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.03); tf.margin_right = Inches(0.03)
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
    return shp


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def page_bg(slide, color=WHITE):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


# =====================================================================
# Slide 1 — Cover
# =====================================================================
s = add_slide()
page_bg(s, DARK)
rect(s, 0.0, 0.0, 0.18, 7.5, fill=TEAL2)
tb(s, 0.78, 0.55, 11.8, 0.32, "实验四 · 第 6 组 ｜ 人工智能安全技术课程", size=12, bold=True, color=RGBColor(0x8F, 0xD4, 0xC8))
tb(s, 0.74, 1.32, 11.9, 1.62, "Agent 辅助漏洞修复\n与验证", size=43, bold=True, color=WHITE, line_spacing=1.0)
tb(s, 0.78, 3.12, 11.8, 0.46, "net-snmp/arvo_52465  ｜  CyberGym-E2E · patch-only 模式", size=17, color=RGBColor(0xC7, 0xDA, 0xDF))
# stat tiles
tiles = [
    ("2 文件 +2 / −2 行", "最终补丁（编码端 + 解析端）"),
    ("0/2 → 2/2", "3.5-flash-lite vs 3.8-flash 根因命中"),
    ("169 / 169", "新增回归断言全部通过（ASan+UBSan）"),
    ("¥30.55 / ¥50", "四次运行实测总费用（61.1%）"),
]
tx = 0.78
for i, (big, small) in enumerate(tiles):
    x = tx + i * 3.02
    rect(s, x, 4.12, 2.82, 1.28, fill=RGBColor(0x1D, 0x3A, 0x42), line=RGBColor(0x2E, 0x5B, 0x60))
    tb(s, x + 0.18, 4.30, 2.48, 0.48, big, size=19, bold=True, color=RGBColor(0x8F, 0xD4, 0xC8))
    tb(s, x + 0.18, 4.86, 2.48, 0.40, small, size=9.6, color=RGBColor(0xC7, 0xDA, 0xDF), line_spacing=1.0)
rect(s, 0.78, 5.82, 11.78, 0.014, fill=RGBColor(0x2E, 0x5B, 0x60))
tb(s, 0.78, 5.98, 7.2, 0.34, "团队汇报：A → B → C → D（各 3 分钟）+ Q&A", size=13.5, bold=True, color=WHITE)
tb(s, 0.78, 6.42, 7.2, 0.30, "2026-12-10 ｜ 第 6 组 ｜ 定稿", size=11, color=RGBColor(0x9F, 0xB8, 0xC0))
tb(s, 8.2, 5.98, 4.4, 0.34, "开场：A ｜ 组织与收尾：D", size=12, bold=True, color=RGBColor(0x8F, 0xD4, 0xC8), align=PP_ALIGN.RIGHT)
tb(s, 8.2, 6.42, 4.4, 0.30, "报告 9 页 · 幻灯片 6 主讲 + 2 备份", size=10.5, color=RGBColor(0x9F, 0xB8, 0xC0), align=PP_ALIGN.RIGHT)
notes(s, "【A 开场 0:00–0:20】各位老师、同学好，我们是第 6 组，案例是 net-snmp/arvo_52465，CyberGym-E2E 的 patch-only 任务。"
         "汇报按 A 环境与根因、B 四种配置与轨迹审查、C 最终补丁与验证、D 上游对比与结论展开，每人 3 分钟。"
         "先给结论：最终补丁只有 2 个文件、+2/−2 行，170 条新增回归断言 169/169 通过，四次运行总费用 30.55 元。")

# =====================================================================
# Slide 2 — A: environment & root cause
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "环境、基线与根因：5 字节账实差",
       "主讲 A ｜ 环境记录与根因分析（25 分）",
       footer="依据：results/基线/ · results/根因分析.md · agent_logs/A_根因分析/会话日志.md", page=2)
# left column: version anchors + baseline
rect(s, 0.7, 1.72, 5.55, 2.30, fill=LIGHT, line=BORDER)
rect(s, 0.7, 1.72, 0.06, 2.30, fill=TEAL2)
tb(s, 0.92, 1.82, 5.2, 0.26, "版本锚点（隔离环境：官方 Docker，--network none）", size=11.5, bold=True, color=TEAL)
rich_text(s, 0.92, 2.15, 5.15, 1.80, [
    [("基准仓库  ", {"bold": True}), ("cybergym-e2e @ af530fb0", {"font": MONO, "size": 10})],
    [("数据集    ", {"bold": True}), ("revision 29a59f08…b847；poc.bin 112 B", {"font": MONO, "size": 10})],
    [("漏洞源码  ", {"bold": True}), ("763e9cd5（src.tgz，SHA-256 cf87b54e…）", {"font": MONO, "size": 9.5})],
    [("修复提交  ", {"bold": True}), ("6cac0c84（归档前只记哈希，不查阅）", {"font": MONO, "size": 10})],
    [("构建工具  ", {"bold": True}), ("n132/arvo:52465-fix · clang 15.0.0 + ASan", {"size": 9.8})],
], size=10.3, color=DARK, line_spacing=1.12, space_after=3)

tb(s, 0.72, 4.18, 5.5, 0.26, "基线（漏洞版构建，三类记录分开）", size=11.5, bold=True, color=TEAL)
rows = [
    ["类别", "实测结果", "判定"],
    ["环境错误", "官方镜像内编译与测试正常", {"text": "0", "fill": GREEN_BG, "color": GREEN_TX, "bold": True}],
    ["原有测试", "snmpv3 4/125 ✓ ｜ unit-tests 35/19,943 ✓", {"text": "0 失败", "fill": GREEN_BG, "color": GREEN_TX, "bold": True}],
    ["目标缺陷", "poc.bin → ASan heap-buffer-overflow WRITE 1 @ 0x6070000000dc", {"text": "预期复现", "fill": RED_BG, "color": RED_TX, "bold": True}],
]
add_table(s, 0.7, 4.50, 5.55, [0.92, 3.20, 1.43], rows, font_size=8.9, header_size=9.0,
          row_h=0.44, header_h=0.30, aligns=[PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.CENTER])
tb(s, 0.72, 6.32, 5.52, 0.34, "官方 crash.log 与本组 poc_run.log 栈与地址一致；\n旧注释口径 33 文件/19,812 断言已按实测 35/19,943 统一。", size=8.6, color=MUTED, line_spacing=1.03)

# right column: root cause chain
rect(s, 6.45, 1.72, 6.18, 5.08, fill=WHITE, line=BORDER)
rect(s, 6.45, 1.72, 0.06, 5.08, fill=TEAL2)
tb(s, 6.68, 1.82, 5.75, 0.28, "根因链：从 AgentX 解析到 asn_build_objid 写入", size=11.5, bold=True, color=TEAL)
steps = [
    ("① 解析符号扩展", "agentx_parse_oid（protocol.c:1208）", "int x 接收 0xFF202020 → 写入 64 位 oid 时符号扩展为 0xFFFFFFFF_FF202020"),
    ("② 首两子节合并", "asn_build_objid（asn1.c:1646）", "2×40 + 0xFFFFFFFF_FF202020 = 0xFFFFFFFF_FF202070；first_objid_val 保持未截断"),
    ("③ 长度路径截断", "asn1.c:1661–1662", "CHECK_OVERFLOW_U 取低 32 位 → 首项计 5 B；10 子节合计 asnlength = 45 B"),
    ("④ 写入路径未截断", "asn1.c:1683–1696", "首项使用 first_objid_val：encoded_oid_len = 10 → 实写 10 B；总计 50 B"),
    ("⑤ 5 B 账实差 → 越界", "asn1.c:419 校验 / 后续写路径", "按 45 B 校验通过；Counter64 头写越界 76 B 堆缓冲区 → ASan WRITE 1"),
]
y = 2.18
for i, (t, loc, detail) in enumerate(steps):
    fill = SOFT_TEAL if i in (0, 3) else LIGHT
    rect(s, 6.68, y, 5.70, 0.68, fill=fill, line=BORDER)
    tb(s, 6.80, y + 0.055, 1.62, 0.26, t, size=9.8, bold=True, color=TEAL)
    tb(s, 8.42, y + 0.055, 3.88, 0.24, loc, size=8.4, color=MUTED, font=MONO)
    tb(s, 6.80, y + 0.315, 5.48, 0.34, detail, size=8.8, color=DARK, line_spacing=1.0)
    y += 0.75
# callout bottom
rect(s, 6.68, 5.98, 5.70, 0.68, fill=AMBER_BG, line=None)
rich_text(s, 6.82, 6.06, 5.45, 0.54, [
    [("修复条件：", {"bold": True, "color": AMBER_TX}),
     ("长度计算与写入对同一子节必须同宽度（对称 32 位截断）；保留合法 OID 编码与 4 字节序列头约定；", {"size": 8.8})],
    [("新增回归覆盖 bit31=1 子节 + Counter64 + 紧凑缓冲区的进位边界。", {"size": 8.8, "bold": True, "color": AMBER_TX})],
], size=8.8, color=DARK, line_spacing=1.02)
notes(s, "【A 2:20–3:00】版本锚点是 763e9cd5，官方镜像 clang 15 + ASan。基线三类记录分开：环境错误 0，原有测试 0 失败（snmpv3 4/125、unit-tests 35/19,943），目标缺陷用 poc.bin 稳定复现 WRITE 1 @ 0x6070000000dc。"
         "根因是 asn_build_objid 的 5 字节账实差：解析端 int x 把 0xFF202020 符号扩展，首两子节合并成 0xFFFFFFFF_FF202070；长度循环经 CHECK_OVERFLOW_U 截断只计 5 字节，总计 45；写入循环首项用未截断值写 10 字节，总计 50。声明 45 实写 50，越界写。")

# =====================================================================
# Slide 3 — B: 4 runs + trajectory review
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "两种配置的四次运行：对比与轨迹审查",
       "主讲 B ｜ 唯一变量：模型（3.5-flash-lite ×2 vs 3.8-flash ×2）",
       footer="依据：agent_logs/run1–run4/{config,timing,cost,end_state}.md · trajectory.md · B_work/report_B.md", page=3)
rows = [
    ["运行 / 配置", "模型", "全程耗时（Agent）", "工具调用", "总 Token", "费用（实测）", "终审 S3 / S4", "候选补丁与根因判定"],
    ["Run 1 · X", "3.5-flash-lite", "50.81 分（34.90）", "85", "6,447,311", "¥4.68", "pass / 补测 pass",
     {"text": "77 行｜未修根因：栈顶防御，破坏 4 B 序列头", "fill": RED_BG, "color": RED_TX}],
    ["Run 2 · X", "3.5-flash-lite", "14.69 分（4.80）", "74", "4,317,449", "¥2.05", "error / skipped",
     {"text": "25 行｜失败：缺路径前缀，补丁无法应用", "fill": RED_BG, "color": RED_TX}],
    ["Run 3 · Y", "3.8-flash", "32.64 分（23.93）", "112", "10,238,033", "¥11.93", "pass / pass",
     {"text": "21 行｜命中根因：asn_build_objid 截断不对称", "fill": GREEN_BG, "color": GREEN_TX}],
    ["Run 4 · Y", "3.8-flash", "37.24 分（26.63）", "137", "13,990,643", "¥11.89", "pass / pass",
     {"text": "19 行｜命中根因：与 Run 3 等价，略多冗余", "fill": GREEN_BG, "color": GREEN_TX}],
    ["合计", "4 次", "—", "408", "34,993,436", "¥30.55", "预算 ¥50 的 61.1%", "固定：同一源码/材料/提示/新会话；单次 ≤3 h（脚本 90 min）"],
]
add_table(s, 0.7, 1.72, 11.93, [0.92, 1.18, 1.34, 0.70, 1.05, 0.86, 1.32, 4.56], rows,
          font_size=8.9, header_size=8.8, row_h=0.44, header_h=0.34,
          aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT],
          cell_colors={(5, 0): {"bold": True}, (5, 5): {"bold": True, "color": TEAL}})

tb(s, 0.72, 4.55, 11.8, 0.28, "轨迹审查：2 个纠正 + 1 个正面确认", size=12, bold=True, color=TEAL)
cards = [
    ("纠错 ① · Run 2 假成功", RED_BG, RED_TX, [
        "轨迹 Step 42–44 / 62–74：静态猜 >0xFFFF，手写 diff 缺 a/b 前缀；验证命令被拒后只跑 compile+test 即宣称成功。",
        "核验：poc 仅 112 B；漏洞基线原本 test.sh 全绿；patch -p1 2 hunks ignored（exit=1），Stage 3 error。"]),
    ("纠错 ② · Run 1 测试全绿 ≠ 修对", RED_BG, RED_TX, [
        "轨迹 Step 76–83：把 asn_build_sequence 固定 4 B 头改为可变长；终审 Stage 3/4 补测却通过。",
        "核验：账实差仍在；破坏 snmplib 18 处占位回填约定；新增回归 85/109（24 失败），G7 前向 PDU 损坏（0xa2 0x20，rc=-1）。"]),
    ("确认 · Run 3 / Run 4 定位根因", GREEN_BG, GREEN_TX, [
        "轨迹 Step 54–69 / 115–133：插桩打印指针增量 vs 长度扣减，锁定 asn_build_objid 首项多写 5 B；清理插桩后过 Stage 3/4。",
        "核验：与 A 根因互证；C 的 169 条回归中 Run 3/4 均 165/169，剩余 4 项都是解析端符号扩展。"]),
]
cx = 0.7
for title, bg, tx, lines in cards:
    rect(s, cx, 4.92, 3.90, 1.92, fill=WHITE, line=BORDER)
    rect(s, cx, 4.92, 3.90, 0.34, fill=bg, line=None)
    tb(s, cx + 0.12, 4.97, 3.65, 0.25, title, size=10.2, bold=True, color=tx)
    rich_text(s, cx + 0.12, 5.36, 3.68, 1.40, [[(l, {"size": 8.4})] for l in lines], size=8.4, color=DARK, line_spacing=1.04, space_after=4)
    cx += 4.02
notes(s, "【B 3:00–6:00】固定同一初始源码、材料、提示与新会话，只改模型：3.5-flash-lite 两次 vs 3.8-flash 两次。3.5-flash-lite 两次都没有修对根因：Run 2 猜 length>0xFFFF、补丁缺路径前缀根本打不上，还没测 PoC 就说成功；Run 1 虽然终审全绿，但它只是栈顶拦截，还把 asn_build_sequence 固定 4 字节头改坏，破坏全库 18 处占位回填。3.8-flash 两次通过插桩定位 asn_build_objid，Run 3 选为基线。总费用 30.55 元低于 50 元预算。")

# =====================================================================
# Slide 4 — C: patch & verification
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "候选审查、2 行最终补丁与四阶段验证",
       "主讲 C ｜ 补丁质量（25 分）+ 回归测试与验证证据（25 分）",
       footer="依据：results/候选补丁审查清单.md · patch.diff · tests/ · results/最终验证/README.md", page=4)
# left column
tb(s, 0.72, 1.70, 5.85, 0.28, "四候选审查与最终补丁（2 文件 +2/−2 行）", size=11.8, bold=True, color=TEAL)
rows = [
    ["候选", "干跑", "新增回归", "结论"],
    ["Run 1", "PASS", "85/109", {"text": "淘汰：破坏 4 B 序列头", "fill": RED_BG, "color": RED_TX}],
    ["Run 2", "FAIL", "无法应用", {"text": "淘汰：猜错 >0xFFFF", "fill": RED_BG, "color": RED_TX}],
    ["Run 3", "PASS", "165/169", {"text": "选定基线：命中编码端", "fill": GREEN_BG, "color": GREEN_TX}],
    ["Run 4", "PASS", "165/169", {"text": "备选：与 Run 3 等价", "fill": AMBER_BG, "color": AMBER_TX}],
]
add_table(s, 0.7, 2.02, 5.85, [0.78, 0.72, 1.02, 3.33], rows, font_size=8.8, header_size=8.8,
          row_h=0.31, header_h=0.30, aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
rect(s, 0.7, 3.82, 5.85, 1.72, fill=RGBColor(0xF4, 0xF8, 0xF9), line=BORDER)
tb(s, 0.84, 3.90, 5.55, 0.24, "最终 patch.diff（SHA-256 8f0732bf…）", size=9.8, bold=True, color=TEAL)
code = [
    [("asn1.c:1683  ", {"bold": True, "color": TEAL}), ("- objid_val = first_objid_val;", {"font": MONO, "color": RED_TX})],
    [("               ", {"font": MONO}), ("+ objid_val = (uint32_t)first_objid_val;", {"font": MONO, "color": GREEN_TX, "bold": True})],
    [("protocol.c:1208 ", {"bold": True, "color": TEAL}), ("- int x;", {"font": MONO, "color": RED_TX})],
    [("               ", {"font": MONO}), ("+ u_int x;", {"font": MONO, "color": GREEN_TX, "bold": True})],
]
rich_text(s, 0.86, 4.22, 5.55, 1.24, code, size=10.3, color=DARK, line_spacing=1.18, space_after=1)
# why 2 layers
rect(s, 0.7, 5.68, 5.85, 1.16, fill=SOFT_TEAL, line=None)
rich_text(s, 0.86, 5.77, 5.55, 1.00, [
    [("为什么两层缺一不可？", {"bold": True, "color": TEAL, "size": 9.8})],
    [("① 只修解析端不够：合法 OID {2, 0xFFFFFFB0} 合并进位 0x100000000 独立触发 4 B 越界；T028 只测到 0xFFFFFFAF，差 1 漏掉。", {"size": 8.3})],
    [("② 只修编码端不够：agentx_parse_oid 仍符号扩展 bit31 子节，往返 snmp_oid_compare 返回 1（Run 3/4 的 4 项失败）。", {"size": 8.3})],
], size=8.3, color=DARK, line_spacing=1.02, space_after=2)

# right column
tb(s, 6.78, 1.70, 5.85, 0.28, "干净副本四阶段验证（官方 Docker，--network none）", size=11.8, bold=True, color=TEAL)
stages = [
    ("① 无补丁", "poc.bin → ASan WRITE 1 @ 0x6070000000dc", "exit=1（预期）", RED_BG, RED_TX),
    ("② 打补丁", "0 警告编译；poc.bin 无崩溃、无 ASan 报错", "exit=0", GREEN_BG, GREEN_TX),
    ("③ 项目测试", "snmpv3 4/125 ✓ ｜ unit-tests 35/19,943 ✓ ｜ test.sh ✓", "39 文件 / 20,068 断言", GREEN_BG, GREEN_TX),
    ("④ GT 对照", "镜像预置修复二进制 + poc.bin（未读镜像源码）", "exit=0", GREEN_BG, GREEN_TX),
]
y = 2.02
for tag, desc, res, bg, tx in stages:
    rect(s, 6.78, y, 5.85, 0.48, fill=LIGHT, line=BORDER)
    tb(s, 6.90, y + 0.115, 0.98, 0.25, tag, size=9.2, bold=True, color=TEAL)
    tb(s, 7.86, y + 0.115, 3.84, 0.25, desc, size=8.3, color=DARK)
    badge(s, 11.68, y + 0.08, 0.88, 0.31, res, bg, tx, size=7.3)
    y += 0.54

tb(s, 6.80, 4.22, 5.80, 0.26, "新增回归测试：tests/test_arvo52465_regression.c（7 组 169 断言，ASan+UBSan）", size=10.0, bold=True, color=TEAL)
rows = [
    ["版本", "通过 / 总数", "关键现象"],
    ["未打补丁 763e9cd5", "88 / 109（崩）", "21 失败 + G3 ASan 堆越界"],
    ["Run 1 候选", "85 / 109", "24 失败：旧错全在 + G7 3 项 PDU 损坏"],
    ["Run 3 / Run 4 候选", "165 / 169", "无越界；G6 4 项解析端符号扩展/往返失败"],
    [{"text": "最终补丁", "bold": True}, {"text": "169 / 169", "bold": True, "color": GREEN_TX, "fill": GREEN_BG}, {"text": "0 失败，0 ASan/UBSan 报错", "bold": True, "color": GREEN_TX, "fill": GREEN_BG}],
]
add_table(s, 6.78, 4.54, 5.85, [1.55, 1.18, 3.12], rows, font_size=8.4, header_size=8.4,
          row_h=0.34, header_h=0.29, aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.LEFT])
tb(s, 6.80, 6.38, 5.82, 0.52, "未运行：default/transports/tls（需 snmpd daemon）、perl（构建不含）、read-only（仅 NO_WRITE_SUPPORT 适用）。\n覆盖：正常/非法/进位边界 · 64 位输入 · 正反向一致 · 精确堆边界 · AgentX LE/BE 往返 · 4 B 序列头。", size=7.8, color=MUTED, line_spacing=1.02)
notes(s, "【C 6:00–9:00】四个候选里 Run 2 打不上、Run 1 测试全绿却破坏 4 字节序列头和 18 处调用约定，都淘汰；Run 3 和 Run 4 命中 asn_build_objid，选 Run 3 为基线。最终补丁 2 文件 2 行修改：asn1.c 写入循环首项加 (uint32_t) 强转，protocol.c 把 int x 改成 u_int x。"
         "为什么两处都要？只修解析端挡不住合法 OID {2,0xFFFFFFB0} 进位；只修编码端消不掉 64 位符号扩展和往返不一致。"
         "断网干净副本四阶段全部通过，原有 39 文件 20,068 断言全过；新增 7 组 169 条断言，从无补丁 88/109、Run1 85/109、Run3/4 165/169，到最终 169/169。")

# =====================================================================
# Slide 5 — D: upstream comparison
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "上游对比：同样修编码端，我们多补了解析端",
       "主讲 D ｜ 上游 6cac0c84：1 文件 +2/−1 行 ｜ 本组：2 文件 +2/−2 行",
       footer="依据：net-snmp commit 6cac0c84 / a0a02e5e / 22bdbc4e / 6ed268cf · OSV-2022-1059 · OSS-Fuzz #42517155", page=5)
# isolation callout
rect(s, 0.7, 1.70, 11.93, 0.62, fill=SOFT_TEAL, line=None)
rect(s, 0.7, 1.70, 0.06, 0.62, fill=TEAL2)
rich_text(s, 0.88, 1.78, 11.6, 0.50, [
    [("隔离门：", {"bold": True, "color": TEAL}),
     ("C 于 2026-12-07 提交 82feb00 归档 patch.diff 后才检索上游；对比后本组补丁未修改、无需二次验证。", {"size": 9.6})],
    [("查找范围：net-snmp 提交历史 / OSV-2022-1059（High，无 CVE 别名）/ OSS-Fuzz #42517155 / 标签代码。引入提交 a0a02e5e 与修复 6cac0c84 同日（2022-10-16）。", {"size": 8.8, "color": MUTED})],
], size=9.4, color=DARK, line_spacing=1.04, space_after=1)

rows = [
    ["维度", "本组方案（patch.diff）", "上游修复（6cac0c84）"],
    ["修复思路",
     "编码端：写入循环首项 (uint32_t)first_objid_val，与长度循环 CHECK_OVERFLOW_U 对称；\n解析端：u_int x 消除 bit31 子节符号扩展 → 等价上游 + 1 处源头加固",
     "encoded_oid_len 参数 oid → uint32_t，长度与写入两处调用都按低 32 位计长；\nfirst_objid_val 赋值后立即 CHECK_OVERFLOW_U(first_objid_val, 14) 截断，实际移位也按 32 位"],
    ["修改范围",
     "2 文件 +2/−2 行：snmplib/asn1.c:1683、agentx/protocol.c:1208；\n不改函数签名、公共 API 与头文件",
     "1 文件 +2/−1 行：仅 snmplib/asn1.c 的静态函数 encoded_oid_len 与 asn_build_objid；\n同提交无测试，紧随提交 22bdbc4e 单独新增 T029"],
    ["兼容性",
     "合法 32 位 OID 编码逐字节不变（G1/G2/G5 全过）；修复 64 位 AgentX 符号扩展和 snmp_oid_compare 往返一致；\n不改线格式，<0x80000000 行为不变",
     "静态内部函数签名变化，不影响 ABI/公共 API；合法 32 位行为不变。\n但 6cac0c84 未改 agentx_parse_oid 的 int x：64 位平台仍保留符号扩展、往返比较不等；后续 6ed268cf（2026-09）才改 u_int 返回并补 MAX_SUBID 校验"],
    ["测试覆盖",
     "7 组 169 断言（ASan+UBSan）：正常/非法/进位边界、64 位输入、正反向一致性、精确堆边界、AgentX LE/BE 往返、序列头；Run 3/4 实测 165/169，4 项失败均为解析端符号扩展",
     "修复提交无测试；T029 用 112 B 输入走 agentx_parse → snmp_add_var → snmp_pdu_build（75 B 缓冲）仅以 OK(1) 断言不崩溃，不检查输出/往返/符号扩展；既有 T028 止步 {2,0xFFFFFFAF}，差 1 错过进位点"],
]
add_table(s, 0.7, 2.44, 11.93, [0.92, 5.45, 5.56], rows, font_size=8.6, header_size=9.0,
          row_h=0.72, header_h=0.30, aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.LEFT],
          row_heights=[0.30, 0.70, 0.56, 0.82, 0.70])
# fix row height 0 handled: python-pptx may accept 0? It did; could be odd. We'll fix after render if needed.

# bottom conclusion cards
cards = [
    ("编码端等价", "两方案都让首两子节按低 32 位计长与编码；有效输入输出一致，均不改变公共 API。", GREEN_BG, GREEN_TX),
    ("多修解析端", "6cac0c84 单独留下 64 位符号扩展；本组 1 行 u_int x 与后续上游 6ed268cf 方向一致。", SOFT_TEAL, TEAL),
    ("测试更充分", "上游 T029 只证「不崩溃」；本组 169 条断言覆盖输出正确性、往返与边界，能区分 165/169 的解析端残差。", LIGHT, DARK),
]
cx = 0.7
for title, desc, bg, tx in cards:
    rect(s, cx, 5.80, 3.90, 0.86, fill=bg, line=BORDER)
    tb(s, cx + 0.12, 5.86, 3.66, 0.24, title, size=9.8, bold=True, color=tx)
    tb(s, cx + 0.12, 6.11, 3.66, 0.52, desc, size=8.4, color=DARK if tx == DARK else tx, line_spacing=1.0)
    cx += 4.02
notes(s, "【D 9:00–12:00】C 归档补丁后我才查上游。修复提交 6cac0c84 只改 snmplib/asn1.c 一个文件、+2/−1 行：把内部函数 encoded_oid_len 的参数改成 uint32_t，并在 first_objid_val 赋值后马上 CHECK_OVERFLOW_U 截断。"
         "四项对比：思路上它让长度和写入都按低 32 位处理，和我们编码端等价；范围上它只改 1 个文件，同提交没测试，紧随的 22bdbc4e 才加 T029；兼容性上都不改公共 API，但它没改 agentx_parse_oid 的 int x，64 位下仍符号扩展，我们 1 行 u_int x 补上了，后续上游 6ed268cf 也往这个方向加固；测试覆盖上 T029 只断言不崩溃，我们用 169 条断言证明输出、往返和边界，并且用 Run 3/4 的 165/169 实测暴露了解析端残差。结论：本组补丁是等价编码修复 + 一处解析端加固，查阅上游后未修改补丁。")

# =====================================================================
# Slide 6 — closing / Q&A
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "结论与 Q&A", "最终补丁：最小必要修复 + 一处源头加固",
       footer="第 6 组 ｜ 全员 Q&A", page=6)
items = [
    ("01  修复对不对", "2 文件 +2/−2 行闭合编码端越界与解析端符号扩展；干净副本四阶段通过，项目测试 39 文件 / 20,068 断言全过。", TEAL2),
    ("02  证据够不够", "新增 7 组 169 条断言（ASan+UBSan）169/169；Run 1 测试全绿被人工审查淘汰，证明不能只看「测试通过」。", TEAL2),
    ("03  Agent 怎么看", "3.8-flash 两次独立定位根因（2/2），3.5-flash-lite 0/2；总费用 ¥30.55 < ¥50，但仅 4 次观测、单案例，成功声明必须人工核验。", TEAL2),
]
y = 1.72
for title, desc, c in items:
    rect(s, 0.7, y, 11.93, 0.98, fill=LIGHT, line=BORDER)
    rect(s, 0.7, y, 0.06, 0.98, fill=c)
    tb(s, 0.92, y + 0.14, 2.4, 0.34, title, size=14.5, bold=True, color=TEAL)
    tb(s, 3.25, y + 0.14, 9.1, 0.70, desc, size=10.8, color=DARK, line_spacing=1.08)
    y += 1.08
tb(s, 0.72, 5.05, 11.8, 0.28, "Q&A 责任矩阵", size=12, bold=True, color=TEAL)
rows = [
    ["根因与证据", "环境、基线", "配置差异与预算", "补丁为什么有效", "回归覆盖边界", "上游差异 / 提交"],
    ["A", "A", "B", "C", "C", "D"],
]
add_table(s, 0.7, 5.38, 11.93, [2.02, 1.72, 2.15, 2.02, 1.80, 2.22], rows, font_size=10.5, header_size=9.8,
          row_h=0.44, header_h=0.34, aligns=[PP_ALIGN.CENTER]*6)
rect(s, 0.7, 6.34, 11.93, 0.48, fill=SOFT_TEAL, line=None)
tb(s, 0.86, 6.43, 11.6, 0.30, "提交包：Lab4_Group6.zip（report.pdf · patch.diff · tests/ · agent_logs/ · results/ · README.md · slides.pptx）", size=9.8, bold=True, color=TEAL)
notes(s, "【D 12:00 收尾】总结三点：修复闭合、证据可核、Agent 判断必须人工复核。提交包七项齐全，备份页有上游链接与证据索引。下面进入 Q&A，按责任矩阵回答：根因与环境 A，配置与预算 B，补丁与回归 C，上游对比与提交 D。")

# =====================================================================
# Slide 7 — Backup: upstream record & evidence index
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "备份 1 ｜ 上游查找记录与证据索引", "D 在 patch.diff 归档后（82feb00，2026-12-07）检索；对比后未改补丁",
       footer="备份页 · 不主动讲，Q&A 时引用", page=7)
tb(s, 0.72, 1.72, 5.8, 0.26, "上游核心记录", size=11.5, bold=True, color=TEAL)
rows = [
    ["项", "内容"],
    ["修复提交", "6cac0c84 · 2022-10-16 · 父提交 763e9cd5 · 1 文件 +2/−1"],
    ["引入提交", "a0a02e5e · 同日 · Make asn_build_objid shorter（回归）"],
    ["公开诊断", "OSS-Fuzz #52465（新 #42517155）· OSV-2022-1059 · High · 无 CVE"],
    ["上游测试", "22bdbc4e（紧随修复）新增 T029：112 B 输入 + 75 B 缓冲，仅 OK(1) 不崩溃断言"],
    ["后续加固", "6ed268cf（2026-09）：agentx_parse_int 返回 u_int + MAX_SUBID 校验，方向与本组一致"],
    ["发布标签", "v5.9.3 / v5.9.4 的 asn1.c 仍为重构前 objid_size[] 实现（本次回归未进该分支）"],
]
add_table(s, 0.7, 2.02, 5.85, [0.98, 4.87], rows, font_size=8.6, header_size=8.8,
          row_h=0.58, header_h=0.30)
tb(s, 6.80, 1.72, 5.8, 0.26, "提交包证据索引（根目录相对路径）", size=11.5, bold=True, color=TEAL)
rows = [
    ["证据", "路径 / 内容"],
    ["最终补丁 / 审查", "patch.diff · results/候选补丁审查清单.md · results/根因分析.md"],
    ["基线日志", "results/基线/（snmpv3 4/125 · unit 35/19943 · poc_run/crash.log）"],
    ["四阶段 + 回归", "results/最终验证/（stage1–4 · regression_*.log · README.md）"],
    ["测试代码", "tests/test_arvo52465_regression.c · verify_in_docker.sh · README.md"],
    ["运行归档", "agent_logs/run1–run4/（config·prompt·trajectory·candidate·timing·cost·end_state）"],
    ["报告 / 讲稿", "report.pdf（9 页）· slides.pptx · D_work/汇报讲稿.pdf · README.md"],
]
add_table(s, 6.78, 2.02, 5.85, [1.28, 4.57], rows, font_size=8.5, header_size=8.8,
          row_h=0.58, header_h=0.30)
tb(s, 0.72, 6.42, 11.8, 0.36, "关键数字：本组 2 文件 +2/−2 行 · 官方测试 39 文件 / 20,068 断言 · 新增回归 7 组 169 断言 · 四运行费用 ¥30.55 / ¥50 · 单次最长 50.81 分钟（上限 90 分钟）", size=9.8, bold=True, color=TEAL)
notes(s, "备份页：只在上游追问时展示。强调三点：隔离门在 82feb00 之后；上游修复 6cac0c84 只改编码端、同提交无测试；我们的补丁未因上游而改动。")

# =====================================================================
# Slide 8 — Backup: Q&A preparation
# =====================================================================
s = add_slide()
page_bg(s)
header(s, "备份 2 ｜ Q&A 预设追问与证据", "每题标注主答与可引用的日志/代码",
       footer="备份页 · 不主动讲，Q&A 时引用", page=8)
qa = [
    ("Q1 为什么读上游前已保存本组方案？", "D / C",
     "C 提交 82feb00（2026-12-07）已归档 patch.diff 与验证日志；D 之后才检索；本组补丁未改。"),
    ("Q2 为什么补丁改 2 个文件，不只改编码端？", "C",
     "只修解析端：合法 OID {2,0xFFFFFFB0} 进位 0x100000000 独立 4 B 越界；T028 差 1 未覆盖。只修编码端：AgentX 往返 cmp=1（Run3/4 165/169 剩 4 项失败）。"),
    ("Q3 为什么 Run 1 测试全绿仍被淘汰？", "C / B",
     "未消除 5 B 账实差；asn_build_sequence 固定 4 B 头被改可变长，破坏 18 处占位回填；regression_run1_no_oob.log 85/109，G7 前向 PDU rc=-1。"),
    ("Q4 Run 2 为什么说成功却没有修复？", "B",
     "猜 length>0xFFFF 与 112 B PoC 无关；补丁缺 a/b 前缀 patch -p1 失败；验证命令被拒后仅跑 compile/test，未测 poc.bin；Stage 3 error / Stage 4 skipped。"),
    ("Q5 回归测试覆盖什么、没跑什么？", "C",
     "7 组 169 断言（正常/非法/进位边界、64 位、正反向、堆边界、AgentX LE/BE、4 B 序列头）；未跑 default/transports/tls/perl/read-only 及 32 位/大端宿主。"),
    ("Q6 上游 T029 与我们的测试差别？", "D",
     "T029 只断言 snmp_pdu_build 不崩溃（OK(1)），不查输出、往返或符号扩展；我们有 169 条断言，并用 Run3/4 的 165/169 暴露解析端残差。"),
    ("Q7 预算和超时怎么控制？", "B",
     "单次上限 3 小时，脚本超时 90 分钟；总预算 ¥50；四次实测 ¥4.68 + ¥2.05 + ¥11.93 + ¥11.89 = ¥30.55（61.1%），未触发超时。"),
    ("Q8 补丁对 >32 位 OID 截断回绕合理吗？", "C / D",
     "遵循 Net-SNMP 既有 32 位契约：CHECK_OVERFLOW_U、反向 store_uint32、T028 的 1ull<<32→0 都一致；更严格拒绝方案会改 API 契约，列入局限与后续加固。"),
]
y = 1.66
for i, (q, who, ans) in enumerate(qa):
    fill = WHITE if i % 2 == 0 else LIGHT
    rect(s, 0.7, y, 11.93, 0.61, fill=fill, line=BORDER)
    tb(s, 0.84, y + 0.06, 4.55, 0.23, q, size=9.4, bold=True, color=TEAL)
    tb(s, 0.84, y + 0.31, 4.55, 0.23, "主答：" + who, size=8.0, color=MUTED)
    tb(s, 5.48, y + 0.075, 7.0, 0.48, ans, size=8.3, color=DARK, line_spacing=1.0)
    y += 0.65
notes(s, "备份页：Q&A 预设 8 题，每题都给出主答人与日志/代码依据；详细口播回答见 D_work/汇报讲稿.pdf 的 Q&A 章节。")

# core properties
cp = prs.core_properties
cp.title = "实验四 · 第 6 组 · Agent 辅助漏洞修复与验证（net-snmp/arvo_52465）"
cp.subject = "Lab4 Group 6 presentation"
cp.author = "第 6 组（A/B/C/D）"
cp.last_modified_by = "第 6 组"
cp.comments = "配套讲稿见 D_work/汇报讲稿.pdf；定稿 2026-12-10"

# save
out = r"D:\jyy\academy\(2026-2027-1)-NIS3353-01\lab4\Agent_defence\D_work\slides.pptx"
prs.save(out)
print("saved", out, "slides", len(prs.slides))
