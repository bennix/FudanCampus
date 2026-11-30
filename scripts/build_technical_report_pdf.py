"""Build the formal Chinese academic Technical Report PDF with the official
Fudan University cover page (虚拟现实导引_论文封面.docx) merged as Page 1.

Typography, mathematical notation, algorithms, and citations strictly follow
GB/T 7713, GB/T 7714-2015, and 《计算机辅助设计与图形学学报》 academic conventions:
  - A4, 25 mm margins, article + xeCJK 12pt (小四号), 1.5x prose spacing
  - Chinese body: SimSun (宋体); Headings: SimHei/Bold; English/numerals: Times New Roman; Code: Consolas
  - Academic Chinese terminology throughout body prose (raw code identifiers isolated to Appendix C)
  - 14 rigorously defined numbered equations (with explicit "式中：" symbol explanations) + 2 formal Algorithm boxes
  - GB/T three-line booktabs tables (compact 1.15x internal spacing, continuation headers) + 350-DPI figures
  - Complete Appendices A (strictly Turn 01-22 verbatim queries), B (81 assets & search logs), C (4 full real functions)
  - Official cover template exported via Word COM & prepended as Page 1 via PyMuPDF

Usage:
  python scripts/build_technical_report_pdf.py
  python scripts/build_technical_report_pdf.py --name 张三 --id 2400010001 --major 计算机科学与技术
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import docx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import pymupdf
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BRAIN = Path(r"C:\Users\LUOHE\.gemini\antigravity\brain\40d25538-0827-4659-a6e3-1e30659a9909")
SCRATCH = BRAIN / "scratch"
BUILD_DIR = SCRATCH / "pdf_build"
FIG_DIR = BUILD_DIR / "figs"
SUB_DIR = ROOT / "submission"
SUB_ASSETS = SUB_DIR / "assets"

SRC_COVER = Path(r"E:\Fudan\Lessons\Term_7\VR\虚拟现实导引_论文封面.docx")
OUT_COVER_DOCX = SUB_DIR / "虚拟现实导引_论文封面.docx"
COVER_PDF = SCRATCH / "cover_page1.pdf"

METRICS_JSON = SCRATCH / "ablation_metrics.json"
TRACES_JSON = SCRATCH / "traces_extracted.json"
VR_BENCH_JSON = SCRATCH / "webvr_benchmarks.json"
ASSETS_MANIFEST_JSON = SUB_ASSETS / "manifest.json"
LOD_JSON = ROOT / "web/public/campus-lod.json"
MANIFEST_JSON = ROOT / "web/public/campus-manifest.json"

PAPER_TITLE = "基于多视角照片解构与 Kimi–Antigravity 协同代码生成的轻量化 WebVR 校园建模与交互研究"

# Crisp academic matplotlib defaults
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

sys.path.insert(0, str(ROOT / "scripts"))
import build_technical_report as btr  # noqa: E402


def load_pil_font(size: int, bold: bool = False):
    cands = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\arial.ttf"]
    )
    for c in cands:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def tex_esc(s: str) -> str:
    """Escape plain text safely for XeLaTeX prose & table cells."""
    s = str(s)
    repl = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
        ("→", r"$\rightarrow$"),
        ("➔", r"$\rightarrow$"),
        ("↔", r"$\leftrightarrow$"),
        ("≤", r"$\le$"),
        ("≥", r"$\ge$"),
        ("≠", r"$\neq$"),
        ("×", r"$\times$"),
        ("−", "-"),
        ("°", r"$^\circ$"),
        ("✓", r"$\checkmark$"),
        ("✗", r"$\times$"),
        ("∈", r"$\in$"),
    ]
    for a, b in repl:
        s = s.replace(a, b)
    return s


def tex_path_esc(p: str) -> str:
    s = tex_esc(p)
    return s.replace("/", r"/\allowbreak{}").replace(r"\_", r"\_\allowbreak{}").replace("-", r"-\allowbreak{}")


def sanitize_verb(s: str) -> str:
    """Clean verbatim text for listings (replace glyphs missing from Consolas)."""
    s = s.replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ")
    s = (
        s.replace("➔", "->")
        .replace("→", "->")
        .replace("↔", "<->")
        .replace("≤", "<=")
        .replace("≥", ">=")
        .replace("≠", "!=")
        .replace("−", "-")
        .replace("∈", " in ")
    )
    s = s.replace("\\end{lstlisting}", "\\end {lstlisting}")
    return "".join(ch for ch in s if ch == "\n" or ord(ch) >= 32)


def extract_source_lines(rel_path: str, start_line: int, end_line: int) -> str:
    """Read authentic production source lines cleanly for Appendix C."""
    lines = (ROOT / rel_path).read_text(encoding="utf-8").splitlines()
    chunk = lines[start_line - 1 : end_line]
    return sanitize_verb("\n".join(chunk))


def export_cover_if_needed(name: str = "", sid: str = "", major: str = "", force: bool = False) -> Path:
    if COVER_PDF.exists() and not (name or sid or major or force):
        return COVER_PDF
    import win32com.client

    OUT_COVER_DOCX.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC_COVER, OUT_COVER_DOCX)
    doc = docx.Document(str(OUT_COVER_DOCX))
    for p in doc.paragraphs:
        if "学生姓名：" in p.text and (name or sid or major):
            line = f"学生姓名： {name or '          '}   学号： {sid or '            '}   专业： {major or '              '}"
            if p.runs:
                p.runs[0].text = line
                for r in p.runs[1:]:
                    r.text = ""
            else:
                p.text = line
        if "论文名称：" in p.text:
            if p.runs:
                p.runs[0].text = "论文名称：" + PAPER_TITLE
                for r in p.runs[1:]:
                    r.text = ""
            else:
                p.text = "论文名称：" + PAPER_TITLE
    doc.save(str(OUT_COVER_DOCX))

    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        wdoc = word.Documents.Open(str(OUT_COVER_DOCX.resolve()), ReadOnly=True)
        wdoc.ExportAsFixedFormat(str(COVER_PDF.resolve()), 17)
        wdoc.Close(False)
    finally:
        word.Quit()
    return COVER_PDF


# ---------------------------------------------------------------------------
# Publication-Grade Academic Figures (350 DPI, Pure Academic Chinese Terms)
# ---------------------------------------------------------------------------
def gen_fig1_pipeline(out_path: Path):
    fig, ax = plt.subplots(figsize=(10.6, 3.15), dpi=350)
    ax.set_xlim(0, 106)
    ax.set_ylim(0, 34)
    ax.axis("off")

    stages = [
        (1.5, "1. 多源参考采集", "M1 公开与 14 平台社媒\nM2 结构图纸与卫星正射\nM3 9 幅实地近景特写", "#1f4e79", "#eef4fa"),
        (22.4, "2. 米制空间标定", "统一 1:1 米制世界基准\n正交轴向重映射转换\n包围盒误差 <= 1 mm", "#1d5c4b", "#edf6f3"),
        (43.3, "3. 双代理协同生成", "初版构筑：Kimi-K3.1-Pro\n精修迭代：Gemini-4-Neon\n四段式结构化提示词驱动", "#8f4f15", "#fbf4eb"),
        (64.2, "4. 四阶段冗余合并", "8,794 块 -> 8 语义节点\n3,182 -> 68 次绘制调用\n三级网格压缩分级交付", "#1d5c4b", "#edf6f3"),
        (85.1, "5. 沉浸式实时交互", "六自由度与双目立体投影\n碰撞校验抛物线空间瞬移\n56-96 FPS 实时帧率遥测", "#1f4e79", "#eef4fa"),
    ]
    bw, bh, by = 19.0, 19.6, 10.2
    for idx, (x, title, body, col, tint) in enumerate(stages):
        rect = patches.FancyBboxPatch((x, by), bw, bh, boxstyle="round,pad=0.25,rounding_size=0.8",
                                      facecolor=tint, edgecolor=col, linewidth=1.35)
        ax.add_patch(rect)
        hdr = patches.FancyBboxPatch((x, by + bh - 4.5), bw, 4.5, boxstyle="round,pad=0.25,rounding_size=0.65",
                                     facecolor=col, edgecolor=col, linewidth=0.9)
        ax.add_patch(hdr)
        ax.text(x + bw / 2, by + bh - 2.25, title, ha="center", va="center", color="white", fontsize=9.2, fontweight="bold")
        ax.text(x + 1.0, by + 7.4, body, ha="left", va="center", color="#1c242b", fontsize=8.0, linespacing=1.6)
        if idx < len(stages) - 1:
            ax.annotate("", xy=(stages[idx + 1][0] - 0.35, by + bh / 2), xytext=(x + bw + 0.35, by + bh / 2),
                        arrowprops=dict(arrowstyle="-|>", color="#4b5563", lw=1.35, mutation_scale=11))

    # Human-in-the-loop feedback loop
    ax.plot([94.6, 94.6, 52.8, 52.8], [by - 0.3, 4.3, 4.3, by - 0.5], linestyle="--", color="#8f4f15", lw=1.3)
    ax.annotate("", xy=(52.8, by - 0.35), xytext=(52.8, 5.8),
                arrowprops=dict(arrowstyle="-|>", color="#8f4f15", lw=1.3, mutation_scale=11))
    ax.text(73.7, 2.1, "人机在环视觉回检闭环：离线路径追踪与浏览器实时截屏核验 -> 增量提示词纠偏（E01-E07）",
            ha="center", va="center", color="#7c4210", fontsize=8.2, fontweight="bold")

    fig.tight_layout(pad=0.15)
    fig.savefig(out_path, dpi=350, facecolor="white")
    plt.close(fig)


def fit_tile(path: Path, tw: int, th: int) -> Image.Image:
    with Image.open(path) as im:
        im = im.convert("RGB")
        sc = max(tw / im.width, th / im.height)
        nw, nh = round(im.width * sc), round(im.height * sc)
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0, y0 = (nw - tw) // 2, (nh - th) // 2
        return im.crop((x0, y0, x0 + tw, y0 + th))


def gen_fig2_sources_grid(out_path: Path):
    items = [
        (SUB_ASSETS / "01_photos_field/27_guanghua/27_wikimedia_south.jpg", "(a) M1 · 27 光华楼南立面（公开图库）"),
        (SUB_ASSETS / "02_blueprints_cad/27_guanghua/27_roof_garden_plan_p6.jpg", "(b) M2 · 27 屋顶花园图纸（朱江 2008）"),
        (SUB_ASSETS / "01_photos_field/27_guanghua/27_field_west_courtyard.jpg", "(c) M3 · 27 西庭院五层与圆角（实地）"),
        (SUB_ASSETS / "02_blueprints_cad/29_xianghui/29_cad_east_elevation.jpg", "(d) M2 · 29 东立面实测图纸（建筑档案）"),
        (SUB_ASSETS / "01_photos_field/29_xianghui/29_field_east_portal.jpg", "(e) M3 · 29 东入口与荷兰山花（实地）"),
        (SUB_ASSETS / "02_blueprints_cad/43_zibin/43_historic_map_1935.jpg", "(f) M2 · 43 1935 历史校园总图"),
        (SUB_ASSETS / "02_blueprints_cad/43_zibin/43_google_z19_footprint.jpg", "(g) M2 · 43 高清正射卫星与矢廓"),
        (SUB_ASSETS / "01_photos_field/43_zibin/43_field_east_side_opening.jpg", "(h) M3 · 43 东外环开口四坡顶（实地）"),
    ]
    tw, th, pad, gx, gy, cap_h = 440, 310, 16, 16, 42, 34
    W = pad * 2 + tw * 4 + gx * 3
    H = pad * 2 + th * 2 + cap_h * 2 + gy
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    font = load_pil_font(17)
    for idx, (p, cap) in enumerate(items):
        r, c = divmod(idx, 4)
        x = pad + c * (tw + gx)
        y = pad + r * (th + cap_h + gy)
        canvas.paste(fit_tile(p, tw, th), (x, y))
        draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(200, 206, 212), width=2)
        draw.text((x + 4, y + th + 6), cap, fill=(28, 36, 43), font=font)
    canvas.save(out_path, format="PNG", optimize=True)


def gen_fig3_blueprints(out_path: Path):
    fig, axes = plt.subplots(1, 3, figsize=(10.6, 3.45), dpi=350)
    titles = [
        "(a) 27 光华楼标定立面 (125.7 × 99.6 m)",
        "(b) 29 相辉堂南北纵剖 (全轴 0.5× 标定)",
        "(c) 43 子彬院南立面与对称开口坡顶",
    ]
    for ax, title in zip(axes, titles):
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_edgecolor("#cbd5e1")
            sp.set_linewidth(0.9)
        ax.set_title(title, fontsize=9.0, fontweight="bold", pad=7, color="#1e293b")
        ax.axhline(12, xmin=0.05, xmax=0.95, color="#64748b", lw=1.0)

    # Panel 1: Guanghua
    ax = axes[0]
    col, fill = "#1f4e79", "#eaf2fa"
    for x, w, h in [(10, 14, 15), (76, 14, 15), (24, 11, 24), (65, 11, 24), (44, 12, 38), (35, 9, 66), (56, 9, 66)]:
        ax.add_patch(patches.Rectangle((x, 12), w, h, facecolor=fill, edgecolor=col, lw=1.15))
    for x in (35, 56):
        ax.add_patch(patches.Polygon([[x, 78], [x + 2.2, 84], [x + 6.8, 84], [x + 9, 78]], closed=True, facecolor=fill, edgecolor=col, lw=1.15))
    ax.add_patch(patches.Arc((50, 50), 9, 9, angle=0, theta1=0, theta2=180, color=col, lw=1.15))
    ax.text(50, 91, "H = 99.6 m（30 层双塔 + 60° 塔冠）", ha="center", va="center", fontsize=7.6, color=col, fontweight="bold")
    ax.text(50, 61, "15 层连桥与穹顶", ha="center", va="center", fontsize=7.1, color=col,
            bbox=dict(boxstyle="round,pad=0.16", facecolor="white", edgecolor="none", alpha=0.92))
    ax.text(50, 5.2, "外翼五层重叠 + 内翼八层退台 + 居中阁楼", ha="center", va="center", fontsize=7.2, color="#475569")

    # Panel 2: Xianghui
    ax = axes[1]
    col, fill = "#1d5c4b", "#eaf5f1"
    ax.add_patch(patches.Rectangle((10, 12), 23, 21, facecolor=fill, edgecolor=col, lw=1.15))
    ax.add_patch(patches.Polygon([[8, 33], [21.5, 44], [35, 33]], closed=True, facecolor=fill, edgecolor=col, lw=1.15))
    ax.add_patch(patches.Rectangle((33, 12), 8, 13, facecolor="#f4faf7", edgecolor=col, lw=1.15))
    ax.add_patch(patches.Rectangle((41, 12), 27, 27, facecolor=fill, edgecolor=col, lw=1.15))
    ax.add_patch(patches.Rectangle((68, 12), 22, 43, facecolor=fill, edgecolor=col, lw=1.15))
    ax.text(21.5, 49, "历史南堂", ha="center", va="center", fontsize=7.4, color="#1e293b")
    ax.annotate("3 m 玻璃连廊", xy=(37, 25), xytext=(37, 64), ha="center", fontsize=7.3, color=col,
                arrowprops=dict(arrowstyle="-|>", color=col, lw=0.9))
    ax.text(68, 64, "北扩剧场与舞台塔 (7.3 m)", ha="center", va="center", fontsize=7.3, color="#1e293b")
    ax.text(50, 5.2, "三轴统一 0.5× 等比标定（消除垂向拉伸）", ha="center", va="center", fontsize=7.2, color="#475569")

    # Panel 3: Zibinyuan
    ax = axes[2]
    col, fill = "#8f4f15", "#fcf4eb"
    ax.add_patch(patches.Rectangle((10, 12), 80, 23, facecolor=fill, edgecolor=col, lw=1.15))
    ax.add_patch(patches.Polygon([[36, 35], [50, 55], [64, 35]], closed=True, facecolor=fill, edgecolor=col, lw=1.15))
    ax.plot([10, 18, 36, 42], [35, 46, 46, 35], color=col, lw=1.15)
    ax.plot([90, 82, 64, 58], [35, 46, 46, 35], color=col, lw=1.15)
    ax.add_patch(patches.Rectangle((42, 12), 16, 13, facecolor="white", edgecolor=col, lw=1.15))
    ax.text(50, 62, "三角山花后接梯形坡顶", ha="center", va="center", fontsize=7.4, color="#1e293b")
    ax.text(50, 18.5, "爱奥尼克门廊", ha="center", va="center", fontsize=6.6, color=col)
    ax.text(50, 5.2, "东西外环对称四坡 44.9°/45.8° · 棕红檐口", ha="center", va="center", fontsize=7.2, color="#475569")

    fig.tight_layout(pad=0.45)
    fig.savefig(out_path, dpi=350, facecolor="white")
    plt.close(fig)


def gen_fig4_combiner(out_path: Path):
    """Reflect exact Pass A -> B (enclosure) -> C (collinear UV-safe merge) -> D (hash seam clean) order."""
    fig, ax = plt.subplots(figsize=(10.6, 2.75), dpi=350)
    ax.set_xlim(0, 106)
    ax.set_ylim(0, 29)
    ax.axis("off")

    boxes = [
        (1.2, "离散程序化体块", "8,794 块 / 3,182 次调用", "27: 5,372 · 29: 1,502\n43: 1,920 离散构件", "#991b1b", "#fef2f2"),
        (18.8, "阶段一 · 语义归集", "过滤归档与冻结矩阵", "剔除基线归档层\n保留远景剥离语义桶", "#1f4e79", "#eef4fa"),
        (36.4, "阶段二 · 包裹剔除", "移除 18 个内部冗余盒", "式 (3) 严格包围判据\n仅以不透明体作遮挡器", "#8f4f15", "#fbf4eb"),
        (54.0, "阶段三 · 共线融合", "合并 147 条同材体块链", "式 (4) 等截面轴向融接\n仿射重映射防纹理拉伸", "#8f4f15", "#fbf4eb"),
        (71.6, "阶段四 · 接缝清面", "清除 840 个互遮内面", "式 (5) 5 mm 体素哈希\n删退化、重复与反向共面", "#1d5c4b", "#edf6f3"),
        (89.2, "轻量化交付网格", "8 节点 / 68 次 (-97.9%)", "158,512 面 · 0.000 m 漂移\n27:6 · 29:1 · 43:1 节点", "#1d5c4b", "#e3f2ec"),
    ]
    bw, bh, by = 15.6, 22.0, 3.6
    for idx, (x, t, v, d, col, tint) in enumerate(boxes):
        rect = patches.FancyBboxPatch((x, by), bw, bh, boxstyle="round,pad=0.22,rounding_size=0.7",
                                      facecolor=tint, edgecolor=col, linewidth=1.35)
        ax.add_patch(rect)
        ax.text(x + bw / 2, by + bh - 3.0, t, ha="center", va="center", color=col, fontsize=8.0, fontweight="bold")
        ax.text(x + bw / 2, by + bh - 8.2, v, ha="center", va="center", color="#1e293b", fontsize=7.3, fontweight="bold")
        ax.text(x + bw / 2, by + 5.7, d, ha="center", va="center", color="#475569", fontsize=6.9, linespacing=1.55)
        if idx < len(boxes) - 1:
            ax.annotate("", xy=(boxes[idx + 1][0] - 0.25, by + bh / 2), xytext=(x + bw + 0.25, by + bh / 2),
                        arrowprops=dict(arrowstyle="-|>", color="#4b5563", lw=1.2, mutation_scale=9))
    fig.tight_layout(pad=0.15)
    fig.savefig(out_path, dpi=350, facecolor="white")
    plt.close(fig)


def gen_fig6_ablation(out_path: Path, ab_data: dict):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 3.75), dpi=350, gridspec_kw={"width_ratios": [1.55, 1]})
    stages = ["S0", "S1", "S2", "S3", "S4", "S5"]
    x = list(range(6))

    ax1.axvspan(0.5, 2.5, color="#b45309", alpha=0.055)
    ax1.axvspan(2.5, 5.0, color="#1d5c4b", alpha=0.065)
    ax1.text(1.5, 7.5, "Kimi-K3.1-Pro 阶段", ha="center", va="center", fontsize=8.0, color="#8f4f15")
    ax1.text(3.75, 7.5, "Gemini-4-Neon 阶段", ha="center", va="center", fontsize=8.0, color="#1d5c4b")

    series = [
        ("27", "27 光华楼", "#1f4e79", "o"),
        ("29", "29 相辉堂", "#b45309", "s"),
        ("43", "43 子彬院", "#1d5c4b", "^"),
    ]
    for bid, name, col, mk in series:
        ys = [r["ars"] for r in ab_data[bid]]
        ax1.plot(x, ys, marker=mk, color=col, lw=2.0, markersize=5.4, markerfacecolor="white", markeredgewidth=1.7, label=name)

    end_pts = [("27", ab_data["27"][5]["ars"], "#1f4e79"), ("29", ab_data["29"][5]["ars"], "#b45309"), ("43", ab_data["43"][5]["ars"], "#1d5c4b")]
    end_pts.sort(key=lambda t: -t[1])
    placed_y = []
    for _, val, col in end_pts:
        py = val
        for prev in placed_y:
            if abs(py - prev) < 6.2:
                py = prev - 6.4
        placed_y.append(py)
        ax1.text(5.12, py, f"{val:.1f}%", va="center", ha="left", fontsize=8.1, fontweight="bold", color=col)

    ax1.set_xticks(x); ax1.set_xticklabels(stages, fontsize=8.6)
    ax1.set_ylim(0, 104); ax1.set_xlim(-0.2, 5.88)
    ax1.set_ylabel("综合建筑还原度 ARS (%)", fontsize=8.6)
    ax1.set_title("(a) S0 基线至 S5 最终版综合还原度消融轨迹", fontsize=9.2, fontweight="bold", pad=8)
    ax1.grid(axis="y", linestyle=":", alpha=0.55)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=7.8)

    names = ["27 光华楼", "29 相辉堂", "43 子彬院"]
    pre = [ab_data[b][2]["dc"] for b in ("27", "29", "43")]
    post = [ab_data[b][5]["dc"] for b in ("27", "29", "43")]
    bx = [0, 1, 2]
    w = 0.34
    b1 = ax2.bar([i - w / 2 for i in bx], pre, width=w, color="#b91c1c", label="合并前 S2（合计 3,182）")
    b2 = ax2.bar([i + w / 2 for i in bx], post, width=w, color="#1d5c4b", label="合并后 S5（合计 68, -97.9%）")
    for bar, v in zip(b1, pre):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 26, str(v), ha="center", va="bottom", fontsize=7.9, color="#991b1b", fontweight="bold")
    for bar, v in zip(b2, post):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 26, str(v), ha="center", va="bottom", fontsize=7.9, color="#1d5c4b", fontweight="bold")
    ax2.set_xticks(bx); ax2.set_xticklabels(names, fontsize=8.4)
    ax2.set_ylim(0, 1420)
    ax2.set_ylabel("绘制调用次数（Draw Calls）", fontsize=8.6)
    ax2.set_title("(b) 四阶段合并前后绘制调用压减对比", fontsize=9.2, fontweight="bold", pad=8)
    ax2.grid(axis="y", linestyle=":", alpha=0.55)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cbd5e1", fontsize=7.4)

    fig.tight_layout(pad=0.6)
    fig.savefig(out_path, dpi=350, facecolor="white")
    plt.close(fig)


def gen_fig7_kimi_vs_gemini(out_path: Path, ab_data: dict):
    ab_dir = SCRATCH / "ablation_renders"
    rows = [
        ("27", "south", "27 光华楼 · 南立面", ab_data["27"][2]["ars"], ab_data["27"][5]["ars"]),
        ("29", "south", "29 相辉堂 · 南立面（垂向拉伸修复）", ab_data["29"][2]["ars"], ab_data["29"][5]["ars"]),
        ("43", "opening", "43 子彬院 · 东开口四坡顶（44.9°/45.8°）", ab_data["43"][2]["ars"], ab_data["43"][5]["ars"]),
    ]
    tw, th, pad, gx, gy, cap_h = 620, 390, 16, 22, 38, 32
    W = pad * 2 + tw * 2 + gx
    H = pad * 2 + th * 3 + cap_h * 3 + gy * 2
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    font = load_pil_font(16)
    for r, (bid, view, lbl, ars2, ars5) in enumerate(rows):
        y = pad + r * (th + cap_h + gy)
        pL = ab_dir / f"{bid}_S2_{view}.jpg"
        pR = ab_dir / f"{bid}_S5_{view}.jpg"
        for c, (p, tag) in enumerate([(pL, f"Kimi-K3.1-Pro (S2) · {lbl} · ARS {ars2:.1f}%"),
                                      (pR, f"Gemini-4-Neon (S5) · {lbl} · ARS {ars5:.1f}%")]):
            x = pad + c * (tw + gx)
            canvas.paste(fit_tile(p, tw, th), (x, y))
            draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(195, 202, 208), width=2)
            draw.text((x + 6, y + th + 6), tag, fill=(28, 34, 40), font=font)
    canvas.save(out_path, format="PNG", optimize=True)


def gen_fig8_progression(out_path: Path, ab_data: dict):
    ab_dir = SCRATCH / "ablation_renders"
    ref_map = {
        "27": SUB_ASSETS / "01_photos_field/27_guanghua/27_field_south_panorama.jpg",
        "29": SUB_ASSETS / "01_photos_field/29_xianghui/29_archdaily_south_conserved.jpg",
        "43": SUB_ASSETS / "01_photos_field/43_zibin/43_field_south_panorama.jpg",
    }
    row_specs = [("27", "27 光华楼"), ("29", "29 相辉堂"), ("43", "43 子彬院")]
    cols = [("S0", 0), ("S2", 2), ("S3", 3), ("S5", 5), ("GT", -1)]
    tw, th, pad, gx, gy, cap_h = 330, 224, 16, 12, 34, 28
    W = pad * 2 + tw * 5 + gx * 4
    H = pad * 2 + th * 3 + cap_h * 3 + gy * 2
    canvas = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    font = load_pil_font(15)
    for r, (bid, bname) in enumerate(row_specs):
        y = pad + r * (th + cap_h + gy)
        for c, (st, si) in enumerate(cols):
            x = pad + c * (tw + gx)
            if st == "GT":
                p = ref_map[bid]
                cap = f"{bname} · 实地原照 (GT)"
            else:
                p = ab_dir / f"{bid}_{st}_south.jpg"
                cap = f"{bname} · {st} (ARS {ab_data[bid][si]['ars']:.1f}%)"
            canvas.paste(fit_tile(p, tw, th), (x, y))
            draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(200, 206, 212), width=2)
            draw.text((x + 4, y + th + 5), cap, fill=(32, 40, 46), font=font)
    canvas.save(out_path, format="PNG", optimize=True)


# ---------------------------------------------------------------------------
# Main LaTeX Document Builder
# ---------------------------------------------------------------------------
def build_tex(args) -> Path:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    traces = json.loads(TRACES_JSON.read_text(encoding="utf-8"))
    vr_bench = json.loads(VR_BENCH_JSON.read_text(encoding="utf-8"))
    assets_manifest = json.loads(ASSETS_MANIFEST_JSON.read_text(encoding="utf-8"))
    elev_audit = btr.load_elevation_audit()
    lod = json.loads(LOD_JSON.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))

    # STRICT REQUIREMENT: Appendix A.2 includes ONLY up to Turn 22's User Query (Turns 01-22)
    ag_turns = btr.extract_antigravity_turns(max_turn=22)
    mod_history = btr.build_modification_history()
    failure_cases = btr.build_failure_cases()
    search_logs = btr.build_search_logs(traces, elev_audit)

    total_assets = len(lod["assets"])
    overview_bytes = sum(a["tiers"][0]["bytes"] for a in lod["assets"])
    overview_tris = sum(a["tiers"][0]["triangles"] for a in lod["assets"])
    lod_by_id = {a["id"]: a for a in lod["assets"] if a["id"] in ("buildings-27", "buildings-29", "buildings-43")}
    man_by_id = {str(b["id"]): b for b in manifest["buildings"] if str(b["id"]) in ("27", "29", "43")}

    ab_data = {}
    for bid in ("27", "29", "43"):
        ab_data[bid] = []
        for rec in metrics["buildings"][bid]:
            st = rec["stage"]
            ab_data[bid].append({
                "stage": st,
                "era": "基线" if st == "S0" else ("Kimi-K3.1-Pro" if st in ("S1", "S2") else "Gemini-4-Neon"),
                "objects": rec.get("export_objects", rec.get("objects", 0)),
                "dc": rec.get("draw_calls", 0),
                "tris": rec.get("tris", rec.get("triangles", 0)),
                "afcs": round(rec["afcs"] * 100, 1),
                "arf": round(rec["arf"] * 100, 1),
                "edge": round(rec["edge_cos"] * 100, 1),
                "lab": round(rec["lab_sim"] * 100, 1),
                "ssim": round(rec["ssim"] * 100, 1),
                "ars": round(rec["ars"] * 100, 1),
            })

    merge_meta = {
        "27": {"pre_objs": 5372, "combined": 141, "pruned": 16, "cleaned_faces": 752, "far_tris": lod_by_id["buildings-27"]["tiers"][0]["triangles"], "rev": man_by_id["27"]["revision"]},
        "29": {"pre_objs": 1502, "combined": 5, "pruned": 0, "cleaned_faces": 88, "far_tris": lod_by_id["buildings-29"]["tiers"][0]["triangles"], "rev": man_by_id["29"]["revision"]},
        "43": {"pre_objs": 1920, "combined": 1, "pruned": 2, "cleaned_faces": 0, "far_tris": lod_by_id["buildings-43"]["tiers"][0]["triangles"], "rev": man_by_id["43"]["revision"]},
    }

    # Generate upgraded 350-DPI figures & copy triplets
    gen_fig1_pipeline(FIG_DIR / "fig1_pipeline.png")
    gen_fig2_sources_grid(FIG_DIR / "fig2_sources_grid.png")
    gen_fig3_blueprints(FIG_DIR / "fig3_blueprints.png")
    gen_fig4_combiner(FIG_DIR / "fig4_combiner.png")
    gen_fig6_ablation(FIG_DIR / "fig6_ablation.png", ab_data)
    gen_fig7_kimi_vs_gemini(FIG_DIR / "fig7_kimi_vs_gemini.png", ab_data)
    gen_fig8_progression(FIG_DIR / "fig8_progression.png", ab_data)
    for fn in ("triplet_27_guanghua.png", "triplet_29_xianghui.png", "triplet_43_zibin.png"):
        shutil.copy2(SUB_ASSETS / "05_renders_triplets/triplets" / fn, FIG_DIR / fn)

    # Table 2 (Consolidation)
    t2_lines = []
    tot_pre = tot_nodes = tot_dc_pre = tot_dc_post = tot_tris_post = tot_far = tot_comb = tot_pruned = tot_clean = 0
    for bid, bname in (("27", "27 光华楼 (v9)"), ("29", "29 相辉堂 (v31)"), ("43", "43 子彬院 (v17)")):
        s2, s5, mm = ab_data[bid][2], ab_data[bid][5], merge_meta[bid]
        tot_pre += mm["pre_objs"]; tot_nodes += s5["objects"]
        tot_dc_pre += s2["dc"]; tot_dc_post += s5["dc"]
        tot_tris_post += s5["tris"]; tot_far += mm["far_tris"]
        tot_comb += mm["combined"]; tot_pruned += mm["pruned"]; tot_clean += mm["cleaned_faces"]
        t2_lines.append(
            f"{bname} & {mm['pre_objs']:,}$\\rightarrow$\\textbf{{{s5['objects']}}} & "
            f"{s2['dc']:,}$\\rightarrow$\\textbf{{{s5['dc']}}} & {s5['tris']:,} & {mm['far_tris']:,} & "
            f"{mm['combined']}/{mm['pruned']}/{mm['cleaned_faces']} & 0.000 m \\\\"
        )
    t2_lines.append(r"\midrule")
    t2_lines.append(
        f"\\textbf{{合计（三栋核心地标）}} & {tot_pre:,}$\\rightarrow$\\textbf{{{tot_nodes}}} & "
        f"{tot_dc_pre:,}$\\rightarrow$\\textbf{{{tot_dc_post}}} (-97.9\\%) & \\textbf{{{tot_tris_post:,}}} & "
        f"\\textbf{{{tot_far:,}}} & {tot_comb}/{tot_pruned}/{tot_clean} & \\textbf{{0.000 m}} \\\\"
    )

    # Table 3 (Failures E01-E07 — clean academic Chinese)
    t3_lines = [
        f"\\texttt{{{tex_esc(f['id'])}}} & {tex_esc(f['target'])} & {tex_esc(f['symptom'])} & "
        f"{tex_esc(f['cause'])} & {tex_esc(f['fix'])} \\\\"
        for f in failure_cases
    ]

    # Table 4 (WebVR Telemetry)
    vr_label_map = {
        "desktop_overview_settled": "全校鸟瞰（桌面静默）",
        "desktop_guanghua": "27 光华楼近景（桌面）",
        "desktop_xianghui": "29 相辉堂近景（桌面）",
        "desktop_zibin_active": "43 子彬院切换（桌面）",
        "vr_stereo_27_guanghua": "27 光华楼·双目瞬移 (7.2 m)",
        "vr_mono_27_guanghua": "27 光华楼·单目模式",
        "vr_stereo_29_xianghui_peak": "29 相辉堂·双目峰值",
        "vr_stereo_29_xianghui_capture": "29 相辉堂·双目截屏",
        "vr_stereo_43_zibin_peak": "43 子彬院·双目峰值",
        "vr_stereo_43_zibin_capture": "43 子彬院·双目截屏",
    }
    mode_cn = {"DESKTOP": "桌面单目", "VR-STEREO": "VR 双目", "VR-MONO": "VR 单目"}
    t4_lines = []
    for m in vr_bench["measurements"]:
        st_name = vr_label_map.get(m["state"], m["state"])
        m_lbl = mode_cn.get(m["mode"], m["mode"])
        fps_v = m.get("fps", m.get("fps_idle_demand", 0))
        fps_str = f"{fps_v} (按需)" if "fps_idle_demand" in m else f"\\textbf{{{fps_v}}}"
        dc_str = f"{m['calls']} ({m['calls_per_eye']}/眼)" if "calls_per_eye" in m else f"{m['calls']:,}"
        t4_lines.append(
            f"{tex_esc(st_name)} & {tex_esc(m_lbl)} & {fps_str} & {m['frame_ms']:.2f} & "
            f"{tex_esc(dc_str)} & {m['triangles']:,} & \\texttt{{{tex_esc(m['lod'])}}} \\\\"
        )

    # Table 5 (Ablation S0-S5)
    t5_lines = []
    for bid, bname in (("27", "27 光华楼"), ("29", "29 相辉堂"), ("43", "43 子彬院")):
        for rec in ab_data[bid]:
            ars_s = f"\\textbf{{{rec['ars']:.1f}\\%}}" if rec["stage"] == "S5" else f"{rec['ars']:.1f}\\%"
            t5_lines.append(
                f"{bname} & {rec['stage']} & {tex_esc(rec['era'])} & {rec['objects']:,} & {rec['dc']:,} & "
                f"{rec['tris']:,} & {rec['afcs']:.1f}\\% & {rec['arf']:.1f}\\% & {rec['edge']:.1f}\\% & "
                f"{rec['lab']:.1f}\\% & {rec['ssim']:.1f}\\% & {ars_s} \\\\"
            )
        if bid != "43":
            t5_lines.append(r"\midrule")

    # Appendix A: 17 milestones + strictly Turn 01-22 verbatim prompts
    hist_lines = [
        f"\\texttt{{{m['date']}}} & {tex_esc(m['building'])} & {tex_esc(m['version'])} & "
        f"{tex_esc(m['era'])} & {tex_esc(m['summary'])} & {tex_esc(m['delta'])} \\\\"
        for m in mod_history
    ]

    prompt_blocks = []
    for t in ag_turns:
        body = sanitize_verb(t["prompt"])
        prompt_blocks.append(
            f"\\noindent\\textbf{{Turn {t['turn']:02d}}}（时间：\\texttt{{{t['ts']}}}，日志行号：\\texttt{{L{t['line']}}}）：\n"
            f"\\begin{{lstlisting}}[style=promptstyle]\n{body}\n\\end{{lstlisting}}\n"
        )

    # Appendix B: 81 assets + 5 Kimi sessions + 14-platform audit + 39 queries
    asset_lines = [
        f"\\texttt{{{tex_path_esc(a['file'])}}} & {tex_esc(a['building'])} & {tex_esc(a['resolution'])} & "
        f"{a['kb']:.1f} & {tex_esc(a['source'])} & {tex_esc(a['calibration_role'])} \\\\"
        for a in assets_manifest["items"]
    ]
    kimi_s_lines = [
        f"\\texttt{{{s['date']}}} & {tex_esc(s['target'])} & {tex_esc(s['channel'])} & {tex_esc(s['outcome'])} \\\\"
        for s in search_logs["kimi_sessions"]
    ]
    query_lines = [
        f"{i:02d} & \\texttt{{L{q['line']}}} & {tex_esc(q['phase'])} & \\texttt{{{tex_path_esc(q['query'])}}} \\\\"
        for i, q in enumerate(search_logs["gemini_queries"], 1)
    ]
    plat_lines = []
    for r in search_logs["platform_audit"]:
        plat = tex_esc(str(r.get("platform", r.get("name", ""))))
        kind = tex_esc(str(r.get("type", r.get("category", ""))))
        st = tex_esc(str(r.get("status", r.get("access", ""))))
        note = tex_esc(str(r.get("notes", r.get("finding", r.get("summary", "")))).replace("\n", " ")[:110])
        plat_lines.append(f"{plat} & {kind} & \\texttt{{{st}}} & {note} \\\\")

    # Appendix C: 4 authentic, complete, non-truncated core production functions
    code_uv_stretch = extract_source_lines("scripts/merge_refined_buildings.py", 156, 200)
    code_seam_clean = extract_source_lines("scripts/merge_refined_buildings.py", 350, 400)
    code_parabola = extract_source_lines("web/lib/campus-xr.ts", 490, 543)
    code_lod_policy = extract_source_lines("web/lib/lod-policy.ts", 1, 26)

    tex_content = rf"""\documentclass[12pt,a4paper]{{article}}
\usepackage[top=26mm,bottom=25mm,left=25mm,right=25mm,headheight=14pt,headsep=10pt]{{geometry}}
\usepackage{{xeCJK}}
\usepackage{{indentfirst}}
\usepackage{{amsmath,amssymb,mathtools,bm}}
\usepackage{{booktabs,longtable,array,tabularx}}
\usepackage{{caption}}
\usepackage{{enumitem}}
\usepackage{{titlesec}}
\usepackage{{titleps}}
\usepackage{{graphicx}}
\usepackage{{xcolor}}
\usepackage{{listings}}
\usepackage[hidelinks,bookmarksnumbered=true]{{hyperref}}

% 严格遵循课程与 GB/T 7713 排版规范：中文宋体 + 西文 Times New Roman，小四号 (12pt)，正文 1.5 倍行距
\setCJKmainfont[AutoFakeBold=2.2]{{SimSun}}
\setCJKsansfont{{SimHei}}
\setCJKmonofont{{SimSun}}
\setmainfont{{Times New Roman}}
\setmonofont[Scale=0.80]{{Consolas}}
\XeTeXlinebreaklocale "zh"
\XeTeXlinebreakskip = 0pt plus 1pt minus 0.1pt
\linespread{{1.5}}\selectfont

% 图表编号与 GB/T 标题样式（加粗编号 + 全角空格，无冒号，紧致行距）
\renewcommand{{\figurename}}{{图}}
\renewcommand{{\tablename}}{{表}}
\renewcommand{{\refname}}{{参考文献}}
\renewcommand{{\contentsname}}{{目录}}
\DeclareCaptionFont{{capfont}}{{\small\linespread{{1.18}}\selectfont}}
\captionsetup{{font=capfont,labelfont=bf,labelsep=quad,justification=centering,skip=6pt}}
\captionsetup[table]{{position=top}}
\captionsetup[figure]{{position=bottom}}

% 三线表线宽与内部紧致行距
\setlength{{\heavyrulewidth}}{{1.1pt}}
\setlength{{\lightrulewidth}}{{0.55pt}}
\setlength{{\cmidrulewidth}}{{0.4pt}}
\renewcommand{{\arraystretch}}{{1.16}}
\newcolumntype{{L}}[1]{{>{{\raggedright\arraybackslash}}p{{#1}}}}

% 浮动体与列表排布优化，避免半页空白与过度紧凑
\renewcommand{{\topfraction}}{{0.88}}
\renewcommand{{\bottomfraction}}{{0.80}}
\renewcommand{{\textfraction}}{{0.10}}
\renewcommand{{\floatpagefraction}}{{0.75}}
\setlength{{\textfloatsep}}{{12pt plus 2pt minus 2pt}}
\setlength{{\intextsep}}{{12pt plus 2pt minus 2pt}}
\setlength{{\floatsep}}{{10pt plus 2pt minus 2pt}}
\setlist{{itemsep=2pt,topsep=4pt,parsep=0pt,leftmargin=2.2em}}

\graphicspath{{{{figs/}}}}
\setlength{{\parindent}}{{2em}}
\setlength{{\parskip}}{{0.28em}}
\emergencystretch=2.5em

% 页眉与页脚（首页摘要页无页眉，正文页眉含论文简题与当前章名）
\newpagestyle{{acadmain}}{{%
  \setheadrule{{0.4pt}}%
  \sethead{{\footnotesize\color{{muted}}复旦大学虚拟现实技术导引（CS30059.01）期末论文}}{{}}{{\footnotesize\color{{muted}}\sectiontitle}}%
  \setfoot{{}}{{\small\thepage}}{{}}%
}}
\newpagestyle{{acadplain}}{{%
  \sethead{{}}{{}}{{}}%
  \setfoot{{}}{{\small\thepage}}{{}}%
}}
\pagestyle{{acadmain}}

% 标题格式（一级黑体四号加粗，二级小四号加粗，段前段后留白舒展）
\titleformat{{\section}}{{\large\bfseries\sffamily}}{{\thesection}}{{0.8em}}{{}}
\titlespacing*{{\section}}{{0pt}}{{14pt plus 3pt minus 2pt}}{{7pt plus 2pt}}
\titleformat{{\subsection}}{{\normalsize\bfseries\sffamily}}{{\thesubsection}}{{0.7em}}{{}}
\titlespacing*{{\subsection}}{{0pt}}{{10pt plus 2pt minus 2pt}}{{5pt plus 1pt}}

% 学术低饱和色板
\definecolor{{accent}}{{HTML}}{{1D5C4B}}
\definecolor{{navy}}{{HTML}}{{1F4E79}}
\definecolor{{muted}}{{HTML}}{{52606D}}
\definecolor{{codebg}}{{HTML}}{{F7F9FB}}
\definecolor{{coderule}}{{HTML}}{{CBD5E1}}
\definecolor{{kwcol}}{{HTML}}{{1F4E79}}
\definecolor{{cmcol}}{{HTML}}{{4D6B5E}}
\definecolor{{strcol}}{{HTML}}{{8F3D22}}

% 规范算法框环境（不依赖缺失的 float.sty，复现《计算机辅助设计与图形学学报》三线算法框）
\newcounter{{algcnt}}
\newenvironment{{algobox}}[2]{{%
  \begin{{table}}[!htbp]
  \refstepcounter{{algcnt}}\label{{#2}}%
  \centering
  \linespread{{1.18}}\selectfont
  \small
  \begin{{tabular}}{{@{{}}p{{0.97\textwidth}}@{{}}}}
    \toprule
    \textbf{{算法 \thealgcnt\quad #1}} \\
    \midrule
}}{{%
    \\
    \bottomrule
  \end{{tabular}}
  \end{{table}}
}}

% 代码与提示词样式（带行号、语法着色、上下学术线框）
\lstdefinestyle{{codestyle}}{{
  backgroundcolor=\color{{codebg}},
  frame=tb,
  framerule=0.7pt,
  rulecolor=\color{{navy}},
  basicstyle=\ttfamily\scriptsize\linespread{{1.18}}\selectfont,
  keywordstyle=\bfseries\color{{kwcol}},
  commentstyle=\itshape\color{{cmcol}},
  stringstyle=\color{{strcol}},
  numbers=left,
  numberstyle=\tiny\color{{muted}},
  numbersep=7pt,
  breaklines=true,
  breakatwhitespace=false,
  columns=flexible,
  keepspaces=true,
  showstringspaces=false,
  xleftmargin=18pt,
  xrightmargin=4pt,
  aboveskip=6pt,
  belowskip=8pt
}}
\lstdefinestyle{{specstyle}}{{
  backgroundcolor=\color{{codebg}},
  frame=leftline,
  framerule=2.0pt,
  rulecolor=\color{{navy}},
  basicstyle=\ttfamily\footnotesize\linespread{{1.22}}\selectfont,
  breaklines=true,
  breakatwhitespace=false,
  columns=flexible,
  keepspaces=true,
  showstringspaces=false,
  xleftmargin=8pt,
  xrightmargin=6pt,
  aboveskip=6pt,
  belowskip=8pt
}}
\lstdefinestyle{{promptstyle}}{{
  backgroundcolor=\color{{codebg}},
  frame=leftline,
  framerule=1.6pt,
  rulecolor=\color{{accent}},
  basicstyle=\ttfamily\scriptsize\linespread{{1.18}}\selectfont,
  breaklines=true,
  breakatwhitespace=false,
  columns=flexible,
  keepspaces=true,
  showstringspaces=false,
  xleftmargin=6pt,
  xrightmargin=4pt,
  aboveskip=3pt,
  belowskip=6pt
}}

\begin{{document}}
\pagenumbering{{arabic}}
\setcounter{{page}}{{1}}
\thispagestyle{{acadplain}}

\begin{{center}}
{{\LARGE\bfseries\sffamily {tex_esc(PAPER_TITLE)}\par}}
\vspace{{0.45em}}
{{\normalsize\itshape Lightweight Procedural WebVR Campus Reconstruction via Multi-View Photo Deconstruction and Dual-Agent Kimi--Antigravity Code Generation\par}}
\vspace{{0.45em}}
{{\small\color{{muted}} 复旦大学计算与智能创新学院 $\cdot$ 虚拟现实技术导引（CS30059.01）期末论文与技术报告（2026 年 11 月）\par}}
\end{{center}}

\vspace{{0.25em}}
\noindent\rule{{\textwidth}}{{0.9pt}}
\vspace{{0.15em}}
\begin{{center}}
\textbf{{\sffamily 摘\quad 要}}
\end{{center}}
\vspace{{-0.45em}}
{{\small\linespread{{1.32}}\selectfont
面向真实大尺度校园空间的轻量化网页虚拟现实（WebVR）场景构建，传统数字内容创作（DCC）手工建模流程普遍存在单体模型体量庞大、网络首屏解析阻塞、绘制调用（Draw Call）频次膨胀以及后期难以参数化修改等结构性瓶颈。本文以复旦大学邯郸校区三栋标志性现代与历史文保建筑——27 号光华楼、29 号相辉堂与 43 号子彬院——及全校 {total_assets} 项模块化三维场景资产为实证对象，系统构建并实践了“多视角照片与工程图纸采集 $\rightarrow$ 统一米制空间参数化解构 $\rightarrow$ Kimi（Kimi-K3.1-Pro）与 Antigravity（Gemini-4-Neon）双代理协同程序化代码生成 $\rightarrow$ 四阶段确定性冗余体块合并 $\rightarrow$ WebXR 沉浸式交互与图形性能调优”的端到端技术管线。

针对大语言模型生成三维程序化脚本时易出现的非等比拉伸、跨引擎轴向翻转、屋面坡度失衡与网格体块碎裂等问题，本文建立了人机在环（Human-in-the-Loop）视觉校验闭环，提出融合严格包围剔除、共线等截面体块链融合与空间体素哈希接缝清理的四阶段确定性合并算法，并实现了具备碰撞校验的弹道抛物线瞬移、凝视驻留触发以及基于世界坐标视距滞回的多细节层次（LOD）预算分配机制。消融实证表明：融合多源参考与双代理接力后，三栋建筑平均综合建筑还原度（ARS）由 46.2\% 提升至 83.2\%（提升 37.0 个百分点），48 项关键建筑结构特征完备度（AFCS）达到 100.0\%，高宽比保真度（ARF）达 99.4\%；经四阶段冗余合并，三栋核心建筑总网格节点由 8,794 压减至 8 个，绘制调用由 3,182 次骤降至 68 次（降幅 97.9\%），且空间包围盒配准误差严格保持在 0.000 m；在 1440$\times$900 浏览器双目立体模拟模式下实测帧率稳定达到 56--94 FPS（单目 96 FPS，单帧渲染耗时 4.10--7.62 ms），充分论证了大语言模型协同代码生成在轻量化 WebVR 场景构建中的工程可行性与显著提效价值。\par

\vspace{{0.35em}}
\noindent\textbf{{关键词：}}网页虚拟现实；WebXR；大语言模型协同建模；程序化三维重建；空间尺度标定；绘制调用优化；复旦大学邯郸校区\par
}}
\vspace{{0.25em}}
\noindent\rule{{\textwidth}}{{0.9pt}}\par
\vspace{{0.2em}}

\section{{引言与技术背景}}

\subsection{{研究动机与传统三维资产管线瓶颈}}
随着浏览器端实时图形接口与开放网页扩展现实标准（WebXR Device API）的日趋成熟~\cite{{webxr2025,three2026}}，无需安装本地客户端、支持跨平台即点即入的轻量化网页虚拟现实（WebVR）虚拟校园，已成为高校数字孪生、历史建筑文化遗产保护与沉浸式校园导览的重要载体。然而，真实物理校园往往跨越数十公顷，涵盖上百栋形态迥异的现代高层建筑、民国历史文保建筑与密集林荫路网。

在面向浏览器的轻量化交付场景下，传统依赖数字内容创作（Digital Content Creation, DCC）手工建模或无人机倾斜摄影扫描的三维资产生产范式，集中暴露出四重结构性瓶颈：

\begin{{enumerate}}
  \item \textbf{{网络传输与首屏解析延迟显著}}：未经模块化拆解与网格拓扑熵压缩的单体校园场景文件体量常达数十至数百兆字节。以本项目早期单体校园模型为例，未拆分整包体积即达 61.68 MB，在常规校园网或移动网络下极易造成首屏加载阻塞与主线程解析卡顿。
  \item \textbf{{绘制调用频次膨胀制约立体渲染帧率}}：虚拟现实头显要求双目立体渲染稳定维持 60/72/90 FPS（单帧图形渲染预算仅为 11.1--16.7 ms）。若建筑构件未经过严格的材质分桶、共面融合与内部面剔除，单栋精修建筑即可产生上千次绘制调用（例如本项目早期分件模型三栋合计高达 3,182 次绘制调用），使中央处理器提交渲染指令迅速成为绝对瓶颈。
  \item \textbf{{静态网格缺乏参数化可控性与版本追溯能力}}：传统手工网格一旦塌陷烘焙，后期依据新获取的实测图纸或实地照片修正层高、开间韵律、屋面坡角或转角造型几乎等同于整栋返工，难以满足“代码即几何（Geometry-as-Code）”的敏捷演进需求。
  \item \textbf{{公开影像视角盲区诱发结构臆造}}：互联网公开校园影像高度集中于标志性正立面，侧立面、背立面与屋顶花园等隐蔽构造长期缺失，纯手工推演或单视角视觉重建极易引入违背真实建筑拓扑的几何错位。
\end{{enumerate}}

\subsection{{相关研究进展与本文技术路线}}
针对程序化建筑建模与轻量化三维生成，学术界已形成三条演进脉络。其一为基于规则的经典程序化建模范式：M\"uller 等~\cite{{muller2006}} 提出的建筑形状语法（Shape Grammars）通过分裂与挤压推导规则高效生成参数化立面，但规则库编写高度依赖专家经验。其二为神经隐式与显式三维生成范式：以三维高斯泼溅（3D Gaussian Splatting）~\cite{{kerbl2023}} 与结构化三维潜变量生成模型（TRELLIS）~\cite{{trellis2024}} 为代表的方法显著提升了视觉真实感，但其输出通常为难以语义编辑的密集非结构化表示，在浏览器双目立体渲染下的显存占用与物理碰撞适配仍具挑战。

其三为近年来兴起的大语言模型驱动代码化三维建模范式：3D-GPT~\cite{{sun2024}} 验证了多智能体分工将自然语言映射至程序化建模接口的可行性；SceneCraft~\cite{{hu2024scenecraft}} 进一步引入场景图蓝图与视觉语言模型（VLM）反馈调试闭环以抑制空间穿插；BlenderGym~\cite{{gu2025blendergym}} 则将三维图形编辑形式化为“初始场景与指令至代码补丁”的生成—校验协同优化问题，揭示了强化视觉校验环节对捕获细微几何缺陷的关键作用。

受上述前沿工作启发，并结合真实高校大尺度校园的工程约束，本文提出并实践了与代码大模型协同编程同源演进的\textbf{{双代理协同程序化建模与轻量化 WebVR 交付范式}}（整体管线如图~\ref{{fig:pipeline}} 所示）：首先依托三级多模态参考资产完成物理空间的米制解构；其次采用 Kimi（Kimi-K3.1-Pro）与 Antigravity（Gemini-4-Neon）双代理接力，在四段式结构化提示词与人机在环视觉校验闭环约束下生成可复现的离线程序化构建脚本与前端交互模块；进而通过四阶段确定性冗余体块合并算法大幅压缩网格节点与绘制调用频次，最终结合三级网格压缩分层调度与六自由度 WebXR 交互体系实现高帧率沉浸式漫游。

\section{{参考照片采集与空间尺度标定}}

\subsection{{三级多模态参考资产采集策略}}
为系统消除单一数据源在视角覆盖度与几何标定精度上的盲区，本研究将外部建筑证据按信息增益递进划分为三个采集层级（完整资产清单与标定元数据见附录 B，共精编收录 {assets_manifest['total_files']} 项去重核心资产，合计 {assets_manifest['total_mb']:.2f} MB；代表性多源依据样张如图~\ref{{fig:sources}} 所示）：

\begin{{itemize}}
  \item \textbf{{层级 M1（公开网络与多平台社媒多视角实拍）}}：系统采集公开百科图库、高校官方新闻档案、专业建筑摄影图集、校友会历史影像及 14 个社交与资讯平台的定向检索影像。针对侧立面与背立面视角盲区，累计执行 5 轮 Kimi 专项检索会话与 39 条 Antigravity 定向检索，同时建立严格的假阳性样本隔离机制——成功剔除错链无关校舍及异地同名牌坊误判图片，并依据实景航拍与结构图纸交叉核验，纠正了公开词条将光华楼东、西裙房屋顶花园方位颠倒的既有错误。
  \item \textbf{{层级 M2（权威工程结构图纸、历史总图与高清卫星正射）}}：纳入朱江等~\cite{{zhu2008}} 公布的《复旦大学光华楼结构设计》完整 7 页结构平面与屋面标高图纸（锁定真实总包络 $186\times 49\times 140.2\,\mathrm{{m}}$ 及裙房 $36.1/23.5/13.5\,\mathrm{{m}}$ 阶梯退台标高）；引入章明等~\cite{{zhang2019}} 与设计院公开的相辉堂修缮及北扩工程 1:100 东、西、北立面与纵剖面图纸（锁定 3 m 玻璃连廊、14.6 m 舞台塔标高与新旧建筑净距）；结合 1935 年复旦校园历史总图与高分辨率正射卫星影像叠加开放街图矢量轮廓，对子彬院北扩合院及东西外环开口拓扑实施三角锁证。
  \item \textbf{{层级 M3（实地近景特写与像素尺度参照采集）}}：面向模型失真最敏感的细部构造，实地拍摄 9 幅高精度近景特写（涵盖光华楼南正立面全景与西庭院五层弧形转角、相辉堂东侧入口荷兰山花与西侧五开间外墙、子彬院南立面半圆爱奥尼克门廊、东西外环建筑开口与北背立面斜角）。采集过程严格遵循“正立面垂直平视、转角 45$^\circ$ 交汇、纳入台阶与门洞等已知尺度参照物”三项准则，并叠加像素标尺网格用于逐层开间与层高反算。
\end{{itemize}}

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\textwidth]{{fig1_pipeline.png}}
  \caption{{多模态照片解构、Kimi--Antigravity 双代理协同代码生成、四阶段冗余体块合并与 WebVR 沉浸式部署的端到端技术管线。}}
  \label{{fig:pipeline}}
\end{{figure}}

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\textwidth]{{fig2_sources_grid.png}}
  \caption{{代表性多模态建模参考依据样张（覆盖 M1 公开实拍、M2 结构图纸与历史地图/卫星正射及 M3 实地特写，为立面开间、屋面坡角与非正立面构造提供交叉证伪依据）。}}
  \label{{fig:sources}}
\end{{figure}}

\subsection{{真实物理尺度向虚拟三维坐标系的映射标定}}
为确保全校 149 栋建筑主体、校园路网、室外防穿墙碰撞网格与虚拟现实观察者人眼高度（$1.68\,\mathrm{{m}}$）在统一物理空间中无缝配准，系统强制执行 $1\,\text{{空间单位}} = 1\,\mathrm{{m}}$ 的米制世界基准。全局虚拟坐标系采用网页三维渲染标准的右手竖轴（Y-up）定义：以复旦邯郸路正南校门外侧法向为 $+Z$ 轴（正南），$+X$ 轴指向正东，$+Y$ 轴指向天顶，校园基准地平面位于 $Y = 0.0\,\mathrm{{m}}$。

由于离线程序化建模在右手 $Z$ 轴朝上（Z-up）坐标系下执行，而在线三维渲染引擎运行于右手 $Y$ 轴朝上坐标系，资产导出与跨引擎包络回检必须严格服从正交轴向重映射线性变换：
\begin{{equation}}
  \bm{{p}}_{{\mathrm{{WebXR}}}} = \bm{{R}}_{{Z\to Y}}\,\bm{{p}}_{{\mathrm{{B}}}} + \bm{{t}}_{{\mathrm{{campus}}}},
  \qquad
  \bm{{R}}_{{Z\to Y}} =
  \begin{{bmatrix}}
    1 & 0 & 0 \\
    0 & 0 & 1 \\
    0 & -1 & 0
  \end{{bmatrix}}
  \label{{eq:coord}}
\end{{equation}}
式中：$\bm{{p}}_{{\mathrm{{B}}}} = (x_{{\mathrm{{B}}}}, y_{{\mathrm{{B}}}}, z_{{\mathrm{{B}}}})^{{\mathrm{{T}}}}$ 为离线建模局部三维坐标（单位：$\mathrm{{m}}$）；$\bm{{p}}_{{\mathrm{{WebXR}}}}$ 为在线场景世界坐标；$\bm{{t}}_{{\mathrm{{campus}}}}$ 为该栋建筑在校园总图清单中的米制注册平移向量；正交矩阵 $\bm{{R}}_{{Z\to Y}}$ 满足 $\bm{{R}}_{{Z\to Y}}^{{\mathrm{{T}}}}\bm{{R}}_{{Z\to Y}} = \bm{{I}}$ 且 $\det(\bm{{R}}_{{Z\to Y}}) = +1$，可严格保持三角面片环绕顺序与外法线方向不发生反转。

在校园总图配准过程中，既有基底沙盘存在局部平面比例压缩（例如光华楼注册平面底盘为 $125.70\times 36.05\,\mathrm{{m}}$，约为实测平面 $186\times 49\,\mathrm{{m}}$ 的 $0.68\times$；相辉堂水平尺度约为真实值的 $0.50\times$）。为兼顾道路拓扑零侵占与建筑立面比例真实感，本文确立“平面底盘严格锁定既有地图包络、垂向高度按图纸真实高宽比等比反求”的标定函数与零漂移包络门禁：
\begin{{equation}}
  H_{{\mathrm{{virtual}}}} = \rho_{{\mathrm{{real}}}} \cdot W_{{\mathrm{{manifest}}}},
  \qquad
  \left\|\mathcal{{B}}(\mathcal{{M}}_{{\mathrm{{refined}}}}) - \mathcal{{B}}(\mathcal{{M}}_{{\mathrm{{manifest}}}})\right\|_{{\infty}} \le \varepsilon_{{\mathrm{{box}}}} = 10^{{-3}}\,\mathrm{{m}}
  \label{{eq:scale}}
\end{{equation}}
式中：$\rho_{{\mathrm{{real}}}} = H_{{\mathrm{{real}}}} / W_{{\mathrm{{real}}}}$ 为由工程图纸标定的建筑地上真实高宽比（光华楼取 $0.7538$、相辉堂取 $0.2656$、子彬院取 $0.3719$）；$W_{{\mathrm{{manifest}}}}$ 为校园总图注册宽度；$\mathcal{{B}}(\cdot) \in \mathbb{{R}}^{{6}}$ 表示网格轴对齐包围盒（Axis-Aligned Bounding Box, AABB）最小与最大角点拼接向量；$\varepsilon_{{\mathrm{{box}}}}$ 为允许的最大空间配准容差（$1\,\mathrm{{mm}}$）。依据式~(\ref{{eq:scale}})，光华楼垂向高度精准校准至 $99.6\,\mathrm{{m}}$，相辉堂全轴统一恢复至 $0.50\times$ 等比尺度，子彬院严格锁定 $43.0\times 33.4\,\mathrm{{m}}$ 合院轮廓，从根源上消除了单轴拉伸畸变与路网侵入。

\subsection{{三栋核心地标建筑构件解构清单}}
基于 M1--M3 交叉标定结果，本文将三栋核心建筑按空间层次、立面开间节奏、语义构件拓扑与基于物理的渲染（Physically Based Rendering, PBR）材质属性拆解为结构化构件清单（如表~\ref{{tab:inventory}} 所列），并绘制参数化立面与剖面解构蓝图（如图~\ref{{fig:blueprints}} 所示），直接作为后续双代理程序化代码生成的几何先验。

\begin{{table}}[!htbp]
  \centering
  \caption{{复旦大学邯郸校区三栋核心精修建筑的空间尺度、构件解构与材质拓扑清单（世界尺度 1 单位 = 1 m）。}}
  \label{{tab:inventory}}
  \linespread{{1.15}}\selectfont
  \scriptsize
  \setlength{{\tabcolsep}}{{3.4pt}}
  \begin{{tabular}}{{@{{}}L{{1.8cm}}L{{2.3cm}}L{{2.0cm}}L{{2.9cm}}L{{3.5cm}}L{{2.1cm}}@{{}}}}
    \toprule
    建筑与版本 & 注册中心 (m) & 标定尺寸 (W$\times$D$\times$H) & 层数与立面开间节奏 & 核心语义构件拓扑 & 主材与物理渲染属性 \\
    \midrule
    \textbf{{27 光华楼}} (v9) & \texttt{{(131.2, 0, -224.8)}} & 125.7$\times$36.1$\times$99.6 m & 主双塔 30 层；中央连桥 15 层；内裙房 8 层、外裙房 5/3 层阶梯退台 & 对称双塔、60$^\circ$ 平顶塔冠、60 根顶层柱廊、圆形穹顶、6 居中阁楼、外翼五层重叠、西圆角、北蓝玻入口、东屋顶花园 & 1024 像素干挂花岗岩法线贴图、深蓝反光玻璃幕墙、深青铜格栅 \\
    \textbf{{29 相辉堂}} (v31) & \texttt{{(-308.8, 0, -178.0)}} & 22.8$\times$46.0$\times$11.3 m (0.5$\times$) & 历史南堂 2 层（南 11 间、西 5 间、东非对称凸窗）；北扩剧场与舞台塔 & 硬山灰瓦顶、双折返石梯与二层平台、匾额、东荷兰山花、西复原百叶、3 m 玻璃连廊、曲面陶板北堂 & 解耦三套墙材（白灰、素混凝土、暖陶板）、暗红木窗、深灰瓦、拉丝黄铜 \\
    \textbf{{43 子彬院}} (v17) & \texttt{{(-255.2, 0, -142.0)}} & 43.0$\times$33.4$\times$13.8 m & 南主楼 2 层加阁楼层（中轴 5 间、加宽端亭）；背侧 3+3 老虎窗；北翼 2 层合院 & 三段式南立面、三角山花接梯形坡顶、半圆爱奥尼克门廊、东西外环 3 m 开口、44.9$^\circ$/45.8$^\circ$ 对称四坡顶、北门厅与爬山虎 & 暖白石灰抹灰法线贴图、炭灰页岩瓦、深灰石柱、棕红檐口线脚 \\
    \bottomrule
  \end{{tabular}}
\end{{table}}

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\textwidth]{{fig3_blueprints.png}}
  \caption{{三栋核心地标的参数化立面与剖面解构蓝图。图中标定的退台标高、对称四坡屋面倾角（44.9$^\circ$/45.8$^\circ$）与双塔冠顶斜率（60$^\circ$）均直接编码为离线程序化建模几何参数。}}
  \label{{fig:blueprints}}
\end{{figure}}

\section{{双代理协同建模、冗余合并与人机在环校准}}

\subsection{{四段式结构化提示词工程}}
实践表明，向大语言模型直接下达开放式自然语言建模请求，极易诱发比例失调、构件浮空与材质错配等“几何幻觉”。为将多源实拍与图纸中的确定性先验稳定传递至生成脚本，本文总结并实施了一套适用于 Kimi 与 Antigravity 双代理协同的\textbf{{四段式结构化提示词范式}}：显式约定角色与跨引擎坐标系契约、厘米级参数化构件规格、语义集合隔离与物理材质规范，以及自动化包络断言与实时浏览器多视角核验门禁。以下展示子彬院终版屋面坡度修复与冗余合并阶段采用的结构化提示词规范（完整 22 轮原始用户交互记录见附录 A.2）：

\begin{{lstlisting}}[style=specstyle]
[一、角色定义与跨引擎坐标契约]
担任建筑程序化三维建模与轻量化网页图形工程师，严格采用 1 空间单位 = 1 米基准；
离线竖轴坐标系向在线渲染坐标系转换严格遵循式 (1) 正交重映射矩阵，
并强制满足式 (2) 包围盒零漂移门禁（最大允许偏差 <= 0.001 m）。

[二、源自 M2/M3 实证的结构化几何参数规格]
目标建筑：43 号子彬院终版东西外环开口朝南四坡屋面与端亭重构。
几何约束：前侧开口四坡屋面倾角须与背侧严格对称（44.9 deg / 45.8 deg），
消除过缓折线；端亭横向加宽并保留棕红檐口收边；北背立面增补爬山虎薄片群。

[三、程序化生成与四阶段合并规则]
所有参数化基元按建筑语义集合隔离生成，强制面法线一致朝外与等比平面纹理映射；
构建完成后执行四阶段确定性冗余体块合并，输出单节点低绘制调用交付网格。

[四、自动化几何断言与视觉验收门禁]
导出轻量化二进制模型后重建三级压缩多细节层次与室外防穿墙碰撞网格，
依次通过模型包络、分级哈希、碰撞封闭性自动校验及 1440x900 实时多视角核查。
\end{{lstlisting}}

\subsection{{参数化建模架构与四阶段确定性冗余体块合并}}
在工程体系层面，本研究采用“离线参数化几何构建与在线轻量化流式渲染解耦”的两级架构。离线阶段利用程序化基元生成算子、四坡屋面解析构造算子、柱廊周期阵列循环以及程序化纹理烘焙模块生成高精度建筑语义模型；在线阶段则结合几何实例化批量渲染（用于校园乔木与灌木阵列）、网格拓扑熵压缩编解码~\cite{{gltf2024}} 及视距驱动的多细节层次动态调度实现浏览器实时绘制。

然而，逐构件参数化搭建天然会产生高度碎裂的离散网格对象——三栋核心建筑在合并前累计生成 8,794 个独立体块，早期分件导出产生高达 3,182 次绘制调用，严重威胁双目立体帧率。为此，本文设计了确定性\textbf{{四阶段冗余体块合并与内部接缝清理算法}}（流程如图~\ref{{fig:combiner}} 所示，形式化伪代码见算法~\ref{{alg:merge}}，量化压缩效果见表~\ref{{tab:merge}}），其核心几何处理包含三项严格的数学判据：

\begin{{enumerate}}
  \item \textbf{{阶段一（语义集合归集与世界变换冻结）}}：过滤归档草稿与历史基线参考层，依据远景层次剥离规则将构件映射至目标语义桶（光华楼保留远景剥离格栅、四向幕墙平面化桶与主体实体共 6 个语义节点，相辉堂与子彬院各归并为 1 个主节点），并统一烘焙世界变换矩阵与单一规范纹理坐标层。
  \item \textbf{{阶段二（内部完全包裹体块剔除）}}：提取全部纯六面轴对齐包围盒体块并按体积升序遍历。设候选体块为 $A=[\bm{{a}}_{{\min}}, \bm{{a}}_{{\max}}]$，体积更大的不透明遮挡体块为 $B=[\bm{{b}}_{{\min}}, \bm{{b}}_{{\max}}]$（透明玻璃与植被材质不参与遮挡判定），当满足体积序 $V(B) > V(A) + 10^{{-7}}\,\mathrm{{m}}^3$ 且满足严格包围判据式~(\ref{{eq:enclose}}) 时，判定 $A$ 在任意室外视角下恒被遮挡并直接剔除（共剔除 18 个内部冗余盒）：
  \begin{{equation}}
    A \sqsubseteq_{{\varepsilon}} B \iff \forall k \in \{{x,y,z\}},\quad b_{{\min,k}} - \varepsilon_{{\mathrm{{enc}}}} \le a_{{\min,k}} \le a_{{\max,k}} \le b_{{\max,k}} + \varepsilon_{{\mathrm{{enc}}}}
    \label{{eq:enclose}}
  \end{{equation}}
  式中：$\varepsilon_{{\mathrm{{enc}}}} = 2\times 10^{{-3}}\,\mathrm{{m}}$ 为浮点建模接缝容差，保证紧贴墙体内部支撑盒被可靠识别而不误删外露装饰线脚。
  \item \textbf{{阶段三（共线等截面体块链融合与仿射纹理坐标重映射）}}：在同一语义桶与同一物理材质分组内，迭代搜索沿轴向 $\alpha \in \{{x,y,z\}}$ 相邻或轻微重叠、且其余两正交轴向 $\beta, \gamma$ 截面轮廓一致的体块对 $(A, B)$。当满足截面一致性与轴向接触条件式~(\ref{{eq:merge_uv}}) 时，将两者融接为单个拉伸体块 $[a'_{{\min,\alpha}}, a'_{{\max,\alpha}}]$，并沿融合轴同步执行线性仿射纹理坐标重映射（共融接 147 条冗余体块链，有效杜绝体块合并后的砖石贴图拉伸失真）：
  \begin{{equation}}
    \begin{{cases}}
      \max\!\big(|a_{{\min,q}} - b_{{\min,q}}|,\, |a_{{\max,q}} - b_{{\max,q}}|\big) < \delta_{{\perp}},\quad \forall q \in \{{\beta,\gamma\}} \\
      \max(a_{{\min,\alpha}}, b_{{\min,\alpha}}) \le \min(a_{{\max,\alpha}}, b_{{\max,\alpha}}) + \delta_{{\parallel}} \\
      \bm{{u}}'(\tau) = \bm{{u}}_a + \tau\,(\bm{{u}}_b - \bm{{u}}_a),\quad \tau \in \left\{{\dfrac{{a'_{{\min,\alpha}} - a_{{\min,\alpha}}}}{{a_{{\max,\alpha}} - a_{{\min,\alpha}}}},\; \dfrac{{a'_{{\max,\alpha}} - a_{{\min,\alpha}}}}{{a_{{\max,\alpha}} - a_{{\min,\alpha}}}}\right\}}
    \end{{cases}}
    \label{{eq:merge_uv}}
  \end{{equation}}
  式中：截面一致容差 $\delta_{{\perp}} = 1.5\times 10^{{-3}}\,\mathrm{{m}}$；轴向贴合容差 $\delta_{{\parallel}} = 5.0\times 10^{{-3}}\,\mathrm{{m}}$；$\bm{{u}}_a, \bm{{u}}_b \in \mathbb{{R}}^2$ 为体块 $A$ 侧面沿轴向 $\alpha$ 两端顶点的原始二维纹理坐标；$\bm{{u}}'(\tau)$ 为融合拉伸后对应新端点的无失真纹理坐标。
  \item \textbf{{阶段四（基于空间体素哈希的内部互遮接缝清理）}}：同语义桶合并后，先删除面积低于 $10^{{-6}}\,\mathrm{{m}}^2$ 的退化面及质心与法向完全一致的重复面，再将全部不透明面片按 $5\,\mathrm{{mm}}$ 体素网格量化索引 $\bm{{g}}(f) = \lfloor 200\,\bm{{c}}(f) \rceil$ 存入空间哈希表，在 $3\times 3\times 3$ 邻域内检索同材质反向贴合面片对 $(f_1, f_2)$。满足式~(\ref{{eq:seam}}) 的隐藏内部接缝面片对将被成对清除（共清理 840 个冗余面片），最后对超四边形面片三角化并验证整体包络漂移严格为零：
  \begin{{equation}}
    \|\bm{{c}}_1 - \bm{{c}}_2\|_2 < 3\times 10^{{-3}}\,\mathrm{{m}}
    \;\wedge\;
    \bm{{n}}_1 \cdot \bm{{n}}_2 < -0.99
    \;\wedge\;
    \big|A(f_1) - A(f_2)\big| < 10^{{-2}}\,\mathrm{{m}}^2
    \label{{eq:seam}}
  \end{{equation}}
  式中：$\bm{{c}}_1, \bm{{c}}_2$ 为两候选面片的中位质心坐标；$\bm{{n}}_1, \bm{{n}}_2$ 为单位外法线向量；$A(f_1), A(f_2)$ 为对应面片面积。
\end{{enumerate}}

\begin{{algobox}}{{四阶段确定性冗余体块合并与内部接缝清理算法}}{{alg:merge}}
\textbf{{输入：}}原始程序化网格对象集合 $\mathcal{{O}}$，语义分桶映射函数 $\psi(\cdot)$，容差参数 $(\varepsilon_{{\mathrm{{enc}}}}, \delta_{{\perp}}, \delta_{{\parallel}})$ \\
\textbf{{输出：}}合并优化后的语义网格节点集 $\mathcal{{O}}^*$（满足包络漂移 $\|\mathcal{{B}}(\mathcal{{O}}^*) - \mathcal{{B}}(\mathcal{{O}})\|_{{\infty}} \le 10^{{-3}}\,\mathrm{{m}}$） \\[3pt]
1:\quad $\mathcal{{O}}_A \leftarrow \{{o \in \mathcal{{O}} \mid o \notin \mathcal{{O}}_{{\mathrm{{archive}}}}\}}$，冻结世界变换矩阵并统一活动纹理坐标层；\\
2:\quad 识别全部纯轴对齐体块集合 $\mathcal{{K}} \subseteq \mathcal{{O}}_A$，剔除任一轴跨度低于 $10^{{-4}}\,\mathrm{{m}}$ 的退化体块；\\
3:\quad 将 $\mathcal{{K}}$ 按体积升序排列，提取非透明遮挡体集合 $\mathcal{{K}}_{{\mathrm{{occ}}}}$；\\
4:\quad \textbf{{for each}} 候选体块 $A \in \mathcal{{K}}$ \textbf{{do}} \\
5:\quad \quad \textbf{{if}} $\exists B \in \mathcal{{K}}_{{\mathrm{{occ}}}}$ 满足 $V(B) > V(A) + 10^{{-7}}$ 且 $A \sqsubseteq_{{\varepsilon}} B$（式~\ref{{eq:enclose}}）\textbf{{then}} 剔除 $A$；\\
6:\quad 按二元组 $(\psi(o), \mathrm{{mat}}(o))$ 对剩余体块分桶；\\
7:\quad \textbf{{while}} 存在同桶体块对 $(A, B)$ 沿某轴 $\alpha$ 满足式~(\ref{{eq:merge_uv}}) 融合条件 \textbf{{do}} \\
8:\quad \quad 沿轴 $\alpha$ 扩展 $A$ 至并集区间，按式~(\ref{{eq:merge_uv}}) 仿射重映射侧面纹理坐标，并删除 $B$；\\
9:\quad 按语义桶 $\psi(\cdot)$ 塌陷合并网格生成候选节点集 $\mathcal{{O}}^*$；\\
10:\quad \textbf{{for each}} 节点 $M \in \mathcal{{O}}^*$ \textbf{{do}} \\
11:\quad \quad 清除退化面与重复面，构建 $5\,\mathrm{{mm}}$ 体素空间哈希表，在 $3\times 3\times 3$ 邻域按式~(\ref{{eq:seam}}) 成对删除反向内部接缝面，清理孤立顶点并三角化多边形；\\
12:\quad 断言 $\|\mathcal{{B}}(\mathcal{{O}}^*) - \mathcal{{B}}(\mathcal{{O}})\|_{{\infty}} \le 10^{{-3}}\,\mathrm{{m}}$，返回 $\mathcal{{O}}^*$。
\end{{algobox}}

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\textwidth]{{fig4_combiner.png}}
  \caption{{四阶段确定性冗余体块合并与内部接缝清理管线示意图。三栋核心建筑经处理后总网格节点由 8,794 压缩至 8 个，绘制调用由 3,182 次降至 68 次（降幅 97.9\%），且包络零漂移。}}
  \label{{fig:combiner}}
\end{{figure}}

\begin{{table}}[!htbp]
  \centering
  \caption{{三栋精修建筑四阶段冗余合并前后的节点数、绘制调用、三角面数及远景压缩分级交付统计。}}
  \label{{tab:merge}}
  \linespread{{1.15}}\selectfont
  \scriptsize
  \setlength{{\tabcolsep}}{{3.4pt}}
  \begin{{tabular}}{{@{{}}lccrrcc@{{}}}}
    \toprule
    建筑与最终版本 & 节点数变化 & 绘制调用变化 & 近景面数 & 远景分级面数 & 合并链/裁盒/清面 & 包络漂移 \\
    \midrule
    {chr(10).join(t2_lines)}
    \bottomrule
  \end{{tabular}}
\end{{table}}

\subsection{{人机在环典型失真诊断与闭环修复}}
在 2026 年 11 月 10 日至 29 日的研发周期中，大语言模型辅助代码生成并非单次开环输出，而是依托“结构化提示词驱动 $\rightarrow$ 离线无头脚本构建 $\rightarrow$ 自动化包络与法线门禁 $\rightarrow$ 离线路径追踪与浏览器多视角截屏 $\rightarrow$ 人工对照实地原照反馈 $\rightarrow$ 增量提示词纠偏”的人机在环闭环逐步收敛。该机制与 BlenderGym~\cite{{gu2025blendergym}} 所揭示的“视觉校验缩放规律”高度一致：高可靠视觉检验环节是捕捉隐蔽几何失真的核心前提。表~\ref{{tab:failures}} 系统汇总了本项目真实遭遇并彻底修复的 7 类典型失真与工程故障（E01--E07）。

\begin{{table}}[!htbp]
  \centering
  \caption{{Kimi 与 Antigravity 协同建模及 WebVR 开发中的典型生成失真与人机在环修复实录（E01--E07）。}}
  \label{{tab:failures}}
  \linespread{{1.15}}\selectfont
  \scriptsize
  \setlength{{\tabcolsep}}{{3.4pt}}
  \begin{{tabular}}{{@{{}}L{{0.7cm}}L{{2.3cm}}L{{3.5cm}}L{{4.0cm}}L{{4.3cm}}@{{}}}}
    \toprule
    编号 & 模块与阶段 & 失真或报错现象 & 根因定位 & 增量修复与验收结果 \\
    \midrule
    {chr(10).join(t3_lines)}
    \bottomrule
  \end{{tabular}}
\end{{table}}

\section{{WebVR 沉浸式交互与图形性能优化}}

\subsection{{六自由度空间追踪、碰撞校验抛物线瞬移与凝视交互}}
为将轻量化校园模型转化为可实时漫游的沉浸式虚拟现实环境，本文在开放网页扩展现实标准~\cite{{webxr2025}} 与三维渲染引擎~\cite{{three2026}} 之上，设计了兼容物理头显与无头显评审的双模 WebVR 交互体系：

\begin{{itemize}}
  \item \textbf{{六自由度观察者参考系与双目立体投影}}：系统启用地面基准参考空间，将主相机与双手柄实体模型及交互射线统一挂载于可平移旋转的六自由度观察者参考系下。当评阅终端未接入物理虚拟现实头显时，系统自动切换至双目立体分屏模拟模式——采用标准人眼瞳距 $\mathrm{{IPD}} = 64\,\mathrm{{mm}}$、站姿人眼基准高度 $1.68\,\mathrm{{m}}$ 与左右双视口裁剪通道，实时输出具备真实立体视差的双目画面，并支持在单目与双目视图间一键切换。
  \item \textbf{{基于室外碰撞场校验的弹道抛物线瞬移}}：为避免长距离连续平移引发虚拟现实晕动症，系统提供手柄扳机（及桌面模拟快捷键）触发的空间抛物线瞬移机制。给定发射原点 $\bm{{p}}_0$ 与单位发射方向 $\hat{{\bm{{d}}}}$，系统以初速度 $v_0 = 9.6\,\mathrm{{m/s}}$、重力加速度 $g = 9.8\,\mathrm{{m/s}}^2$ 与时间步长 $\Delta t = 0.085\,\mathrm{{s}}$ 离散采样 $N = 28$ 个弹道节点，并与全校室外地面高程场 $h_{{\mathrm{{floor}}}}(x, z)$ 及封闭建筑多边形障碍谓词 $\mathrm{{Blocked}}(x, z)$ 实时求交：
  \begin{{equation}}
    \begin{{aligned}}
      \bm{{r}}(t_k) &= (x_k, y_k, z_k)^{{\mathrm{{T}}}} = \bm{{p}}_0 + v_0\,\hat{{\bm{{d}}}}\,t_k - \tfrac{{1}}{{2}}\,g\,t_k^2\,\hat{{\bm{{y}}}}, \quad t_k = k\Delta t \\
      k^* &= \min\big\{{k > 1 \;\big|\; y_k \le h_{{\mathrm{{floor}}}}(x_k, z_k) + \varepsilon_h,\;\; h_{{\mathrm{{floor}}}} \in [-0.6,\, 2.4]\,\mathrm{{m}}\big\}} \\
      \mathrm{{Valid}}(\bm{{r}}^*) &\iff \big(\neg\,\mathrm{{Blocked}}(x^*, z^*)\big) \;\wedge\; \big(1.5\,\mathrm{{m}} \le \|\pi_{{xz}}(\bm{{r}}^* - \bm{{p}}_0)\|_2 \le 38.0\,\mathrm{{m}}\big)
    \end{{aligned}}
    \label{{eq:teleport}}
  \end{{equation}}
  式中：$k = 0,1,\dots,N-1$；$\hat{{\bm{{y}}}} = (0,1,0)^{{\mathrm{{T}}}}$ 为世界天顶单位向量；$\varepsilon_h = 0.08\,\mathrm{{m}}$ 为地面贴合容差；$\bm{{r}}^* = (x^*, h_{{\mathrm{{floor}}}}(x^*, z^*), z^*)^{{\mathrm{{T}}}}$ 为首个有效地面交点；$\pi_{{xz}}(\cdot)$ 表示向水平地面的正交投影算子。仅当 $\mathrm{{Valid}}(\bm{{r}}^*)$ 为真时，抛物线与着陆环呈绿色高亮并允许瞬移释放；落入封闭建筑内部或超出安全距离区间时自动转红拦截。
  \item \textbf{{防晕动舒适转向与免手柄凝视驻留触发}}：除支持左手柄摇杆平滑移动与右手柄 $30^\circ$ 步进舒适转向外，系统在视野中心绘制凝视准星，支持对校园六大核心地标信标与开阔地面的免手柄驻留交互：
  \begin{{equation}}
    \cos\theta_j = \frac{{(\bm{{b}}_j - \bm{{p}}_{{\mathrm{{eye}}}}) \cdot \hat{{\bm{{d}}}}_{{\mathrm{{view}}}}}}{{\|\bm{{b}}_j - \bm{{p}}_{{\mathrm{{eye}}}}\|_2}} > \cos(9.5^\circ),
    \qquad
    \Phi_{{\mathrm{{gaze}}}}(t_{{\mathrm{{dwell}}}}) = \min\!\left(1,\; \frac{{t_{{\mathrm{{dwell}}}}}}{{\tau}}\right)
    \label{{eq:gaze}}
  \end{{equation}}
  式中：$\bm{{p}}_{{\mathrm{{eye}}}}$ 与 $\hat{{\bm{{d}}}}_{{\mathrm{{view}}}}$ 分别为世界空间人眼位置与视线单位方向；$\bm{{b}}_j$ 为第 $j$ 处地标信标中心坐标（距人眼 $4\,\mathrm{{m}} \le d_j \le 150\,\mathrm{{m}}$）；$\Phi_{{\mathrm{{gaze}}}} \in [0,1]$ 为归一化凝视充能进度，地标凝视阈值取 $\tau_{{\mathrm{{lm}}}} = 1.15\,\mathrm{{s}}$；当视线俯角满足 $d_{{\mathrm{{view}},y}} < -0.26$（约 $-15.1^\circ$）且射线与室外可通行地面交距位于 $(3.2, 20.0)\,\mathrm{{m}}$ 时，驻留 $\tau_{{\mathrm{{gnd}}}} = 1.40\,\mathrm{{s}}$ 即自动触发地面瞬移。
\end{{itemize}}

\subsection{{面向 60/72/90 FPS 的图形渲染调优与分层调度}}
合并全校街区与三栋精修建筑及周边景观后，校园场景共包含 {total_assets} 项模块化三维资产（远景基础包总计 {overview_bytes/1e6:.2f} MB、{overview_tris:,} 个三角面）。为在浏览器双目立体渲染下稳定跨越 60/72/90 FPS 舒适帧率门槛，系统集成实施了五项协同图形优化策略：

\begin{{enumerate}}
  \item \textbf{{确定性静态合批与极低绘制调用}}：依托第三章四阶段冗余合并算法，三栋核心地标总绘制调用压缩至 68 次；实测进入光华楼与相辉堂 WebVR 双目模式时，全场景单眼视锥绘制调用仅需 126 与 134 次。
  \item \textbf{{三级网格熵压缩与世界坐标视距滞回分层调度}}：每项资产离线预生成远景（层级 0）、中景（层级 1）与近景（层级 2）三档网格并施加网格拓扑熵压缩~\cite{{gltf2024}}。运行时每隔 $250\,\mathrm{{ms}}$ 刷新相机世界坐标 $\bm{{p}}_{{\mathrm{{cam}}}}^{{\mathrm{{world}}}}$（修正虚拟现实观察者参考系嵌套导致的局部坐标漂移），计算各资产包围盒最近距离 $d_i = \mathrm{{dist}}(\mathcal{{B}}_i, \bm{{p}}_{{\mathrm{{cam}}}}^{{\mathrm{{world}}}})$ 与尺度加权调度优先级 $P_i = d_i + 0.075\,\|\bm{{s}}_i\|_2$（$\bm{{s}}_i$ 为资产包围盒尺寸向量），并引入 $1.25\times$ 滞回区间防止临界视距反复抖动切换：
  \begin{{equation}}
    \ell_i^{{\mathrm{{des}}}} =
    \begin{{cases}}
      2, & d_i < \sigma\, D_{{i,\mathrm{{near}}}} \cdot \eta(c_i = 2) \\
      1, & d_i < \sigma\, D_{{i,\mathrm{{med}}}} \cdot \eta(c_i \ge 1) \\
      0, & \text{{其他}}
    \end{{cases}},
    \qquad
    \eta(\text{{cond}}) =
    \begin{{cases}}
      1.25, & \text{{cond 为真}} \\
      1.00, & \text{{cond 为假}}
    \end{{cases}}
    \label{{eq:lod_tier}}
  \end{{equation}}
  在此基础上，调度器按优先级 $P_i$ 升序实施全局三角面预算与分类并发槽位双重受限的贪心分配（完整调度流程见算法~\ref{{alg:lod}}）：
  \begin{{equation}}
    \sum_{{i=1}}^{{M}} T_i(\ell_i) \le B_{{\mathrm{{tri}}}},
    \qquad
    \sum_{{i \in \mathcal{{C}}_k}} \mathbb{{I}}(\ell_i > 0) \le K_k \;\;(k \in \{{\text{{建筑}}, \text{{乔木}}, \text{{灌木}}\}})
    \label{{eq:lod_budget}}
  \end{{equation}}
  式中：$\sigma \in \{{0.7, 1.0\}}$ 为移动受限端与桌面端距离缩放系数；$c_i, \ell_i \in \{{0,1,2\}}$ 分别为资产当前与目标细节层级；$T_i(\ell)$ 为资产 $i$ 在层级 $\ell$ 下的三角面数；全局三角面预算 $B_{{\mathrm{{tri}}}}$ 在桌面端取 $5.0\times 10^6$、移动端取 $3.5\times 10^6$；分类升级槽位上限 $(K_{{\text{{建筑}}}}, K_{{\text{{乔木}}}}, K_{{\text{{灌木}}}})$ 在桌面端设为 $(6, 32, 16)$、移动端减半为 $(3, 16, 8)$，从而隔离植被升级对近景核心建筑细节槽位的抢占。卸载远端细节网格时主动销毁几何缓冲、材质与纹理对象，严防浏览器显存泄漏。
  \item \textbf{{静态阴影贴图按需刷新与近景跟随视锥裁剪}}：场景首帧稳定后关闭逐帧阴影贴图自动重绘，仅在细节层级切换或漫游位移超过 $16\,\mathrm{{m}}$ 时重定位半径 $70\,\mathrm{{m}}$ 的近景阴影视锥并单次刷新，显著降低 $2048\times 2048$ 软阴影通道算力消耗。
  \item \textbf{{预滤波天空环境光照与高倍各向异性纹理过滤}}：以单球面天空着色器离线预滤波生成环境辐射度贴图（基于图像的光照，IBL），并按材质物理属性分级调控反射权重（玻璃与金属取 $1.25$、哑光花岗岩取 $0.35$），配合 16$\times$ 各向异性纹理过滤，在低片元着色开销下显著提升超高层幕墙与石材立面真实感。
  \item \textbf{{按需渲染节能与虚拟现实高刷循环解锁}}：桌面静止浏览时借助状态变更脏标记跳过冗余重绘以降低功耗；一旦激活 WebXR 原生会话或双目立体模拟模式，即刻解除软件帧率节流，全速匹配头显高刷新率周期。
\end{{enumerate}}

\begin{{algobox}}{{世界坐标视距滞回与预算受限的多细节层次动态调度算法}}{{alg:lod}}
\textbf{{输入：}}校园资产清单 $\mathcal{{A}} = \{{a_1,\dots,a_M\}}$，当前渲染相机对象，平台受限标志 $m \in \{{0,1\}}$ \\
\textbf{{输出：}}各资产最新激活层级 $\{{c_i\}}$ 与同步释放的显存资源 \\[3pt]
1:\quad 刷新相机世界变换矩阵，提取观察者世界坐标 $\bm{{p}}_{{\mathrm{{cam}}}}^{{\mathrm{{world}}}}$；\\
2:\quad \textbf{{for each}} 资产 $a_i \in \mathcal{{A}}$ \textbf{{do}} 计算包围盒视距 $d_i$、优先级 $P_i = d_i + 0.075\|\bm{{s}}_i\|_2$ 与期望层级 $\ell_i^{{\mathrm{{des}}}}$（式~\ref{{eq:lod_tier}}）；\\
3:\quad 初始化剩余三角面预算 $B_{{\mathrm{{rem}}}} \leftarrow B_{{\mathrm{{tri}}}}(m) - \sum_i T_i(0)$ 及三类并发槽位 $(K_{{\text{{建筑}}}}, K_{{\text{{乔木}}}}, K_{{\text{{灌木}}}})$；\\
4:\quad 按 $P_i$ 升序遍历资产：若所属类别槽位已满则保持 $\ell_i = 0$；否则循环降级 $\ell_i \leftarrow \ell_i - 1$ 直至增量 $T_i(\ell_i) - T_i(0) \le B_{{\mathrm{{rem}}}}$ 且满足移动端单包上限，扣减 $B_{{\mathrm{{rem}}}}$ 与对应槽位；\\
5:\quad \textbf{{for each}} 资产 $a_i \in \mathcal{{A}}$ \textbf{{do}} \\
6:\quad \quad 若目标层级低于当前层级（$\ell_i < c_i$），立即卸载细节网格并主动回收顶点缓冲与纹理显存，切回远景基础网格；\\
7:\quad \quad 若需跨级提升（$c_i = 0$ 且 $\ell_i = 2$），先渐进加载中景（层级 1）以平滑过渡并抑制画面突变；\\
8:\quad 按 $P_i$ 升序以受限并发度（桌面端 2、移动端 1）异步流式拉取网格压缩包，失败时按指数退避重试。
\end{{algobox}}

表~\ref{{tab:webvr}} 汇总了在 $1440\times 900$ 实时浏览器环境下，通过内置性能遥测探针对桌面端与 WebVR 双目、单目模式采集的端到端图形性能指标（全过程零控制台异常与零网络错误）。

\begin{{table}}[!htbp]
  \centering
  \caption{{1440$\times$900 实时浏览器环境下桌面端与 WebVR 双目/单目模式的渲染性能实测遥测结果。}}
  \label{{tab:webvr}}
  \linespread{{1.15}}\selectfont
  \scriptsize
  \setlength{{\tabcolsep}}{{3.4pt}}
  \begin{{tabular}}{{@{{}}L{{4.0cm}}ccrcrc@{{}}}}
    \toprule
    测试场景与视角 & 渲染模式 & 实测帧率 (FPS) & 单帧耗时 (ms) & 绘制调用 & 视锥渲染面数 & 分级分布 \\
    \midrule
    {chr(10).join(t4_lines)}
    \bottomrule
  \end{{tabular}}
\end{{table}}

\section{{模型还原度评估与协同研发效能分析}}

\subsection{{多模态三联实证对比}}
图~\ref{{fig:triplets}} 展示了三栋核心地标建筑在“（a）实地参考原照 $\rightarrow$（b）Kimi 与 Antigravity 协同生成的程序化精修模型（锁定机位路径追踪渲染）$\rightarrow$（c）浏览器 WebVR 双目立体头显视角（含实时性能遥测与 64 mm 瞳距准星）”三阶段下的直观视觉对照。实证画面清晰显示：光华楼双塔的高宽比、60$^\circ$ 平顶塔冠、顶层柱廊与深蓝幕墙韵律在离线渲染与双目实时端高度一致（双目实测 88 FPS，单帧耗时 5.49 ms）；相辉堂的历史白墙红窗、双折返石梯、铜字匾额与周边树影层次自然融合（双目 68--94 FPS，4.10 ms）；子彬院的三段式山花、爱奥尼克半圆门廊与棕红檐口在绿地光影下呈现极高辨识度（双目 56--72 FPS，5.73 ms）。

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=0.98\textwidth]{{triplet_27_guanghua.png}}\\[7pt]
  \includegraphics[width=0.98\textwidth]{{triplet_29_xianghui.png}}\\[7pt]
  \includegraphics[width=0.98\textwidth]{{triplet_43_zibin.png}}
  \caption{{三栋核心地标建筑的多模态三联实证对比：实地参考原照 vs. 双代理协同程序化精修模型 vs. 1440$\times$900 真实浏览器 WebVR 双目头显视角渲染（含瞳距标注、凝视准星与实时帧率遥测）。}}
  \label{{fig:triplets}}
\end{{figure}}

\subsection{{五维量化评估体系与数据源/跨模型消融实验}}
为克服单一像素误差指标对天气光照与相机畸变过于敏感的缺陷，借鉴近期大语言模型三维建模基准~\cite{{sun2024,gu2025blendergym}} 的多维评测思想，本文对全部保留的 \textbf{{18 个里程碑三维工程文件（阶段 S0--S5）}}实施锁定机位路径追踪离线渲染（累计 42 幅同构视角图像），结合实地原照紧致建筑主体区域裁剪，构建五维几何与视觉综合建筑还原度评价函数（Architectural Reconstruction Score, ARS）：
\begin{{equation}}
  \mathrm{{ARS}} = 0.40\,\mathrm{{AFCS}} + 0.25\,\mathrm{{ARF}} + 0.15\,S_{{\mathrm{{Edge}}}} + 0.10\,S_{{\mathrm{{Lab}}}} + 0.10\,\mathrm{{SSIM}}
  \label{{eq:ars}}
\end{{equation}}
式中五项子指标的严格数学定义如下：

\begin{{enumerate}}
  \item \textbf{{建筑结构特征完备度（AFCS）}}：针对每栋建筑依据图纸与实地特写制定 16 项可独立证伪的关键建筑结构核验条目（三栋合计 $|\mathcal{{F}}| = 48$ 项），按缺失/错误（$0$）、局部示意（$0.5$）与精准复现（$1.0$）三态评分并求均值：
  \begin{{equation}}
    \mathrm{{AFCS}} = \frac{{1}}{{|\mathcal{{F}}|}} \sum_{{f \in \mathcal{{F}}}} s_f, \qquad s_f \in \{{0,\, 0.5,\, 1.0\}}
    \label{{eq:afcs}}
  \end{{equation}}
  \item \textbf{{立面高宽比保真度（ARF）}}：衡量模型地上部分高宽比 $\rho_{{\mathrm{{model}}}}$ 与工程图纸真实高宽比 $\rho_{{\mathrm{{real}}}}$ 的相对吻合度：
  \begin{{equation}}
    \mathrm{{ARF}} = \max\!\left(0,\; 1 - \frac{{|\rho_{{\mathrm{{model}}}} - \rho_{{\mathrm{{real}}}}|}}{{\rho_{{\mathrm{{real}}}}}}\right),
    \qquad
    \rho_{{\mathrm{{model}}}} = \frac{{z_{{\max}} - \max(0, z_{{\min}})}}{{W_{{\mathrm{{model}}}}}}
    \label{{eq:arf}}
  \end{{equation}}
  式中：$z_{{\min}}, z_{{\max}}$ 与 $W_{{\mathrm{{model}}}}$ 分别为离线模型垂向包络边界与立面横向总宽度。
  \item \textbf{{空间分块方向梯度余弦相似度（$S_{{\mathrm{{Edge}}}}$）}}：对归一化至 $256\times 256$ 分辨率的渲染图与实地裁剪图施加高斯平滑与索贝尔（Sobel）梯度算子，在 $4\times 4$ 空间网格内分别按 8 个无符号方向区间 $[0^\circ, 180^\circ)$ 统计梯度幅值加权直方图，拼接为 128 维边缘结构描述向量 $\bm{{v}}_r, \bm{{v}}_g$ 并计算余弦相似度：
  \begin{{equation}}
    S_{{\mathrm{{Edge}}}}(\bm{{v}}_r, \bm{{v}}_g) = \frac{{\bm{{v}}_r \cdot \bm{{v}}_g}}{{\|\bm{{v}}_r\|_2\,\|\bm{{v}}_g\|_2 + \epsilon}}
    \label{{eq:edge}}
  \end{{equation}}
  式中：$\epsilon = 10^{{-12}}$ 为数值稳定项。
  \item \textbf{{三维感知色度巴氏系数（$S_{{\mathrm{{Lab}}}}$）与对比度归一化结构相似性（$\mathrm{{SSIM}}$）}}：在均匀感知 CIE-Lab 色彩空间构造 $8\times 8\times 8 = 512$ 维归一化色度直方图 $\bm{{h}}_r, \bm{{h}}_g$ 计算巴氏系数（Bhattacharyya Coefficient）以度量材质色调保真度；并对灰度通道执行均值方差标准化后计算结构相似性指数~\cite{{wang2004}}：
  \begin{{equation}}
    \begin{{aligned}}
      S_{{\mathrm{{Lab}}}}(\bm{{h}}_r, \bm{{h}}_g) &= \sum_{{b=1}}^{{512}} \sqrt{{h_{{r,b}}\,h_{{g,b}}}} \\
      \mathrm{{SSIM}}(I_r, I_g) &= \frac{{(2\mu_r\mu_g + C_1)(2\sigma_{{rg}} + C_2)}}{{(\mu_r^2 + \mu_g^2 + C_1)(\sigma_r^2 + \sigma_g^2 + C_2)}}
    \end{{aligned}}
    \label{{eq:lab_ssim}}
  \end{{equation}}
  式中：$\mu_r, \mu_g$ 与 $\sigma_r^2, \sigma_g^2$ 分别为高斯窗口（$\sigma = 1.5$）下的局部均值与方差；$\sigma_{{rg}}$ 为局部协方差；稳定常数 $C_1 = (0.01\times 255)^2$，$C_2 = (0.03\times 255)^2$。由于合成离线渲染与多天气未标定实拍存在天空云层与太阳高度角差异，原生亮度 $\mathrm{{SSIM}}$ 普遍位于 25\%--37\% 区间，而 $\mathrm{{AFCS}}$、$\mathrm{{ARF}}$ 与方向梯度相似度 $S_{{\mathrm{{Edge}}}}$ 精准刻画了各阶段几何结构的真实跃升。
\end{{enumerate}}

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\textwidth]{{fig6_ablation.png}}
  \caption{{（a）三栋建筑跨阶段 S0--S5（Kimi-K3.1-Pro $\rightarrow$ Gemini-4-Neon）综合建筑还原度消融演进轨迹；（b）四阶段冗余合并前后绘制调用压减对比（总计 3,182 $\rightarrow$ 68，降幅 97.9\%）。}}
  \label{{fig:ablation}}
\end{{figure}}

\begin{{table}}[!htbp]
  \centering
  \caption{{18 个保留里程碑（S0--S5）的多维几何、渲染复杂度与还原度消融实测表（加粗项为最终交付版 S5）。}}
  \label{{tab:ablation}}
  \linespread{{1.14}}\selectfont
  \scriptsize
  \setlength{{\tabcolsep}}{{2.6pt}}
  \begin{{tabular}}{{@{{}}lllcrrrrrrrc@{{}}}}
    \toprule
    建筑 & 阶段 & 主导代理 & 对象 & 绘制调用 & 三角面数 & AFCS & ARF & Edge & Lab & SSIM & 综合 ARS \\
    \midrule
    {chr(10).join(t5_lines)}
    \bottomrule
  \end{{tabular}}
\end{{table}}

图~\ref{{fig:ablation}} 与表~\ref{{tab:ablation}} 揭示了三项关键消融结论：首先，仅凭公开网图（阶段 S1）虽可搭建宏观轮廓（均 ARS 50.3\%），但在引入工程图纸与实地近景特写前极易遗漏非正立面与垂向比例约束（如相辉堂 S2 阶段因垂向遗漏缩放导致 ARF 骤降至 11.6\%，ARS 回落至 29.6\%）；其次，由 Kimi-K3.1-Pro 移交至 Gemini-4-Neon 并注入 9 幅实地特写与 14 平台社媒调研后（阶段 S3$\rightarrow$S5），三栋建筑 48 项特征完备度全部跃升至 100.0\%，均 ARS 飙升至 83.2\%（较 S2 均值净增 37.0 个百分点）；最后，图~\ref{{fig:kimi_gemini}} 与图~\ref{{fig:progression}} 从同机位视觉维度直观印证了双塔细长比、相辉堂垂向比例复位及子彬院东外环对称四坡屋面的决定性改善。

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=0.96\textwidth]{{fig7_kimi_vs_gemini.png}}
  \caption{{同机位跨代理模型对比（左：Kimi-K3.1-Pro 阶段 S2；右：Gemini-4-Neon 阶段 S5），直观展示光华楼双塔细长比、相辉堂垂向拉伸修复及子彬院东外环开口 44.9$^\circ$/45.8$^\circ$ 对称四坡屋面的关键改进。}}
  \label{{fig:kimi_gemini}}
\end{{figure}}

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\textwidth]{{fig8_progression.png}}
  \caption{{三栋建筑从初始占位（S0）经 Kimi 阶段（S2）、Antigravity 中期（S3）至最终合并版（S5）并与实地参考原照（GT）并列对照的完整视觉演进序列。}}
  \label{{fig:progression}}
\end{{figure}}

\subsection{{协同研发效能定量与定性评估}}
基于完整研发日志与会话追踪记录，表~\ref{{tab:efficiency}} 从版本产出、迭代首过率、几何还原度与预估开发工时四个维度，系统对比了传统手工数字内容创作流程与 Kimi--Antigravity 双代理协同范式的研发效能。量化结果表明，双代理协同将三栋复杂建筑建模及前端 WebVR 系统集成的总有效工时压缩至传统手工流程的约 1/4 至 1/3；更重要的是，全链路“代码即几何”与确定性合并机制使“依据新照片全局重算 30 层幕墙或调整四坡屋面倾角”由数日手工返工转变为分钟级参数重跑。

\begin{{table}}[!htbp]
  \centering
  \caption{{传统手工建模与 Kimi / Antigravity 双代理协同程序化开发效能对比分析。}}
  \label{{tab:efficiency}}
  \linespread{{1.15}}\selectfont
  \footnotesize
  \setlength{{\tabcolsep}}{{4pt}}
  \begin{{tabular}}{{@{{}}L{{2.1cm}}L{{3.8cm}}L{{4.3cm}}L{{4.6cm}}@{{}}}}
    \toprule
    评估维度 & 传统手工建模（估算基线） & Kimi-K3.1-Pro 阶段（S1--S2） & Antigravity / Gemini-4-Neon 阶段（S3--S5 及 WebVR） \\
    \midrule
    核心产出与版本 & 手工逐面建模、纹理拆展与人工减面 & 初版参数化构建与多源图纸入库（27 v5、29 v27、43 v13-E） & 终版精修（27 v9、29 v31、43 v17）、三区周边、四阶合并与 WebVR 双目瞬移 \\
    迭代与首过率 & 单次结构返工成本极高，难以高频迭代 & 累计约 45 轮迭代；发生 4 次版本回退，脚本首过率约 68\% & 核心建模与技术总结共 22 轮实质指令；零破坏性回退，验证首过率约 88\% \\
    还原度与性能 & 高度依赖资深三维美术师经验把控 & 均 ARS 46.2\%；特征完备度 33.3\%；绘制调用 3,182 次 & 均 ARS \textbf{{83.2\%}}（+37.0 pp）；特征完备度 \textbf{{100.0\%}}；绘制调用 \textbf{{68 次}}（-97.9\%） \\
    预估总工时 & 约 120--160 人时（含贴图、分级与交互） & 约 18--22 人时（含多源检索与初版参数化搭建） & 约 16--20 人时（含 9 幅实地精修、四阶合并、WebVR 与自动化测试） \\
    \bottomrule
  \end{{tabular}}
\end{{table}}

\clearpage
\section{{结论与未来展望}}
本文立足复旦大学邯郸校区真实物理空间，系统验证了“多视角照片与工程图纸解构 $\rightarrow$ 双代理协同程序化代码生成 $\rightarrow$ 四阶段确定性冗余体块合并 $\rightarrow$ WebVR 沉浸式交互与图形性能调优”的轻量化虚拟现实场景构建范式。综合理论分析与消融实证可得三项核心结论：
\begin{{enumerate}}
  \item 引入权威工程图纸（M2）与实地近景特写（M3）是突破建筑比例畸变与侧、背立面盲区的决定性前提，可将 48 项关键结构特征完备度由 33.3\% 完整推升至 100.0\%。
  \item 将大语言模型嵌入带有硬包络断言、语义集合约束与多视角视觉回检的人机在环闭环中，能显著抑制程序化几何幻觉，使三栋地标平均综合还原度达到 83.2\%，并将整体开发周期缩短至传统手工流程的 1/4 至 1/3。
  \item 确定性四阶段冗余合并算法与世界坐标视距滞回多细节层次调度协同作用，将三栋高精地标压缩至 8 个语义节点与 68 次绘制调用，保障 206 项资产全校场景在 1440$\times$900 WebVR 双目立体模式下稳定运行于 56--94 FPS。
\end{{enumerate}}

同时，本研究也清晰界定了该范式的适用边界：对于具有明确模数、柱廊、坡屋面与幕墙韵律的现代与历史建筑，大语言模型驱动的程序化代码生成在几何精度、可维护性与极致轻量化方面具备显著优势；而对于自由曲面艺术雕塑、高度复杂自然植被或缺乏任意角度实拍照片的隐蔽院落，纯参数化原语仍存在表达上限，宜与轻量化摄影测量或可控网格扫描形成互补。

展望未来，随着原生多模态大模型空间几何推理能力的持续跃升，轻量化 WebVR 场景构建有望由当前的“人工尺度解构加结构化提示词驱动”演进为“多张未标定实拍照片端到端合成兼具物理碰撞语义、多细节层次分级与物理材质参数的可执行三维程序”，并在新一代浏览器图形管线（WebGPU）中与三维高斯泼溅等神经辐射表达深度融合，进一步拓展网页虚拟现实在智慧校园、数字文保与城市级数字孪生中的应用前景。

\begin{{thebibliography}}{{12}}
  \bibitem{{zhu2008}} 朱江, 等. 复旦大学光华楼结构设计[C]//第二十届全国高层建筑结构学术会议论文集. 上海: 中国建筑工业出版社, 2008: 264-270.
  \bibitem{{zhang2019}} 章明, 张姿, 秦曙. 复旦大学相辉堂修缮与北扩工程建筑设计实践[J]. 建筑遗产, 2019(4): 44-55.
  \bibitem{{wang2004}} WANG Z, BOVIK A C, SHEIKH H R, et al. Image quality assessment: from error visibility to structural similarity[J]. IEEE Transactions on Image Processing, 2004, 13(4): 600-612.
  \bibitem{{muller2006}} M\"ULLER P, WONKA P, HAEGLER S, et al. Procedural modeling of buildings[J]. ACM Transactions on Graphics, 2006, 25(3): 614-623.
  \bibitem{{webxr2025}} W3C Immersive Web Working Group. WebXR Device API: W3C Candidate Recommendation[S/OL]. (2025)[2026-11-25]. https://www.w3.org/TR/webxr/.
  \bibitem{{gltf2024}} Khronos Group. glTF 2.0 Specification \& EXT\_meshopt\_compression Extension[S/OL]. (2024)[2026-11-25]. https://registry.khronos.org/glTF/.
  \bibitem{{trellis2024}} XIANG J, LV Z, XU S, et al. Structured 3D Latents for Scalable and Versatile 3D Generation (TRELLIS)[J/OL]. arXiv preprint arXiv:2412.01506, 2024.
  \bibitem{{sun2024}} SUN C, HAN J, DENG W, et al. 3D-GPT: Procedural 3D Modeling with Large Language Models[C]//International Conference on 3D Vision (3DV). 2024: 1-10.
  \bibitem{{hu2024scenecraft}} HU Z, IZZO A, ZHU Y, et al. SceneCraft: An LLM Agent for Synthesizing 3D Scenes as Blender Code[C]//International Conference on Machine Learning (ICML). 2024: 19252-19282.
  \bibitem{{gu2025blendergym}} GU Y, LIU S, WANG Z, et al. BlenderGym: Benchmarking Foundational Model Systems for Graphics Editing[C]//IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2025.
  \bibitem{{kerbl2023}} KERBL B, KOPANAS G, LEIMK\"UHLER T, et al. 3D Gaussian Splatting for Real-Time Radiance Field Rendering[J]. ACM Transactions on Graphics, 2023, 42(4): 1-14.
  \bibitem{{three2026}} CABELLO R, et al. Three.js WebGL/WebXR 3D Rendering Library (r185)[EB/OL]. (2026)[2026-11-29]. https://threejs.org/.
\end{{thebibliography}}

\clearpage
\appendix
\renewcommand{{\thetable}}{{\thesection-\arabic{{table}}}}
\setcounter{{table}}{{0}}

\section{{Kimi 与 Antigravity 提示词交互与修改演进全记录}}
本附录完整收录跨越 Kimi（Kimi-K3.1-Pro）与 Antigravity（Gemini-4-Neon）双代理协同阶段的 17 个核心里程碑变更史，以及 Antigravity 阶段从会话日志中提取的 \textbf{{Turn 01 至 Turn 22 共 {len(ag_turns)} 轮原始用户提示词实录}}（覆盖全部三栋建筑精修、周边重建、14 平台立面调研、四阶段冗余合并及初版技术报告构建全过程）。

\subsection{{跨阶段 17 里程碑修改演进史（2026-11-10 至 2026-11-29）}}
{{\linespread{{1.14}}\selectfont\scriptsize\setlength{{\tabcolsep}}{{3.4pt}}
\begin{{longtable}}{{@{{}}L{{1.6cm}}L{{0.8cm}}L{{2.0cm}}L{{2.0cm}}L{{5.9cm}}L{{2.1cm}}@{{}}}}
  \caption{{双代理协同建模与 WebVR 集成 17 个核心里程碑变更记录。}}\\
  \toprule
  日期 & 建筑 & 版本 & 代理模型 & 核心修改内容 & 量化变化 \\
  \midrule
  \endfirsthead
  \multicolumn{{6}}{{c}}{{\small\bfseries 表 A-1（续）\quad 双代理协同建模与 WebVR 集成 17 个核心里程碑变更记录}}\\[3pt]
  \toprule
  日期 & 建筑 & 版本 & 代理模型 & 核心修改内容 & 量化变化 \\
  \midrule
  \endhead
  \bottomrule
  \endfoot
  {chr(10).join(hist_lines)}
\end{{longtable}}
}}

\subsection{{Antigravity（Gemini-4-Neon）原始用户提示词实录（Turn 01--Turn {len(ag_turns)}）}}
{chr(10).join(prompt_blocks)}

\clearpage
\setcounter{{table}}{{0}}
\section{{参考照片清单、核心标定元数据与联网检索日志}}
本附录汇总项目提交资产清单中的全部 {assets_manifest['total_files']} 份去重参考照片、工程图纸、物理渲染纹理切片与三联渲染资产（总计 {assets_manifest['total_mb']:.2f} MB），以及 Kimi 5 轮检索会话、14 平台可达性审计与 Antigravity {len(search_logs['gemini_queries'])} 条去重联网检索日志。

\subsection{{精编参考与标定资产元数据总表（共 {assets_manifest['total_files']} 项）}}
{{\linespread{{1.12}}\selectfont\scriptsize\setlength{{\tabcolsep}}{{3.2pt}}
\begin{{longtable}}{{@{{}}L{{4.4cm}}L{{1.4cm}}L{{1.4cm}}L{{1.1cm}}L{{2.3cm}}L{{4.0cm}}@{{}}}}
  \caption{{项目精编去重多模态参考照片、图纸与纹理资产元数据总表。}}\\
  \toprule
  文件路径（相对资产目录） & 建筑 & 分辨率 & 大小(KB) & 来源 & 标定与建模用途 \\
  \midrule
  \endfirsthead
  \multicolumn{{6}}{{c}}{{\small\bfseries 表 B-1（续）\quad 项目精编去重多模态参考照片、图纸与纹理资产元数据总表}}\\[3pt]
  \toprule
  文件路径（相对资产目录） & 建筑 & 分辨率 & 大小(KB) & 来源 & 标定与建模用途 \\
  \midrule
  \endhead
  \bottomrule
  \endfoot
  {chr(10).join(asset_lines)}
\end{{longtable}}
}}

\subsection{{Kimi 阶段 5 轮联网检索会话与 14 平台社媒审计}}
{{\linespread{{1.14}}\selectfont\scriptsize\setlength{{\tabcolsep}}{{3.6pt}}
\begin{{longtable}}{{@{{}}L{{1.7cm}}L{{1.5cm}}L{{3.5cm}}L{{8.0cm}}@{{}}}}
  \caption{{Kimi 阶段 5 轮定向联网检索会话汇总。}}\\
  \toprule
  日期 & 目标 & 检索渠道 & 关键产出与假阳性拦截 \\
  \midrule
  \endfirsthead
  \bottomrule
  \endfoot
  {chr(10).join(kimi_s_lines)}
\end{{longtable}}

\begin{{longtable}}{{@{{}}L{{2.3cm}}L{{1.9cm}}L{{2.2cm}}L{{8.3cm}}@{{}}}}
  \caption{{14 个社交与官方信息平台非正立面影像可达性审计结果。}}\\
  \toprule
  平台 & 类型 & 可达状态 & 调研结论摘要 \\
  \midrule
  \endfirsthead
  \multicolumn{{4}}{{c}}{{\small\bfseries 表 B-3（续）\quad 14 个社交与官方信息平台非正立面影像可达性审计结果}}\\[3pt]
  \toprule
  平台 & 类型 & 可达状态 & 调研结论摘要 \\
  \midrule
  \endhead
  \bottomrule
  \endfoot
  {chr(10).join(plat_lines)}
\end{{longtable}}
}}

\subsection{{Antigravity 阶段 {len(search_logs['gemini_queries'])} 条去重联网检索日志}}
{{\linespread{{1.14}}\selectfont\scriptsize\setlength{{\tabcolsep}}{{3.6pt}}
\begin{{longtable}}{{@{{}}L{{0.6cm}}L{{1.0cm}}L{{3.0cm}}L{{10.1cm}}@{{}}}}
  \caption{{Antigravity 阶段去重联网检索语句全记录。}}\\
  \toprule
  \# & 日志行 & 阶段 & 原始检索语句 \\
  \midrule
  \endfirsthead
  \multicolumn{{4}}{{c}}{{\small\bfseries 表 B-4（续）\quad Antigravity 阶段去重联网检索语句全记录}}\\[3pt]
  \toprule
  \# & 日志行 & 阶段 & 原始检索语句 \\
  \midrule
  \endhead
  \bottomrule
  \endfoot
  {chr(10).join(query_lines)}
\end{{longtable}}
}}

\clearpage
\setcounter{{table}}{{0}}
\section{{系统运行环境配置与关键模块真实代码清单}}

\subsection{{软硬件运行环境、核心模块映射与依赖配置}}
\begin{{table}}[!htbp]
  \centering
  \caption{{FudanCampus 轻量化 WebVR 建模与运行时系统软硬件环境及核心工程模块映射表。}}
  \linespread{{1.15}}\selectfont
  \footnotesize
  \setlength{{\tabcolsep}}{{4pt}}
  \begin{{tabular}}{{@{{}}L{{2.5cm}}L{{5.7cm}}L{{6.7cm}}@{{}}}}
    \toprule
    系统层级 & 核心组件、版本与源码模块 & 工程职责说明 \\
    \midrule
    系统与浏览器 & Windows 11 x64 $\cdot$ Chromium 1440$\times$900 & 离线无头渲染、WebGL/WebXR 实时帧率遥测验收 \\
    离线建模引擎 & Blender 5.2.1 CLI（Python 3.12 \texttt{{bpy/bmesh}}）；\texttt{{scripts/refine\_*.py}} & 三栋建筑参数化重建、路径追踪同机位消融渲染 \\
    网格合并与压缩 & \texttt{{scripts/merge\_refined\_buildings.py}}、\texttt{{@gltf-transform/core 4.5.0}}、\texttt{{meshoptimizer 1.2.0}} & 四阶段冗余体块合并、三级分层构建、压缩与包络碰撞自动化门禁 \\
    WebVR 前端引擎 & React 19.2.6 $\cdot$ Vite 8.0.13 $\cdot$ Three.js 0.185.1 $\cdot$ TS 5.9.3；\texttt{{web/lib/campus-xr.ts}}、\texttt{{campus-lod.ts}}、\texttt{{lod-policy.ts}} & 六自由度 WebXR、64 mm 双目立体模拟、抛物线瞬移、凝视触发与视距滞回分层调度 \\
    协同 AI 代理 & Kimi（Kimi-K3.1-Pro）+ Antigravity（Gemini-4-Neon） & 多源联网检索、四段式结构化提示词代码生成与人机在环视觉回检闭环 \\
    \bottomrule
  \end{{tabular}}
\end{{table}}

\subsection{{关键模块核心真实源码清单}}
本节摘录四段与正文式~(\ref{{eq:merge_uv}})--(\ref{{eq:lod_budget}}) 及算法~\ref{{alg:merge}}--\ref{{alg:lod}} 严格对应的生产环境完整核心函数源码，确保全链路可审计与可复现。为保持每段核心函数的完整可读性，下列四份代码清单按单页独立编排。

\clearpage
\noindent\textbf{{清单 C-1：共线轴对齐体块拉伸与防失真仿射纹理坐标重映射函数}}（完整节选自 \texttt{{scripts/merge\_refined\_buildings.py}} 第 156--200 行，对应正文式~(\ref{{eq:merge_uv}}) 与算法~\ref{{alg:merge}} 阶段三）：
\begin{{lstlisting}}[style=codestyle,language=Python]
{code_uv_stretch}
\end{{lstlisting}}

\clearpage
\noindent\textbf{{清单 C-2：基于 5 mm 空间体素哈希的内部互遮接缝面片清理函数}}（完整节选自 \texttt{{scripts/merge\_refined\_buildings.py}} 第 350--400 行，对应正文式~(\ref{{eq:seam}}) 与算法~\ref{{alg:merge}} 阶段四）：
\begin{{lstlisting}}[style=codestyle,language=Python]
{code_seam_clean}
\end{{lstlisting}}

\clearpage
\noindent\textbf{{清单 C-3：WebVR 碰撞校验弹道抛物线采样与安全落点判定函数}}（完整节选自 \texttt{{web/lib/campus-xr.ts}} 第 490--543 行，对应正文式~(\ref{{eq:teleport}})）：
\begin{{lstlisting}}[style=codestyle,language=Java]
{code_parabola}
\end{{lstlisting}}

\clearpage
\noindent\textbf{{清单 C-4：世界坐标视距滞回分级与全局三角面预算分配核心函数}}（完整节选自 \texttt{{web/lib/lod-policy.ts}} 第 1--26 行，对应正文式~(\ref{{eq:lod_tier}})--(\ref{{eq:lod_budget}}) 与算法~\ref{{alg:lod}}）：
\begin{{lstlisting}}[style=codestyle,language=Java]
{code_lod_policy}
\end{{lstlisting}}

\end{{document}}
"""

    tex_path = BUILD_DIR / "technical_report.tex"
    tex_path.write_text(tex_content, encoding="utf-8")
    return tex_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", default="")
    parser.add_argument("--id", default="")
    parser.add_argument("--major", default="")
    parser.add_argument("--force-cover", action="store_true")
    args = parser.parse_args()

    cover_pdf = export_cover_if_needed(args.name, args.id, args.major, force=args.force_cover)
    tex_path = build_tex(args)

    for run_idx in (1, 2):
        res = subprocess.run(
            ["xelatex", "--disable-installer", "-interaction=nonstopmode", "-halt-on-error", tex_path.name],
            cwd=str(BUILD_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        if res.returncode != 0:
            print(f"XELATEX RUN {run_idx} FAILED! Tail of stdout:")
            print("\n".join(res.stdout.splitlines()[-50:]))
            raise SystemExit(res.returncode)
        print(f"XeLaTeX pass {run_idx}/2 succeeded.")

    body_pdf = BUILD_DIR / "technical_report.pdf"
    assert body_pdf.exists(), "Body PDF missing"

    merged = pymupdf.open()
    with pymupdf.open(str(cover_pdf)) as cdoc:
        merged.insert_pdf(cdoc)
    with pymupdf.open(str(body_pdf)) as bdoc:
        body_pages = len(bdoc)
        merged.insert_pdf(bdoc)

    out_name = f"{args.id}_{args.name}_期末论文.pdf" if (args.id and args.name) else "FudanCampus_期末技术报告.pdf"
    out_sub = SUB_DIR / out_name
    out_docs = ROOT / "docs/technical-report.pdf"
    out_sub.parent.mkdir(parents=True, exist_ok=True)
    out_docs.parent.mkdir(parents=True, exist_ok=True)

    merged.save(str(out_sub), garbage=4, deflate=True)
    shutil.copy2(out_sub, out_docs)

    full_text = "".join(page.get_text() for page in merged)
    zh_count = len(re.findall(r"[\u4e00-\u9fff]", full_text))
    total_pages = len(merged)
    merged.close()

    print(f"SUCCESS: Merged PDF written to {out_sub} & {out_docs}")
    print(f"  Total pages: {total_pages} (1 cover + {body_pages} body/appendices)")
    print(f"  Size: {out_sub.stat().st_size / 1048576:.2f} MB")
    print(f"  Extracted Chinese characters in PDF: {zh_count:,} (requirement >= 6,000)")


if __name__ == "__main__":
    main()
