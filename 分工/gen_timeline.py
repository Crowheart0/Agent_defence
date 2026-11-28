# -*- coding: utf-8 -*-
"""Lab4 第 6 组 分工时间线甘特图"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib import font_manager
from datetime import date, timedelta
import numpy as np

# ---- CJK font ----
for f in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc"]:
    font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False

D0 = date(2026, 11, 28)
d = lambda n: D0 + timedelta(days=n)

# ---- lanes (bottom -> top) ----
LANES = ["A 环境·根因", "B 运行·对比", "C 补丁·回归", "D 上游·提交", "全组·异步节点"]
COLORS = {
    "A": "#2e86c1", "B": "#27ae60", "C": "#8e44ad", "D": "#e67e22", "G": "#95a5a6",
}

tasks = [
    # (lane, start, end, label, color)
    ("A", d(1), d(3), "环境搭建·基线测试", "A"),
    ("A", d(4), d(5), "根因分析", "A"),
    ("A", d(6), d(7), "报告章节（环境/根因）", "A"),
    ("A", d(10), d(10), "局限小节+异步#4", "A"),
    ("B", d(1), d(3), "配置方案·预算生效", "B"),
    ("B", d(4), d(5), "运行 1–2（配置 X）", "B"),
    ("B", d(6), d(7), "运行 3–4（配置 Y）", "B"),
    ("B", d(8), d(9), "对比表·轨迹审查", "B"),
    ("B", d(10), d(11), "PR 评审证据·修订", "B"),
    ("C", d(6), d(6), "交接", "C"),
    ("C", d(7), d(8), "候选补丁审查（PR）", "C"),
    ("C", d(9), d(10), "验证·定稿 patch.diff", "C"),
    ("C", d(11), d(11), "上游衔接·重验", "C"),
    ("D", d(1), d(5), "模板·README 骨架", "D"),
    ("D", d(10), d(11), "上游对比", "D"),
    ("D", d(12), d(12), "整合·slides", "D"),
    ("D", d(13), d(13), "检查·提交", "D"),
]
meetings = [
    ("G", d(1), "异步#1\n方案PR"),
    ("G", d(3), "预算默认值\n生效·冻结"),
    ("G", d(8), "异步#3\n补丁评审"),
    ("G", d(10), "异步#4\n定稿"),
    ("G", d(12), "各自准备\n讲解"),
]
milestones = [
    (d(3),  "M1 环境就绪"),
    (d(5),  "M2 根因定稿"),
    (d(7),  "M3 四运行完成"),
    (d(10), "M4 补丁定稿"),
    (d(11), "M5 上游对比"),
    (d(12), "M6 报告·讲解"),
    (d(13), "M7 提交"),
]

fig, ax = plt.subplots(figsize=(16.5, 7.2), dpi=150)

y_pos = {"A": 0, "B": 1, "C": 2, "D": 3, "G": 4}

for lane, s, e, label, c in tasks:
    ax.barh(y_pos[lane], (e - s).days + 0.85, left=mdates.date2num(s) - 0.45,
            height=0.52, color=COLORS[c], alpha=0.85, edgecolor="white", zorder=3)
    mid = s + (e - s) / 2
    ax.text(mid, y_pos[lane], label, ha="center", va="center",
            fontsize=9.5, color="white", zorder=4)

for lane, day, label in meetings:
    x = mdates.date2num(day)
    ax.scatter([x], [y_pos[lane] - 0.62], marker="v", s=90, color=COLORS["G"],
               zorder=5, clip_on=False)
    ax.text(day, y_pos[lane] - 0.95, label, ha="center", va="top",
            fontsize=8, color="#34495e", zorder=5, linespacing=1.1)

for day, label in milestones:
    x = mdates.date2num(day)
    ax.axvline(x, color="#c0392b", ls="--", lw=0.8, alpha=0.55, zorder=1)
    ax.text(x, len(LANES) - 0.32, label, ha="center", va="bottom",
            fontsize=8, color="#c0392b", zorder=6, fontweight="bold")

ax.set_yticks(range(len(LANES)))
ax.set_yticklabels(LANES, fontsize=11)
ax.invert_yaxis()
ax.set_ylim(len(LANES) - 0.5, -1.75)
ax.set_xlim(mdates.date2num(d(0)), mdates.date2num(d(13)) + 0.8)

ax.xaxis.set_major_locator(mdates.DayLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
ax.tick_params(axis="x", labelsize=8.5)
for label in ax.get_xticklabels():
    if label.get_text() in ("11-28", "12-01", "12-05", "12-08", "12-11"):
        label.set_fontweight("bold")

ax.grid(axis="x", color="#e3e8ec", lw=0.7, zorder=0)
for spine in ["top", "right", "left"]:
    ax.spines[spine].set_visible(False)
ax.spines["bottom"].set_color("#b0b8c0")

ax.set_title("Lab4 第 6 组 · 分工时间线（net-snmp/arvo_52465）\n"
             "D0 = 2026-11-28（周六） ｜ 提交截止 D0+13 = 2026-12-11（周五）",
             fontsize=15, pad=14, color="#14406b", fontweight="bold")

import matplotlib.patches as mpatches
handles = [mpatches.Patch(color=COLORS[k], label=n) for k, n in
           [("A", "A 环境与根因分析"), ("B", "B Agent 运行与配置对比"),
            ("C", "C 补丁定稿与回归验证"), ("D", "D 上游对比·整合·提交")]]
handles.append(mpatches.Patch(facecolor="white", edgecolor="#c0392b",
                              label="M1–M7 里程碑"))
ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, -0.13),
          ncol=5, frameon=False, fontsize=9.5)

fig.savefig(r"D:\files\hwhw\hw\hw4\Lab4_分工\img\分工时间线.png",
            bbox_inches="tight", facecolor="white")
print("saved")
