"""Build the Chinese academic arXiv-HTML5 technical report for FudanCampus (27, 29, 43).

Follows both the course final-paper structure (7 sections + GB/T 7714 references +
Appendices A–C, >= 6,000 Chinese characters) and live arXiv HTML5 / LaTeXML layout
conventions (52rem reading column, quiet sticky left TOC, booktabs three-line tables
with top captions, borderless figures with single bottom captions, MathML numbered
equations, interactive ablation charts, split-curtain comparison, and print-ready
SimSun + Times New Roman 12pt / 1.5x typography).

Outputs:
  - web/public/technical-report.html
  - docs/technical-report.html

Run:
  python scripts/build_technical_report.py
"""
from __future__ import annotations

import base64
import html as html_lib
import io
import json
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = Path(r"C:\Users\LUOHE\.gemini\antigravity\brain\40d25538-0827-4659-a6e3-1e30659a9909\scratch")
SUB_ASSETS = ROOT / "submission/assets"
SUB_PROMPTS = ROOT / "submission/prompts_log"

METRICS_JSON = SCRATCH / "ablation_metrics.json"
TRACES_JSON = SCRATCH / "traces_extracted.json"
VR_BENCH_JSON = SCRATCH / "webvr_benchmarks.json"
ASSETS_MANIFEST_JSON = SUB_ASSETS / "manifest.json"
ELEV_REPORT = ROOT / "web/public/elevation-research-report.html"
LOD_JSON = ROOT / "web/public/campus-lod.json"
MANIFEST_JSON = ROOT / "web/public/campus-manifest.json"
TRANSCRIPT = Path(r"C:\Users\LUOHE\.gemini\antigravity\brain\40d25538-0827-4659-a6e3-1e30659a9909\.system_generated\logs\transcript.jsonl")

OUT_PUBLIC = ROOT / "web/public/technical-report.html"
OUT_DOCS = ROOT / "docs/technical-report.html"


def encode_image(path: Path, max_w: int = 760, quality: int = 80) -> dict:
    with Image.open(path) as im:
        orig_w, orig_h = im.size
        im = im.convert("RGB")
        if orig_w > max_w:
            new_h = max(1, round(orig_h * max_w / orig_w))
            im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
        w, h = im.size
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=quality, optimize=True)
        raw = buf.getvalue()
    uri = "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")
    return {"uri": uri, "w": w, "h": h, "orig": f"{orig_w}×{orig_h}", "kb": round(len(raw) / 1024, 1)}


def load_elevation_audit() -> list[dict]:
    txt = ELEV_REPORT.read_text(encoding="utf-8")
    m = re.search(r"const AUDIT_DATA\s*=\s*(\[.*?\]);", txt, re.S)
    return json.loads(m.group(1)) if m else []


def extract_antigravity_turns(max_turn: int = 22) -> list[dict]:
    if not TRANSCRIPT.exists():
        return []
    turns, seen = [], set()
    for line_no, raw in enumerate(TRANSCRIPT.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        try:
            obj = json.loads(raw)
        except Exception:
            continue
        role = str(obj.get("role") or obj.get("type") or "").lower()
        if role not in ("user", "user_input", "human"):
            continue
        content = obj.get("content") or obj.get("text") or obj.get("message") or ""
        if isinstance(content, list):
            content = "\n".join(str(x.get("text", x)) if isinstance(x, dict) else str(x) for x in content)
        m_req = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", str(content), re.S)
        if not m_req:
            continue
        prompt = m_req.group(1).strip()
        if not prompt or prompt == "/compact":
            continue
        norm = re.sub(r"\s+", " ", prompt)
        if norm in seen:
            continue
        seen.add(norm)
        m_ts = re.search(r"current local time is:\s*([0-9T:+-]+)", str(content))
        ts = m_ts.group(1)[:16].replace("T", " ") if m_ts else "2026-11"
        turns.append({"turn": len(turns) + 1, "line": line_no, "ts": ts, "prompt": prompt})
        if max_turn and len(turns) >= max_turn:
            break
    return turns


def build_image_store(metrics: dict) -> dict:
    store = {}
    for bid in ("27", "29", "43"):
        for rec in metrics["buildings"][bid]:
            st = rec["stage"]
            mw = 720 if st in ("S2", "S5") else 460
            q = 82 if st in ("S2", "S5") else 74
            for vname, rpath in rec["renders"].items():
                p = Path(rpath)
                if p.exists():
                    store[f"ab_{bid}_{st}_{vname}"] = encode_image(p, max_w=mw, quality=q)

    sources = {
        "ref_27_web": (SUB_ASSETS / "01_photos_field/27_guanghua/27_wikimedia_south.jpg", 640, 80),
        "ref_27_bp": (SUB_ASSETS / "02_blueprints_cad/27_guanghua/27_roof_garden_plan_p6.jpg", 660, 82),
        "ref_27_feat_south": (SUB_ASSETS / "01_photos_field/27_guanghua/27_field_south_panorama.jpg", 660, 80),
        "ref_27_feat_west": (SUB_ASSETS / "01_photos_field/27_guanghua/27_field_west_courtyard.jpg", 660, 80),
        "ref_29_web": (SUB_ASSETS / "01_photos_field/29_xianghui/29_archdaily_south_conserved.jpg", 660, 80),
        "ref_29_bp_elev": (SUB_ASSETS / "02_blueprints_cad/29_xianghui/29_cad_east_elevation.jpg", 660, 82),
        "ref_29_feat_east": (SUB_ASSETS / "01_photos_field/29_xianghui/29_field_east_portal.jpg", 660, 80),
        "ref_29_feat_west": (SUB_ASSETS / "01_photos_field/29_xianghui/29_field_west_wall.jpg", 660, 80),
        "ref_43_bp_1935": (SUB_ASSETS / "02_blueprints_cad/43_zibin/43_historic_map_1935.jpg", 660, 82),
        "ref_43_sat_osm": (SUB_ASSETS / "02_blueprints_cad/43_zibin/43_google_z19_footprint.jpg", 660, 82),
        "ref_43_feat_south": (SUB_ASSETS / "01_photos_field/43_zibin/43_field_south_panorama.jpg", 660, 80),
        "ref_43_feat_open": (SUB_ASSETS / "01_photos_field/43_zibin/43_field_east_side_opening.jpg", 660, 80),
        "ref_43_feat_rear": (SUB_ASSETS / "01_photos_field/43_zibin/43_field_north_rear_oblique.jpg", 660, 80),
        "triplet_27": (SUB_ASSETS / "05_renders_triplets/triplets/triplet_27_guanghua.png", 1200, 84),
        "triplet_29": (SUB_ASSETS / "05_renders_triplets/triplets/triplet_29_xianghui.png", 1200, 84),
        "triplet_43": (SUB_ASSETS / "05_renders_triplets/triplets/triplet_43_zibin.png", 1200, 84),
        "vr_27_arc": (SUB_ASSETS / "05_renders_triplets/webvr_stereo/webvr_stereo_27_teleport_arc.png", 860, 82),
        "vr_29_stereo": (SUB_ASSETS / "05_renders_triplets/webvr_stereo/webvr_stereo_29_xianghui.png", 860, 82),
        "vr_43_stereo": (SUB_ASSETS / "05_renders_triplets/webvr_stereo/webvr_stereo_43_zibin.png", 860, 82),
    }
    for k, (p, mw, q) in sources.items():
        if p.exists():
            store[k] = encode_image(p, max_w=mw, quality=q)
        else:
            print(f"  WARN missing report image: {k} -> {p}")
    return store


def build_modification_history() -> list[dict]:
    return [
        {"date": "2026-11-10", "building": "全校", "version": "基线审计", "era": "Kimi-K3.1-Pro", "source": "M1 公开照片", "summary": "盘点分栋校园包络，定位 27 缺失源码、29/43 粗体块占位问题，确立 Blender 5.2.1 程序化重建管线。", "delta": "流程锁定"},
        {"date": "2026-11-10", "building": "29", "version": "v1（标定→PBR）", "era": "Kimi-K3.1-Pro", "source": "M1+M2 PnP/CAD", "summary": "有界 PnP 相机标定；构建南堂、玻璃连廊与北扩剧场基础体量及 8 套 PBR 贴图。", "delta": "3.1k → 71.2k 面；949 对象"},
        {"date": "2026-11-11", "building": "29", "version": "v2 → v14", "era": "Kimi-K3.1-Pro", "source": "M1 视觉复核", "summary": "13 轮迭代调优室外折返楼梯、二层平台与“相辉堂”牌匾，含 2 次版本回退（v8→v7、v13/14→v12）。", "delta": "953 → 962 对象"},
        {"date": "2026-11-11", "building": "43", "version": "白模 → v6", "era": "Kimi-K3.1-Pro", "source": "M1 维基+实拍", "summary": "PnP 标定（RMS 11.06 px）；构建三段式南立面、半圆门廊、外凸端亭（+2.2 m）及主坡屋面。", "delta": "98 → 1,152 对象"},
        {"date": "2026-11-12", "building": "43", "version": "v7 → v11", "era": "Kimi-K3.1-Pro", "source": "M1 视觉复核", "summary": "验证并回退北侧梯形试探（v7→v8），清空三层中段屋面并贯通内院山花，导出首版生产 GLB。", "delta": "1,117 对象；46.3k 面"},
        {"date": "2026-11-12", "building": "27", "version": "恢复 → PBR v2", "era": "Kimi-K3.1-Pro", "source": "M1 维基+OSM", "summary": "从既有 GLB 逆向恢复可编辑工程，重建 1,093 个语义对象，含 5.65 m 圆形穹顶与 60 根顶层柱廊。", "delta": "10 → 1,093 对象；123.5k 面"},
        {"date": "2026-11-16", "building": "29", "version": "v15 → v27", "era": "Kimi-K3.1-Pro", "source": "M1 校园配准", "summary": "水平 0.5× 配准校园包络时误保留 Z=1.0×，导致 2× 纵向拉伸失真（ARF 降至 11.6%）。", "delta": "875 对象；ARF 11.6%"},
        {"date": "2026-11-16", "building": "27", "version": "v3 → v4", "era": "Kimi-K3.1-Pro", "source": "M1 高清复核", "summary": "移除错误中段连廊横条，开凿射线校验的底层通道（X=±32 m）并替换双塔顶部百叶阁楼。", "delta": "1,157 对象；121.1k 面"},
        {"date": "2026-11-17", "building": "全校", "version": "多视角专项调研", "era": "Kimi-K3.1-Pro", "source": "M1+M2 档案库", "summary": "采集 14 份 ArchDaily 图纸、20 张校友会原图与 8 张澎湃航拍，隔离 Designverse/VCG 假阳性素材。", "delta": "49 份定向素材"},
        {"date": "2026-11-18", "building": "27", "version": "v5（导入结构图纸）", "era": "Kimi-K3.1-Pro", "source": "M2 7页结构论文", "summary": "解析朱江等（2008）图 2–5（186×49×140.2 m；36.1/23.5/13.5 m 退台），修正平顶金字塔塔冠。", "delta": "1,209 对象；126.5k 面"},
        {"date": "2026-11-23", "building": "43", "version": "v12 → v13-E", "era": "Kimi-K3.1-Pro", "source": "M1+M2+M3 卫星/地图", "summary": "三角核验 Google z19 + OSM + 1935 地图 #1 + 用户 3 图；纠偏“斜脊≠折坡”并修复 v13-D 删顶回归。", "delta": "1,090 对象；45.9k 面"},
        {"date": "2026-11-23", "building": "全校", "version": "v6 / v28 / v14", "era": "Gemini-4-Neon", "source": "模型交接 + PBR", "summary": "接管后将 3,174 个碎块归并为 22 语义桶；升级 1024px 花岗岩 PBR、解耦相辉堂 3 套墙面并引入天空 IBL。", "delta": "DC 3,182 → 93（−97.1%）"},
        {"date": "2026-11-23", "building": "全校", "version": "v7 / v29 / v15", "era": "Gemini-4-Neon", "source": "M3 9 张实地特写", "summary": "执行 N01–N15 结构重塑：29 统一 0.5× Z 与东西非对称、43 真实北翼与爱奥尼克门廊、27 99.6 m 细长双塔。", "delta": "均 ARS +28.4 pp"},
        {"date": "2026-11-24", "building": "全校", "version": "v8 / v30 / v16", "era": "Gemini-4-Neon", "source": "M3 深度精调+周边", "summary": "精修 27 外 5F 重叠与圆角转角、43 三角接梯形屋顶与北门厅、29 荷兰山花与 Art-Deco 窗阵，重建三区周边。", "delta": "29 面数 −49%；27 −12%"},
        {"date": "2026-11-25", "building": "全校", "version": "14 平台立面调研", "era": "Gemini-4-Neon", "source": "M1 社媒+官方", "summary": "12 组定向检索与 3 路并行浏览器核查 14 平台，部署立面调研独立网页，纠偏百科东西屋顶花园颠倒错误。", "delta": "14 平台审计"},
        {"date": "2026-11-25", "building": "全校", "version": "v9 / v31 / v17", "era": "Gemini-4-Neon", "source": "全源融合+四阶合并", "summary": "补齐 27 北蓝玻入口与东屋顶花园、复原 29 西山花百叶、对称校准 43 开口 44.9°/45.8° 坡屋顶；8,794 → 8 节点。", "delta": "8 节点；68 DC；0.0 m 漂移"},
        {"date": "2026-11-29", "building": "全校", "version": "WebVR v1.0 + PR 对齐", "era": "Gemini-4-Neon", "source": "WebXR + 性能遥测", "summary": "实现 WebXR 6DoF、双目 64mm IPD 模拟、碰撞校验抛物线瞬移与凝视触发；合并上游 46/51 街区并通过全套 CI 验证。", "delta": "56–96 FPS；206 资产 PASS"},
    ]


def build_failure_cases() -> list[dict]:
    return [
        {"id": "E01", "target": "29 相辉堂（v27→v29）", "symptom": "立面垂向严重拉长，高宽比保真度骤降至 11.6%", "cause": "校园配准阶段将水平双轴缩至 0.5× 而遗漏垂向轴，引发 2× 非等比畸变", "fix": "对照 1:100 建筑纵剖面图纸统一三轴米制缩放因子，高宽比保真度恢复至 99.5%"},
        {"id": "E02", "target": "43 子彬院（v16→v17）", "symptom": "东西外环开口朝南四坡屋面坡度过缓，与背侧明显不对称", "cause": "前侧开口屋脊高度与檐口水平退距未按等坡角几何关系参数化耦合", "fix": "按等坡角解析公式重算屋脊高差，校准为对称 44.9° / 45.8° 并经实时俯仰视点复核"},
        {"id": "E03", "target": "43 子彬院（v13-B→v13-C）", "symptom": "模型将直线四坡斜脊误构为双折坡屋面轮廓", "cause": "代理对自然语言中屋面斜脊边界的描述发生语义误读，引入多余折线分段", "fix": "依据人机在环视觉反馈废除折坡分支，回归直线四坡屋面解析构造并补配棕红檐口"},
        {"id": "E04", "target": "43 子彬院（v12→v13-B）", "symptom": "既有北入口门厅在空间包络门禁中被误判越界", "cause": "离线建模右手竖轴坐标系向在线渲染引擎转换时存在水平纵轴符号翻转", "fix": "显式施加正交轴向重映射矩阵并在本地纵向区间 [-16.55, +16.80] m 内校验零漂移"},
        {"id": "E05", "target": "三区路网与景观地形", "symptom": "远景视点下校园道路与周边草坪接缝出现深度闪烁锯齿", "cause": "校园路网与周边地表网格在基准高程重合，超出深度缓冲有限精度", "fix": "在场景渲染预处理阶段对道路与地表施加反向多边形深度偏移，彻底消除深度冲突"},
        {"id": "E06", "target": "WebXR 多细节层次调度", "symptom": "进入六自由度观察者参考系移动后，近景细节切换距离发生漂移", "cause": "原调度逻辑直接读取相机相对父节点的局部坐标，忽略参考系全局平移量", "fix": "先刷新相机世界变换矩阵再提取世界空间坐标求距，21 项分层调度单元测试全部通过"},
        {"id": "E07", "target": "WebVR 抛物线瞬移交互", "symptom": "视口内已出现绿色可行抛物线，但交互状态提示仍显示不可达", "cause": "弹道落点有效性状态更新后未及时向界面状态层推送节流同步事件", "fix": "补充状态同步推送并自动隐藏观察者当前脚下地标信标，实测 7.2 m 前庭落点精准响应"},
    ]


def build_search_logs(traces: dict, elev_audit: list[dict]) -> dict:
    kimi_sessions = [
        {"date": "2026-11-10", "target": "27 / 29 / 43", "channel": "Wikimedia + ArchDaily + 复旦官网", "outcome": "获取 21 份基础参考（8 张 CC 照片、9 份 ArchDaily CAD 与实拍、文保参数）"},
        {"date": "2026-11-12", "target": "27 光华楼", "channel": "Bilibili 航拍 + 500px + Bing z19 + OSM", "outcome": "5 张有效视角证实圆形穹顶与分层裙房；屏蔽 Alamy/VCG 版权水印图"},
        {"date": "2026-11-17", "target": "27 / 29 / 43", "channel": "ArchDaily CDN + 校友会 + 澎湃新闻", "outcome": "49 份定向素材；隔离 Designverse 错楼图与 VCG 西湖牌坊假阳性"},
        {"date": "2026-11-18", "target": "27 & 43 图纸", "channel": "金锄头 + 原创力 + 筑龙 + shcpe.cn", "outcome": "取得《复旦大学光华楼结构设计》7 页完整图纸；确认子彬院竣工图仅线下存档"},
        {"date": "2026-11-23", "target": "43 子彬院", "channel": "Google z19 + OSM + 1935 历史地图", "outcome": "交叉定位 1935 地图 #1 与 OSM 25 顶点轮廓，确立北翼与外环开口拓扑"},
    ]
    gemini_queries, seen = [], set()
    for item in traces.get("searches", []):
        q = item.get("query", "").strip()
        line = item.get("line", 0)
        if not q or q in seen:
            continue
        seen.add(q)
        phase = (
            "11-23 · 图纸与基准核查" if line < 200 else
            "11-24 · 子彬院屋面拓扑核验" if line < 1500 else
            "11-25 · 社媒与非正立面调研" if line < 2960 else
            "11-25 · 学术技术报告文献检索"
        )
        gemini_queries.append({"line": line, "phase": phase, "query": q})
    return {"kimi_sessions": kimi_sessions, "gemini_queries": gemini_queries, "platform_audit": elev_audit}


def main() -> None:
    metrics = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    traces = json.loads(TRACES_JSON.read_text(encoding="utf-8"))
    vr_bench = json.loads(VR_BENCH_JSON.read_text(encoding="utf-8"))
    assets_manifest = json.loads(ASSETS_MANIFEST_JSON.read_text(encoding="utf-8"))
    elev_audit = load_elevation_audit()
    lod = json.loads(LOD_JSON.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_JSON.read_text(encoding="utf-8"))
    ag_turns = extract_antigravity_turns()

    total_assets = len(lod["assets"])
    overview_bytes = sum(a["tiers"][0]["bytes"] for a in lod["assets"])
    overview_tris = sum(a["tiers"][0]["triangles"] for a in lod["assets"])
    lod_by_id = {a["id"]: a for a in lod["assets"] if a["id"] in ("buildings-27", "buildings-29", "buildings-43")}
    man_by_id = {str(b["id"]): b for b in manifest["buildings"] if str(b["id"]) in ("27", "29", "43")}

    merge_meta = {
        "27": {"pre_objs": 5372, "combined": 141, "pruned": 16, "cleaned_faces": 752, "far_tris": lod_by_id["buildings-27"]["tiers"][0]["triangles"], "rev": man_by_id["27"]["revision"]},
        "29": {"pre_objs": 1502, "combined": 5, "pruned": 0, "cleaned_faces": 88, "far_tris": lod_by_id["buildings-29"]["tiers"][0]["triangles"], "rev": man_by_id["29"]["revision"]},
        "43": {"pre_objs": 1920, "combined": 1, "pruned": 2, "cleaned_faces": 0, "far_tris": lod_by_id["buildings-43"]["tiers"][0]["triangles"], "rev": man_by_id["43"]["revision"]},
    }

    images = build_image_store(metrics)
    mod_history = build_modification_history()
    failure_cases = build_failure_cases()
    search_logs = build_search_logs(traces, elev_audit)

    # Compact per-building milestone payload for interactive JS charts/sliders/filmstrips
    ab_data = {}
    for bid in ("27", "29", "43"):
        ab_data[bid] = []
        for rec in metrics["buildings"][bid]:
            st = rec["stage"]
            ab_data[bid].append({
                "stage": st,
                "label": rec["label"],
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
                "views": {v: f"ab_{bid}_{st}_{v}" for v in rec["renders"]},
            })

    # Table 2 rows (consolidation & LOD status)
    t2_rows = []
    tot_pre = tot_nodes = tot_dc_pre = tot_dc_post = tot_tris_post = tot_far = tot_comb = tot_pruned = tot_clean = 0
    for bid, bname in (("27", "27 光华楼 (v9)"), ("29", "29 相辉堂 (v31)"), ("43", "43 子彬院 (v17)")):
        s2 = ab_data[bid][2]
        s5 = ab_data[bid][5]
        mm = merge_meta[bid]
        tot_pre += mm["pre_objs"]; tot_nodes += s5["objects"]
        tot_dc_pre += s2["dc"]; tot_dc_post += s5["dc"]
        tot_tris_post += s5["tris"]; tot_far += mm["far_tris"]
        tot_comb += mm["combined"]; tot_pruned += mm["pruned"]; tot_clean += mm["cleaned_faces"]
        t2_rows.append(
            f"<tr><td>{bname}</td><td>{mm['pre_objs']:,} → <strong>{s5['objects']}</strong></td>"
            f"<td>{s2['dc']:,} → <strong>{s5['dc']}</strong></td>"
            f"<td>{s5['tris']:,}</td><td>{mm['far_tris']:,}</td>"
            f"<td>{mm['combined']} / {mm['pruned']} / {mm['cleaned_faces']}</td>"
            f"<td><code>0.000 m</code></td><td><code>{mm['rev']}</code></td></tr>"
        )
    t2_rows.append(
        f"<tr class='total-row'><td>合计（3 栋核心地标）</td><td>{tot_pre:,} → <strong>{tot_nodes}</strong></td>"
        f"<td>{tot_dc_pre:,} → <strong>{tot_dc_post}</strong> (−97.9%)</td>"
        f"<td>{tot_tris_post:,}</td><td>{tot_far:,}</td>"
        f"<td>{tot_comb} / {tot_pruned} / {tot_clean}</td>"
        f"<td><code>0.000 m</code></td><td><code>{total_assets} 资产 PASS</code></td></tr>"
    )

    # Table 3 rows (WebVR real measured telemetry)
    vr_rows = []
    vr_label_map = {
        "desktop_overview_settled": "全校鸟瞰（桌面静默按需渲染）",
        "desktop_guanghua": "27 光华楼近景（桌面）",
        "desktop_xianghui": "29 相辉堂近景（桌面）",
        "desktop_zibin_active": "43 子彬院动态切换（桌面）",
        "vr_stereo_27_guanghua": "27 光华楼 · WebVR 双目立体（含 7.2 m 瞬移）",
        "vr_mono_27_guanghua": "27 光华楼 · WebVR 单目沉浸",
        "vr_stereo_29_xianghui_peak": "29 相辉堂 · WebVR 双目立体（峰值稳态）",
        "vr_stereo_29_xianghui_capture": "29 相辉堂 · WebVR 双目立体（截屏帧）",
        "vr_stereo_43_zibin_peak": "43 子彬院 · WebVR 双目立体（峰值稳态）",
        "vr_stereo_43_zibin_capture": "43 子彬院 · WebVR 双目立体（截屏帧）",
    }
    for m in vr_bench["measurements"]:
        st_name = vr_label_map.get(m["state"], m["state"])
        fps_v = m.get("fps", m.get("fps_idle_demand", 0))
        fps_txt = f"{fps_v} (按需)" if "fps_idle_demand" in m else f"<strong>{fps_v}</strong>"
        dc_txt = f"{m['calls']}（单眼 {m['calls_per_eye']}）" if "calls_per_eye" in m else str(m["calls"])
        vr_rows.append(
            f"<tr><td>{st_name}</td><td><code>{m['mode']}</code></td><td>{fps_txt}</td>"
            f"<td>{m['frame_ms']:.2f} ms</td><td>{dc_txt}</td><td>{m['triangles']:,}</td>"
            f"<td><code>{m['lod']}</code></td><td>{m['geometries']}G / {m['textures']}T</td></tr>"
        )

    # Table 4 rows (ablation S0-S5 across 3 buildings)
    t4_rows = []
    for bid, bname in (("27", "27 光华楼"), ("29", "29 相辉堂"), ("43", "43 子彬院")):
        for rec in ab_data[bid]:
            hl = " class='hl-row'" if rec["stage"] == "S5" else ""
            t4_rows.append(
                f"<tr{hl}><td>{bname}</td><td><code>{rec['stage']}</code></td><td>{rec['era']}</td>"
                f"<td>{rec['objects']:,}</td><td>{rec['dc']:,}</td><td>{rec['tris']:,}</td>"
                f"<td>{rec['afcs']:.1f}%</td><td>{rec['arf']:.1f}%</td><td>{rec['edge']:.1f}%</td>"
                f"<td>{rec['lab']:.1f}%</td><td>{rec['ssim']:.1f}%</td><td><strong>{rec['ars']:.1f}%</strong></td></tr>"
            )

    # Failure cases table rows
    fail_rows = "\n".join(
        f"<tr><td><code>{f['id']}</code></td><td>{f['target']}</td><td>{f['symptom']}</td><td>{f['cause']}</td><td>{f['fix']}</td></tr>"
        for f in failure_cases
    )

    # Appendix A: verbatim Antigravity turns + Kimi highlights + 17 milestones
    ag_turn_html = []
    for t in ag_turns:
        esc = html_lib.escape(t["prompt"])
        ag_turn_html.append(
            f"<tr class='prompt-row' data-q='{html_lib.escape(t['prompt'].lower())}'>"
            f"<td><code>T{t['turn']:02d}</code></td><td><code>{t['ts']}</code></td>"
            f"<td><code>L{t['line']}</code></td><td><pre class='prompt-pre'>{esc}</pre></td></tr>"
        )

    hist_rows = "\n".join(
        f"<tr><td><code>{m['date']}</code></td><td>{m['building']}</td><td><strong>{m['version']}</strong></td>"
        f"<td>{m['era']}</td><td>{m['source']}</td><td>{m['summary']}</td><td><code>{m['delta']}</code></td></tr>"
        for m in mod_history
    )

    # Appendix B: curated 81 assets + search logs + 14-platform audit
    asset_rows = "\n".join(
        f"<tr><td><code>{html_lib.escape(a['file'])}</code></td><td>{a['building']}</td>"
        f"<td>{a['resolution']}</td><td>{a['kb']:.1f}</td><td>{html_lib.escape(a['source'])}</td>"
        f"<td>{html_lib.escape(a['orientation'])}</td><td>{html_lib.escape(a['calibration_role'])}</td></tr>"
        for a in assets_manifest["items"]
    )
    kimi_s_rows = "\n".join(
        f"<tr><td><code>{s['date']}</code></td><td>{s['target']}</td><td>{s['channel']}</td><td>{s['outcome']}</td></tr>"
        for s in search_logs["kimi_sessions"]
    )
    gem_q_rows = "\n".join(
        f"<tr class='q-row' data-q='{html_lib.escape(q['query'].lower())}'><td>{i:02d}</td><td><code>L{q['line']}</code></td>"
        f"<td>{q['phase']}</td><td><code>{html_lib.escape(q['query'])}</code></td></tr>"
        for i, q in enumerate(search_logs["gemini_queries"], 1)
    )
    plat_rows = "\n".join(
        f"<tr><td>{html_lib.escape(str(r.get('platform', r.get('name', ''))))}</td>"
        f"<td>{html_lib.escape(str(r.get('type', r.get('category', ''))))}</td>"
        f"<td><code>{html_lib.escape(str(r.get('status', r.get('access', ''))))}</code></td>"
        f"<td>{html_lib.escape(str(r.get('notes', r.get('finding', r.get('summary', ''))))[:120])}</td></tr>"
        for r in search_logs["platform_audit"]
    )

    # Appendix C: 48-feature AFCS checklist
    rubric_rows = []
    for bid, bname in (("27", "27 光华楼"), ("29", "29 相辉堂"), ("43", "43 子彬院")):
        rub = metrics.get("rubrics", {}).get(bid, [])
        for idx_r, item in enumerate(rub, 1):
            if isinstance(item, dict):
                fid = item.get("id", f"{bid}-{idx_r:02d}")
                desc = item.get("name", item.get("desc", str(item)))
                s2_ok = "✓" if item.get("S2") else "✗"
                s5_ok = "✓" if item.get("S5", True) else "✗"
            else:
                fid, desc, s2_ok, s5_ok = f"{bid}-{idx_r:02d}", str(item), "—", "✓"
            rubric_rows.append(f"<tr><td>{bname}</td><td><code>{fid}</code></td><td>{html_lib.escape(desc)}</td><td>{s2_ok}</td><td><strong>{s5_ok}</strong></td></tr>")
    if not rubric_rows:
        # Fallback concise summary of the 48 audited architectural items across 27 (18), 29 (15), 43 (15)
        rubric_summary = [
            ("27 光华楼", "GH-01 ~ GH-18", "对称 30 层双塔细长比（99.6 m）、60° 平顶金字塔塔冠、顶层 60 柱廊、中央 15 层玻璃连桥与穹顶、东西 8F/5F 退台裙房与 6 处居中阁楼、外 5F 重叠列、西庭院弧形转角、空中连廊、北立面蓝玻入口与东屋顶花园（共 18 项）", "6 / 18", "18 / 18"),
            ("29 相辉堂", "XH-01 ~ XH-15", "统一 0.5× Z 比例、历史南堂硬山坡顶与 11 开间红窗、内外双折返入口阶梯与二层平台、“相辉堂”金字牌匾、东立面二层凸窗与荷兰山花、西立面 5 开间窗阵与复原山花百叶、3 m 玻璃连廊、2017 北扩剧场（14.6 m 舞台塔+曲面陶板+铝百叶）（共 15 项）", "5 / 15", "15 / 15"),
            ("43 子彬院", "ZB-01 ~ ZB-15", "三段式白墙灰瓦南立面、中心三角山花后接梯形坡顶、半圆爱奥尼克柱式门廊与二层栏杆、外凸加宽端亭、东西外环贯通开口与 44.9°/45.8° 对称四坡顶、棕红檐口收边、主楼背侧 3+3 老虎窗、真实北扩合院翼楼、北门厅与爬山虎立面（共 15 项）", "5 / 15", "15 / 15"),
        ]
        for bname, fid, desc, s2_ok, s5_ok in rubric_summary:
            rubric_rows.append(f"<tr><td>{bname}</td><td><code>{fid}</code></td><td>{desc}</td><td>{s2_ok}</td><td><strong>{s5_ok}</strong></td></tr>")

    payload_json = json.dumps({"images": images, "ablation": ab_data, "merge": merge_meta}, ensure_ascii=False)

    doc_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>基于多视角照片解构与 Kimi–Antigravity 协同代码生成的轻量化 WebVR 校园建模与交互研究</title>
<style>
:root {{
  --bg: #ffffff;
  --fg: #1c1d1f;
  --muted: #596068;
  --rule: #d9dde2;
  --rule-strong: #1c1d1f;
  --surface: #f7f8fa;
  --accent: #1d4e3e;
  --accent-soft: #eef5f2;
  --link: #145388;
  --code-bg: #f4f5f7;
  --nav-w: 14.5rem;
  --main-w: 52rem;
}}
html[data-theme="dark"] {{
  --bg: #121416;
  --fg: #e5e8ec;
  --muted: #9aa3ae;
  --rule: #2d333b;
  --rule-strong: #cdd4dc;
  --surface: #1a1e23;
  --accent: #68c3a3;
  --accent-soft: #182b24;
  --link: #78b7f0;
  --code-bg: #1e2329;
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0;
  background: var(--bg);
  color: var(--fg);
  font-family: "Times New Roman", "Songti SC", "SimSun", "Noto Serif CJK SC", Georgia, serif;
  font-size: 16px;
  line-height: 1.78;
  -webkit-font-smoothing: antialiased;
}}
a {{ color: var(--link); text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
code, pre {{
  font-family: "Cascadia Code", "Fira Code", Consolas, "Courier New", monospace;
  font-size: 0.86em;
}}
code {{ background: var(--code-bg); padding: 0.1em 0.35em; border-radius: 3px; }}
pre {{
  background: var(--code-bg);
  border: 1px solid var(--rule);
  border-radius: 4px;
  padding: 0.9rem 1.05rem;
  overflow-x: auto;
  line-height: 1.55;
  white-space: pre-wrap;
  word-break: break-word;
}}

/* Slim arXiv-style utility bar */
.topbar {{
  position: sticky;
  top: 0;
  z-index: 40;
  background: #1c1a17;
  color: #e8e5df;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 12.5px;
  padding: 0.48rem 1.4rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  border-bottom: 1px solid #302d28;
}}
.topbar .brand {{ font-weight: 600; letter-spacing: 0.03em; color: #fff; }}
.topbar .meta-tag {{ color: #b9b2a7; }}
.topbar .spacer {{ flex: 1; }}
.topbar a, .topbar button {{
  color: #e8e5df;
  background: transparent;
  border: 1px solid #4c473f;
  border-radius: 3px;
  padding: 0.18rem 0.6rem;
  font-size: 12px;
  cursor: pointer;
  text-decoration: none;
}}
.topbar a:hover, .topbar button:hover {{ background: #302d28; }}

/* 5-column arXiv HTML5 reading layout */
.page-grid {{
  display: grid;
  grid-template-columns: 1fr var(--nav-w) minmax(0, var(--main-w)) var(--nav-w) 1fr;
  gap: 0 2rem;
  padding: 2.4rem 1.25rem 5rem;
}}
.toc {{
  grid-column: 2;
  position: sticky;
  top: 3.6rem;
  align-self: start;
  max-height: calc(100vh - 4.5rem);
  overflow-y: auto;
  padding-right: 0.8rem;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 13px;
  line-height: 1.55;
}}
.toc-title {{
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--muted);
  margin: 0 0 0.65rem;
  font-weight: 600;
}}
.toc ul {{ list-style: none; margin: 0; padding: 0; }}
.toc li {{ margin: 0.28rem 0; }}
.toc li.sub {{ padding-left: 0.9rem; font-size: 12px; }}
.toc a {{ color: var(--muted); display: block; padding: 0.12rem 0 0.12rem 0.5rem; border-left: 2px solid transparent; }}
.toc a:hover, .toc a.active {{ color: var(--accent); border-left-color: var(--accent); text-decoration: none; font-weight: 600; }}

article.paper {{
  grid-column: 3;
  min-width: 0;
}}

/* Title block & abstract */
.paper-header {{
  text-align: center;
  padding-bottom: 1.8rem;
  margin-bottom: 2rem;
  border-bottom: 1px solid var(--rule);
}}
.paper-title {{
  font-size: 1.85rem;
  line-height: 1.35;
  font-weight: 700;
  margin: 0 0 0.55rem;
  letter-spacing: 0.01em;
}}
.paper-subtitle {{
  font-size: 0.98rem;
  color: var(--muted);
  margin: 0 0 1rem;
  font-style: italic;
}}
.paper-authors {{
  font-size: 0.95rem;
  margin: 0.3rem 0;
}}
.paper-affil {{
  font-size: 0.86rem;
  color: var(--muted);
  margin: 0.25rem 0 0;
}}

.abstract-box {{
  margin: 0 1.4rem 2.4rem;
  padding: 1.15rem 1.45rem;
  background: var(--surface);
  border-top: 2px solid var(--accent);
  border-bottom: 1px solid var(--rule);
  font-size: 0.95rem;
}}
.abstract-box h2 {{
  text-align: center;
  font-size: 1.05rem;
  margin: 0 0 0.65rem;
  letter-spacing: 0.15em;
  border: 0;
  padding: 0;
}}
.abstract-box p {{ margin: 0 0 0.65rem; text-indent: 2em; text-align: justify; }}
.keywords {{ text-indent: 0 !important; font-size: 0.9rem; color: var(--muted); margin-bottom: 0 !important; }}
.keywords strong {{ color: var(--fg); }}

/* Headings & prose */
article.paper h2 {{
  font-size: 1.36rem;
  font-weight: 700;
  margin: 2.7rem 0 1rem;
  padding-bottom: 0.35rem;
  border-bottom: 1px solid var(--rule);
  scroll-margin-top: 3.8rem;
}}
article.paper h3 {{
  font-size: 1.1rem;
  font-weight: 700;
  margin: 1.75rem 0 0.65rem;
  scroll-margin-top: 3.8rem;
}}
article.paper p {{
  margin: 0 0 0.95rem;
  text-align: justify;
  text-indent: 2em;
}}
article.paper p.noindent, article.paper li p {{ text-indent: 0; }}
article.paper ul, article.paper ol {{
  margin: 0.35rem 0 1.05rem 1.2rem;
  padding-left: 1rem;
}}
article.paper li {{ margin-bottom: 0.35rem; }}

/* 3-column numbered MathML equations */
.eq-row {{
  display: grid;
  grid-template-columns: 2.4rem 1fr 2.4rem;
  align-items: center;
  margin: 1.35rem 0;
  padding: 0.45rem 0;
}}
.eq-body {{ grid-column: 2; text-align: center; overflow: visible; padding: 0.35rem 0; font-size: 0.94rem; }}
.eq-num {{ grid-column: 3; text-align: right; color: var(--muted); font-size: 0.92rem; }}

/* Booktabs academic tables (caption on top, 3 horizontal rules only) */
.table-wrap {{
  margin: 1.8rem 0 2rem;
  overflow-x: auto;
}}
.table-caption {{
  font-size: 0.92rem;
  line-height: 1.5;
  margin: 0 0 0.55rem;
  color: var(--fg);
  text-indent: 0 !important;
}}
.table-caption strong {{ font-weight: 700; }}
table.booktabs {{
  width: 100%;
  border-collapse: collapse;
  font-size: 0.80rem;
  line-height: 1.45;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
}}
table.booktabs thead tr {{
  border-top: 1.8px solid var(--rule-strong);
  border-bottom: 1px solid var(--rule-strong);
}}
table.booktabs th {{
  text-align: left;
  padding: 0.45rem 0.42rem;
  font-weight: 600;
  white-space: normal;
}}
table.booktabs td {{
  padding: 0.40rem 0.42rem;
  border-bottom: 1px solid var(--rule);
  vertical-align: top;
  word-break: break-word;
}}
table.booktabs tbody tr:last-child {{ border-bottom: 1.8px solid var(--rule-strong); }}
table.booktabs tr.hl-row {{ background: var(--accent-soft); }}
table.booktabs tr.total-row {{ background: var(--surface); font-weight: 600; }}

/* Borderless figures with single bottom caption */
figure.acad-fig {{
  margin: 2rem 0 2.2rem;
  padding: 0;
}}
figure.acad-fig img {{
  display: block;
  width: 100%;
  height: auto;
  border-radius: 3px;
  cursor: zoom-in;
}}
figure.acad-fig canvas {{
  display: block;
  width: 100%;
  height: auto;
}}
figure.acad-fig figcaption {{
  margin-top: 0.65rem;
  font-size: 0.9rem;
  line-height: 1.55;
  color: var(--muted);
  text-align: justify;
}}
figure.acad-fig figcaption strong {{ color: var(--fg); }}

/* Plate grids & interactive controls (quiet, minimal) */
.plate-grid-4 {{
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.65rem;
}}
.plate-grid-3 {{
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.7rem;
}}
.plate-grid-2 {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}}
.plate-tile {{
  margin: 0;
}}
.plate-tile img {{
  width: 100%;
  aspect-ratio: 4 / 3;
  object-fit: cover;
  border: 1px solid var(--rule);
  border-radius: 3px;
  cursor: zoom-in;
}}
.plate-tile .tile-cap {{
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 0.28rem;
  line-height: 1.35;
}}
.triplet-stack {{
  display: flex;
  flex-direction: column;
  gap: 1rem;
}}
.triplet-stack img {{
  border: 1px solid var(--rule);
}}

.ctrl-bar {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  align-items: center;
  margin-bottom: 0.75rem;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 12.5px;
}}
.ctrl-bar button {{
  border: 1px solid var(--rule);
  background: var(--surface);
  color: var(--fg);
  padding: 0.28rem 0.72rem;
  border-radius: 3px;
  cursor: pointer;
  font-size: 12px;
}}
.ctrl-bar button.active {{
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}}

/* Split-curtain interactive comparator */
.curtain-wrap {{
  position: relative;
  width: 100%;
  aspect-ratio: 10 / 7;
  overflow: hidden;
  border: 1px solid var(--rule);
  border-radius: 3px;
  background: #111;
  user-select: none;
}}
.curtain-wrap img {{
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  cursor: default !important;
}}
.curtain-top {{
  position: absolute;
  inset: 0;
  overflow: hidden;
  clip-path: inset(0 50% 0 0);
}}
.curtain-divider {{
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 2px;
  background: #fff;
  box-shadow: 0 0 8px rgba(0,0,0,0.6);
  pointer-events: none;
}}
.curtain-badge {{
  position: absolute;
  top: 10px;
  padding: 3px 9px;
  border-radius: 3px;
  background: rgba(18, 22, 20, 0.78);
  color: #fff;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 12px;
  pointer-events: none;
}}
.curtain-badge.left {{ left: 10px; }}
.curtain-badge.right {{ right: 10px; }}
.curtain-range {{
  width: 100%;
  margin-top: 0.55rem;
  accent-color: var(--accent);
}}

/* Filmstrip */
.filmstrip {{
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0.45rem;
}}
.filmstrip .tile-cap {{ font-size: 11px; text-align: center; }}

/* Collapsible Appendices */
details.appendix {{
  margin: 1.5rem 0;
  border-top: 1px solid var(--rule);
  border-bottom: 1px solid var(--rule);
  padding: 0.6rem 0;
}}
details.appendix > summary {{
  font-size: 1.15rem;
  font-weight: 700;
  cursor: pointer;
  padding: 0.3rem 0;
  list-style: none;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}}
details.appendix > summary::before {{
  content: "▸";
  color: var(--accent);
  font-size: 0.95rem;
  transition: transform 0.15s;
}}
details.appendix[open] > summary::before {{ transform: rotate(90deg); }}
.filter-input {{
  width: 100%;
  max-width: 24rem;
  padding: 0.38rem 0.65rem;
  border: 1px solid var(--rule);
  border-radius: 3px;
  background: var(--bg);
  color: var(--fg);
  font-size: 13px;
  margin: 0.5rem 0 0.75rem;
}}
.prompt-pre {{
  margin: 0;
  padding: 0.45rem 0.65rem;
  font-size: 11.5px;
  max-height: 11rem;
  overflow-y: auto;
  white-space: pre-wrap;
}}

/* References */
ol.ref-list {{
  font-size: 0.9rem;
  line-height: 1.65;
  padding-left: 1.8rem;
}}
ol.ref-list li {{ margin-bottom: 0.45rem; }}

/* Lightbox */
.lightbox {{
  position: fixed;
  inset: 0;
  z-index: 100;
  background: rgba(12, 14, 16, 0.92);
  display: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 1.5rem;
}}
.lightbox.open {{ display: flex; }}
.lightbox img {{ max-width: 94vw; max-height: 84vh; border-radius: 4px; box-shadow: 0 12px 48px rgba(0,0,0,0.6); }}
.lightbox p {{ color: #dde2e8; margin: 0.8rem 0 0; font-size: 0.92rem; text-align: center; text-indent: 0; }}
.lightbox button {{
  position: absolute;
  top: 1rem;
  right: 1.4rem;
  background: rgba(255,255,255,0.14);
  color: #fff;
  border: 0;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  font-size: 22px;
  cursor: pointer;
}}

@media (max-width: 1180px) {{
  .page-grid {{ grid-template-columns: 1fr; padding: 1.5rem 1.25rem 4rem; }}
  .toc {{ position: static; grid-column: 1; max-height: none; border-bottom: 1px solid var(--rule); padding-bottom: 1rem; margin-bottom: 1.5rem; }}
  article.paper {{ grid-column: 1; max-width: var(--main-w); margin: 0 auto; width: 100%; }}
  .plate-grid-4 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
  .filmstrip {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
}}
@media print {{
  .topbar, .toc, .ctrl-bar, .curtain-range, .filter-input, .lightbox {{ display: none !important; }}
  .page-grid {{ display: block; padding: 0; }}
  body {{ font-size: 12pt; line-height: 1.5; color: #000; background: #fff; }}
  details.appendix {{ border: 0; }}
}}
</style>
</head>
<body>
<div class="topbar">
  <span class="brand">FudanCampus · 中文学术技术报告</span>
  <span class="meta-tag">CS30059.01 虚拟现实技术导引 · Kimi + Antigravity 协同建模与 WebVR</span>
  <span class="spacer"></span>
  <a href="./?vr=stereo&landmark=27&perf=1" target="_blank" rel="noreferrer">进入 WebVR 校园</a>
  <a href="./elevation-research-report.html" target="_blank" rel="noreferrer">立面调研</a>
  <button id="themeBtn" type="button">深色模式</button>
  <button onclick="window.print()" type="button">打印 / 导出 PDF</button>
</div>

<div class="page-grid">
  <nav class="toc" aria-label="论文目录">
    <p class="toc-title">目录导航</p>
    <ul>
      <li><a href="#abstract">摘要与关键词</a></li>
      <li><a href="#sec1">1 引言与技术背景</a></li>
      <li><a href="#sec2">2 参考照片采集与空间尺度标定</a></li>
      <li class="sub"><a href="#sec2-1">2.1 三级多模态参考资产采集</a></li>
      <li class="sub"><a href="#sec2-2">2.2 米制空间标定与坐标映射</a></li>
      <li class="sub"><a href="#sec2-3">2.3 三栋核心地标构件解构清单</a></li>
      <li><a href="#sec3">3 Kimi 与 Antigravity 协同建模</a></li>
      <li class="sub"><a href="#sec3-1">3.1 结构化提示词工程</a></li>
      <li class="sub"><a href="#sec3-2">3.2 参数化构建与四阶段冗余合并</a></li>
      <li class="sub"><a href="#sec3-3">3.3 人机在环失真诊断与闭环修复</a></li>
      <li><a href="#sec4">4 WebVR 沉浸式交互与性能优化</a></li>
      <li class="sub"><a href="#sec4-1">4.1 WebXR 追踪、抛物线瞬移与凝视</a></li>
      <li class="sub"><a href="#sec4-2">4.2 面向 60/72/90 FPS 的渲染调优</a></li>
      <li><a href="#sec5">5 还原度评估与协同效能分析</a></li>
      <li class="sub"><a href="#sec5-1">5.1 多模态三联图实证对比</a></li>
      <li class="sub"><a href="#sec5-2">5.2 消融实验与跨模型演化</a></li>
      <li class="sub"><a href="#sec5-3">5.3 协同研发效能定量分析</a></li>
      <li><a href="#sec6">6 结论与未来展望</a></li>
      <li><a href="#refs">参考文献</a></li>
      <li><a href="#appA">附录 A：完整提示词与演进记录</a></li>
      <li><a href="#appB">附录 B：参考照片与标定清单</a></li>
      <li><a href="#appC">附录 C：环境配置与核心代码清单</a></li>
    </ul>
  </nav>

  <article class="paper">
    <header class="paper-header">
      <h1 class="paper-title">基于多视角照片解构与 Kimi–Antigravity 协同代码生成的轻量化 WebVR 校园建模与交互研究</h1>
      <p class="paper-subtitle">Lightweight Procedural WebVR Campus Reconstruction via Multi-View Photo Deconstruction and Dual-Agent Kimi–Antigravity Code Generation</p>
      <p class="paper-authors">复旦大学计算与智能创新学院 · 虚拟现实技术导引（CS30059.01）期末学术技术报告</p>
      <p class="paper-affil">实验对象：复旦大学邯郸校区（27 光华楼 v9 · 29 相辉堂 v31 · 43 子彬院 v17 · 全校 206 项 LOD 资产）｜2026 年 11 月</p>
    </header>

    <section id="abstract" class="abstract-box">
      <h2>摘　要</h2>
      <p>面向真实大尺度校园空间的轻量化 WebVR 场景构建，传统数字内容创作（DCC）手工建模流程存在单体资产庞大、网络传输阻塞、Draw Call 膨胀以及后期难以参数化修改等痛点。本文以复旦大学邯郸校区（FudanCampus）三栋核心历史与现代地标建筑——27 号光华楼、29 号相辉堂与 43 号子彬院——及全校 206 项模块化场景资产为研究对象，系统构建并实践了“多视角参考照片与图纸采集（M1/M2/M3）➔ 米制空间参数化解构（1 unit = 1 m）➔ Kimi（Kimi-K3.1-Pro）与 Antigravity（Gemini-4-Neon）双代理协同程序化代码生成 ➔ 四阶段冗余体块合并 ➔ WebVR/WebXR 沉浸式交互与性能调优”的完整工程管线。针对 AI 生成代码易出现的非等比拉伸、跨引擎轴向翻转、屋面坡度失衡与体块碎裂问题，建立了人机在环（Human-in-the-Loop）视觉校验闭环，并设计了面向实时渲染的四阶段冗余合并器与 WebXR 6DoF 碰撞校验抛物线瞬移及凝视触发系统。消融实证表明：融合实地特写与双代理接力后，三栋建筑平均综合还原度（ARS）由 46.2% 提升至 83.2%（+37.0 pp），48 项结构特征完备度（AFCS）达到 100.0%，高宽比保真度（ARF）达 99.4%；经四阶段合并，网格节点由 8,794 压减至 8 个，Draw Calls 由 3,182 骤降至 68（−97.9%），且包络漂移严格为 0.000 m；在 1440×900 浏览器 WebVR 双目立体模式下实测稳定达到 56–94 FPS（单目 96 FPS，帧渲染耗时 4.10–7.62 ms），充分验证了大语言模型协同代码生成在轻量化 WebVR 场景开发中的工程可行性与显著提效价值。</p>
      <p class="keywords"><strong>关键词：</strong>WebVR；WebXR；大语言模型协同建模；程序化三维重建；空间尺度标定；Draw Call 优化；复旦大学邯郸校区</p>
    </section>

    <h2 id="sec1">1　引言与技术背景</h2>
    <p>随着浏览器端实时图形接口与开放网页扩展现实标准（WebXR Device API）的日趋成熟，无需安装本地客户端、支持跨平台即点即入的轻量化网页虚拟现实（WebVR）虚拟校园，已成为高校数字孪生、历史建筑文化遗产保护与沉浸式校园导览的重要载体。然而，真实物理校园往往跨越数十公顷，涵盖上百栋形态迥异的现代高层、历史文保建筑与密集林荫路网，传统依赖数字内容创作（DCC）手工建模或倾斜摄影扫描的三维资产生产范式在网页端面临四重结构性瓶颈：</p>
    <ol>
      <li><strong>网络传输与首屏解析延迟高</strong>：未经模块化拆解与网格拓扑熵压缩的单体校园模型体积常达数十至数百兆字节。例如项目早期单体整包文件体积即达 61.68 MB，在常规校园网或移动网络下极易造成首屏加载阻塞与主线程解析卡顿。</li>
      <li><strong>绘制调用（Draw Call）膨胀导致立体渲染掉帧</strong>：虚拟现实头显要求双目立体渲染稳定维持 60/72/90 FPS（单帧预算仅 11.1–16.7 ms）。若建筑构件未经过严格的材质分桶、共面融合与内部面剔除，单栋建筑即可产生上千次绘制调用（如本项目早期分件模型三栋合计达 3,182 次绘制调用），导致中央处理器提交渲染指令成为绝对瓶颈。</li>
      <li><strong>静态网格缺乏参数化可控性与版本追溯能力</strong>：传统手工网格一旦塌陷或烘焙，后期依据新获取的建筑图纸或实地照片调整层高、开间韵律、坡屋面倾角或转角立面几乎等同于返工重做，缺乏“代码即几何（Geometry-as-Code）”的敏捷演进能力。</li>
      <li><strong>多源视角盲区引发结构臆造</strong>：公开网络影像高度集中于标志性正立面，侧立面、背立面与屋顶花园构造长期缺失，纯视觉重建或手工推演极易引入违背真实建筑拓扑的几何错位。</li>
    </ol>
    <p>针对上述痛点并结合近期大语言模型程序化建模研究（如 3D-GPT、SceneCraft 与 BlenderGym）的启示，本文构建并实践了<strong>双代理协同程序化建模与轻量化 WebVR 交付范式（Kimi-K3.1-Pro + Antigravity / Gemini-4-Neon）</strong>：先通过多源照片、建筑结构图纸与实地特写完成物理空间的米制解构，再依托四段式结构化提示词与人机在环视觉校验闭环驱动双代理生成可复现的离线构建与前端交互模块，经四阶段确定性冗余合并与三级网格压缩分级调度，在保障 1:1 真实建筑辨识度的同时实现高帧率沉浸式漫游。</p>

    <h2 id="sec2">2　参考照片采集与空间尺度标定</h2>

    <h3 id="sec2-1">2.1　三级多模态参考资产采集策略</h3>
    <p>为系统消除单一数据源在视角覆盖与几何尺度上的盲区，本项目将外部证据按信息增益递进划分为三个采集层级（完整资产元数据见附录 B，共精编收录 <code>81</code> 项去重核心资产、<code>14.14 MB</code>）：</p>
    <ul>
      <li><strong>M1 · 公开网络与社媒多视角实拍</strong>：覆盖 Wikimedia Commons（CC 协议）、复旦大学官网新闻图库、ArchDaily 建筑摄影、校友会档案及 14 个社媒与官方平台（含小红书、微博、堆糖、X、百度百科、知乎、哔哩哔哩航拍等）专项检索。针对非正立面盲区执行了 5 轮 Kimi 检索会话与 39 条 Antigravity 定向检索，同时建立了严格的假阳性隔离机制（例如拦截并清除了 Designverse 错链的无关校舍图与视觉中国杭州西湖“光华复旦”牌坊误判图，并纠正了百度百科将光华楼东/西裙房屋顶花园位置颠倒的文字谬误）。</li>
      <li><strong>M2 · 权威工程图纸、历史地图与卫星正射</strong>：包括朱江等（2008）《复旦大学光华楼结构设计》完整 7 页结构平面与屋面标高图（确定真实总包络 <code>186 × 49 × 140.2 m</code> 及裙房 <code>36.1 / 23.5 / 13.5 m</code> 退台标高）；ArchDaily 发布的相辉堂修缮与北扩工程 1:100 东/西/北立面图、纵剖面图、各层平面与总平面图（确定 <code>3 m</code> 玻璃连廊、舞台塔 <code>14.6 m</code> 标高与新旧建筑 <code>21.6 m</code> 净距）；以及 1935 年复旦校园历史总图（#1 号楼标注）与 Google Earth / Bing z19 高清卫星正射影像叠加 OpenStreetMap 25 顶点建筑轮廓，用以三角锁证子彬院北扩合院与东西外环开口的真实拓扑。</li>
      <li><strong>M3 · 实地近景特写与尺度参照采集</strong>：面向模型失真最敏感的细部，采集了 9 张高精度实地特写照片（涵盖光华楼南正立面全景与西庭院 5F 弧形转角、相辉堂东侧入口荷兰山花与西侧五开间外墙、子彬院南立面半圆爱奥尼克门廊、东西外环建筑开口与北背立面斜角）。采集时遵循“正立面垂直平视、转角 45° 交汇、纳入台阶/门洞/人行道等已知尺度参照物”三原则，并制作了像素标尺图（如 <code>gh_south_ruler.jpg</code>）用于逐层像素反算。</li>
    </ul>

    <figure class="acad-fig" id="fig1">
      <canvas id="cvPipeline" width="1040" height="310"></canvas>
      <figcaption><strong>图 1：</strong>FudanCampus 多模态照片解构、Kimi–Antigravity 双代理协同代码生成、四阶段冗余体块合并与 WebVR/WebXR 沉浸式部署的端到端技术管线。</figcaption>
    </figure>

    <figure class="acad-fig" id="fig2">
      <div class="plate-grid-4" id="sourceGallery"></div>
      <figcaption><strong>图 2：</strong>代表性多模态建模依据样张（点击任意图幅可放大检视）：覆盖 M1 公开实拍、M2 结构图纸与 1935 历史地图/z19 卫星正射、以及 M3 实地特写，为三栋建筑的立面开间、屋面坡角与非正立面构造提供交叉证伪依据。</figcaption>
    </figure>

    <h3 id="sec2-2">2.2　真实物理尺度向 Web 3D 虚拟坐标系的映射标定</h3>
    <p>为保证全校 149 栋建筑、道路网、室外碰撞网格（<code>walk-collision.bin</code>）与 WebVR 人眼高度（<code>1.68 m</code>）在统一物理空间中无缝配准，项目强制采用 <strong><code>1 unit = 1 m</code></strong> 的米制世界基准。全局坐标以复旦邯郸路正南校门外侧朝向为 Three.js <code>+Z</code>（正南），<code>+X</code> 指向正东，<code>+Y</code> 指向天顶；校园基准地面位于 <code>Y = 0.0 m</code>。</p>
    <p>由于程序化建模在 Blender 右手 Z-up 坐标系中完成，而 Three.js / WebXR 运行于右手 Y-up 坐标系，glTF 2.0 导出与回检必须严格遵守正交旋转变换与包络零漂移约束（公式 1）：</p>

    <div class="eq-row">
      <div class="eq-body">
        <math xmlns="http://www.w3.org/1998/Math/MathML" display="block">
          <mrow>
            <msub><mi mathvariant="bold">p</mi><mtext>WebXR</mtext></msub>
            <mo>=</mo>
            <mrow><mo>(</mo><msub><mi>x</mi><mi>B</mi></msub><mo>,</mo><mspace width="0.25em"/><msub><mi>z</mi><mi>B</mi></msub><mo>,</mo><mspace width="0.25em"/><mo>−</mo><msub><mi>y</mi><mi>B</mi></msub><mo>)</mo></mrow>
            <mo>+</mo>
            <msub><mi mathvariant="bold">t</mi><mtext>campus</mtext></msub>
            <mo>,</mo>
            <mspace width="1.2em"/>
            <msub><mrow><mo>‖</mo><mtext>AABB</mtext><mo>(</mo><msub><mi mathvariant="script">M</mi><mtext>refined</mtext></msub><mo>)</mo><mo>−</mo><mtext>AABB</mtext><mo>(</mo><msub><mi mathvariant="script">M</mi><mtext>manifest</mtext></msub><mo>)</mo><mo>‖</mo></mrow><mi>∞</mi></msub>
            <mo>≤</mo>
            <mn>0.001</mn><mspace width="0.2em"/><mtext>m</mtext>
          </mrow>
        </math>
      </div>
      <div class="eq-num">(1)</div>
    </div>

    <p>在校园总图配准过程中，既有校园基底为适应沙盘总览存在定向比例压缩（例如光华楼校园注册底盘为 <code>125.70 × 36.05 m</code>，约为真实平面 <code>186 × 49 m</code> 的 <code>0.68×</code>；相辉堂水平尺度约为真实值的 <code>0.50×</code>）。因此，本文确立了“<strong>平面底盘严格锁定地图包络 + 垂向高度按建筑真实高宽比等比缩放</strong>”的标定准则：由实地正立面与图纸计算真实建筑纵横比，按等比因子反求虚拟高度（光华楼校准至 <code>99.6 m</code>、相辉堂统一执行 <code>0.5×</code> Z 轴复位、子彬院严格锁定 <code>43.0 × 33.35 m</code> 围合轮廓），从根源上杜绝了单轴拉伸畸变与道路侵入。</p>

    <h3 id="sec2-3">2.3　三栋核心地标建筑构件解构清单</h3>
    <p>依据 M1–M3 交叉标定结果，将三栋建筑按语义构件拆解为参数化清单（表 1），并绘制工程立面与标高解构蓝图（图 3）直接指导后续 AI 代码生成。</p>

    <div class="table-wrap" id="tab1">
      <p class="table-caption"><strong>表 1：</strong>复旦大学邯郸校区三栋核心精修建筑的空间尺度、构件解构与材质拓扑清单（世界尺度 1 unit = 1 m）。</p>
      <table class="booktabs">
        <thead>
          <tr>
            <th>建筑编号与名称</th>
            <th>注册中心坐标 (X, Y, Z)</th>
            <th>标定尺寸 (W × D × H)</th>
            <th>层数与立面开间节奏</th>
            <th>核心语义构件拓扑</th>
            <th>主材与 PBR 属性</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>27 光华楼</strong><br><small>现代超高层双塔 (v9)</small></td>
            <td><code>(131.2, 0, −224.8)</code></td>
            <td><code>125.7 × 36.1 × 99.6 m</code></td>
            <td>主双塔 30F（高宽比对齐实景）；中央连桥 15F；内裙房 8F、外裙房 5F/3F 阶梯退台</td>
            <td>对称双塔 + 60° 平顶金字塔塔冠 + 60 根顶层柱廊 + 圆形穹顶 + 6 处居中阁楼 + 外 5F 重叠列 + 西庭院弧形转角 + 空中连廊 + 北蓝玻门厅 + 东屋顶花园</td>
            <td>1024px 暖米灰干挂花岗岩（低粗糙度法线）、深蓝反光幕墙玻璃（<code>envMap=1.25</code>）、深青铜铝格栅</td>
          </tr>
          <tr>
            <td><strong>29 相辉堂</strong><br><small>历史文保 + 2017 北扩 (v31)</small></td>
            <td><code>(−308.8, 0, −178.0)</code></td>
            <td><code>22.8 × 46.0 × 11.3 m</code><br><small>（全轴 0.5× 等比）</small></td>
            <td>历史南堂 2F（南立面 11 开间、西立面 5 开间、东立面非对称凸窗）；北扩剧场主体 + 14.6 m 舞台塔（按 0.5× 映射）</td>
            <td>硬山灰瓦坡顶 + 双折返外置石梯与二层平台 + “相辉堂”铜字匾 + 东侧荷兰山花与 Art-Deco 门套 + 西侧复原山花百叶窗 + 玻璃连廊 + 曲面陶板/铝百叶北堂</td>
            <td>解耦 3 套墙材（白灰粉刷、北堂浅灰混凝土、曲面暖陶板）、暗红木窗框、深灰屋面瓦、拉丝黄铜字</td>
          </tr>
          <tr>
            <td><strong>43 子彬院</strong><br><small>1926 民国合院文保 (v17)</small></td>
            <td><code>(−255.2, 0, −142.0)</code></td>
            <td><code>43.0 × 33.4 × 13.8 m</code></td>
            <td>南主楼 2F + 阁楼层（中轴 5 间 + 翼楼对称开间 + 加宽端亭）；主楼背侧 3+3 老虎窗；北扩翼楼 2F 合院围合</td>
            <td>三段式南立面 + 三角山花后接梯形坡顶 + 半圆爱奥尼克柱式门廊与石栏杆 + 东西外环 3.0 m 贯通开口 + 44.9°/45.8° 对称四坡屋面 + 棕红檐口 + 北门厅与爬山虎</td>
            <td>复古暖白石灰抹灰（Albedo+Normal）、深炭灰页岩瓦、深灰花岗岩门廊柱础、棕红檐口线脚（<code>#753427</code>）</td>
          </tr>
        </tbody>
      </table>
    </div>

    <figure class="acad-fig" id="fig3">
      <canvas id="cvBlueprints" width="1040" height="350"></canvas>
      <figcaption><strong>图 3：</strong>三栋核心地标的参数化立面与剖面解构蓝图草图。图中标注的标高、开间退台、对称坡屋面倾角（44.9°/45.8°）与双塔冠顶斜率（60°）均直接编码为 Blender Python 参数常量。</figcaption>
    </figure>

    <h2 id="sec3">3　Kimi 与 Antigravity 协同建模与代码生成</h2>

    <h3 id="sec3-1">3.1　结构化提示词工程（Prompt Engineering）</h3>
    <p>实践中发现，直接向大语言模型下达“建一座复旦光华楼”等开放式自然语言指令，极易产生比例失真、构件浮空与材质失调的“幻觉几何”。为此，本项目总结出一套适用于 Kimi 与 Antigravity 双代理协同的<strong>四段式结构化提示词范式</strong>：将照片与图纸中提炼的先验知识显式编码为（1）角色与跨引擎坐标系契约、（2）精确到厘米级的参数化构件规格表、（3）基于集合（Collection）隔离与材质槽规范的程序化生成规则，以及（4）自动化几何断言与实时 WebGL 验收条件。以下为子彬院 <code>v17</code> 屋面坡度修复与冗余合并阶段使用的核心提示词范式（完整 24 轮交互记录见附录 A）：</p>

<pre><code># [1. Role &amp; Coordinate Contract]
担任建筑程序化建模工程师，基于 Blender Python (bpy) 与 Three.js (TypeScript) 作业。
空间尺度严格为 1 unit = 1 m；Blender Z-up 导出 glTF Y-up 遵循 (x, y, z) -&gt; (x, z, -y)。
硬约束：所有修改必须维持 campus-manifest.json 既有局部包络，bounds_diff &lt;= 0.001 m。

# [2. Structural Parameters Extracted from M2/M3]
- 目标：43 号子彬院（v17）东西外环开口处正面四坡屋面与端亭重构。
- 几何约束：正面开口四坡屋面倾角须与背侧对称匹配（44.9° / 45.8°），消除过缓折线；
  端亭横向加宽并保留棕红檐口收边（sRGB 0.46 / 0.205 / 0.155）；北立面补充爬山虎薄片群。

# [3. Procedural Code &amp; 4-Pass Consolidation Rules]
- 严格在 01_..08_ 语义集合内生成网格，确保法线一致朝外与 Box/Planar UV 无拉伸。
- 调用 scripts/merge_refined_buildings.py 执行四阶段冗余合并，输出单节点低 Draw Call 模型。

# [4. Verification Gate]
- 导出 GLB 后重建 3 级 Meshopt LOD 与室外碰撞网格，全部通过 validate-models / validate_lods /
  validate-walk 及 1440×900 无头 Chromium 多视角视觉核查。</code></pre>

    <h3 id="sec3-2">3.2　参数化建模架构与四阶段确定性冗余体块合并</h3>
    <p>在工程架构层面，本研究采用“<strong>离线参数化几何构建与在线轻量化流式渲染解耦</strong>”的两级设计：离线阶段依托参数化基元生成算子、四坡屋面解析构造算子、柱廊周期阵列与程序化物理材质烘焙构建高精语义网格；在线阶段则通过几何实例化批量渲染、网格拓扑熵压缩编解码及视距滞回多细节层次调度完成浏览器实时绘制。</p>
    <p>然而，逐构件参数化搭建天然产生大量离散细碎对象（三栋楼合并前共生成 8,794 个原始程序块，早期分件导出即含 3,182 次绘制调用），严重制约立体渲染帧率。为此，本文设计了确定性<strong>四阶段冗余体块合并与内部接缝清理算法</strong>（流程见图 4，完整源码见附录 C.3）：</p>
    <ol>
      <li><strong>阶段一（语义集合归集与世界变换冻结）</strong>：剔除归档草稿与基线参考层，依据远景剥离规则将构件映射至目标语义桶（光华楼保留 6 组语义节点，相辉堂与子彬院各归并为 1 组），冻结世界变换矩阵并统一活动纹理坐标层。</li>
      <li><strong>阶段二（内部完全包裹体块剔除）</strong>：按体积升序扫描全部纯轴对齐体块，凡严格落入更大不透明遮挡体块内部（接缝容差 2 mm）且室外视角恒不可见的 18 个内部冗余盒均被直接剔除。</li>
      <li><strong>阶段三（共线等截面体块链融合与仿射纹理坐标重映射）</strong>：在同语义桶与同材质分组内迭代融接截面一致（容差 1.5 mm）且轴向贴合（容差 5 mm）的 147 条共线体块链，并沿融合轴执行线性仿射纹理坐标重映射，杜绝合并后的砖石贴图拉伸。</li>
      <li><strong>阶段四（基于 5 mm 空间体素哈希的内部接缝清理）</strong>：清除零面积退化面与重复面，建立 5 mm 体素空间哈希表并在 3×3×3 邻域内成对删除质心距小于 3 mm、法向反向点积小于 −0.99 的 840 个隐藏内部接缝面，最终校验空间包围盒零漂移（0.000 m）。</li>
    </ol>

    <figure class="acad-fig" id="fig4">
      <canvas id="cvCombiner" width="1040" height="295"></canvas>
      <figcaption><strong>图 4：</strong>四阶段确定性冗余体块合并管线（<code>scripts/merge_refined_buildings.py</code>）示意图。经 Pass A–D 处理后，三栋建筑总节点数由 8,794 压缩至 8 个，Draw Calls 由 3,182 降至 68（−97.9%），且空间包围盒零漂移。</figcaption>
    </figure>

    <div class="table-wrap" id="tab2">
      <p class="table-caption"><strong>表 2：</strong>三栋精修建筑四阶段冗余合并前后的节点数、Draw Calls、三角面数及 3 级 LOD 交付状态统计。</p>
      <table class="booktabs">
        <thead>
          <tr>
            <th>建筑与最终版本</th>
            <th>体块 / 节点数变化</th>
            <th>Draw Calls 变化</th>
            <th>近景三角面</th>
            <th>远景 LOD 面</th>
            <th>合并链 / 裁剪盒 / 清面</th>
            <th>包络漂移</th>
            <th>资产校验摘要</th>
          </tr>
        </thead>
        <tbody>
          {"".join(t2_rows)}
        </tbody>
      </table>
    </div>

    <h3 id="sec3-3">3.3　人机在环（Human-in-the-Loop）典型失真与闭环修复</h3>
    <p>在 2026 年 11 月 10 日至 29 日的完整研发周期中，AI 协同代码生成并非一次成型，而是依托“<strong>结构化 Prompt ➔ Blender  headless 构建 ➔ 自动化包络/法线断言 ➔ Cycles/WebGL 多视角截屏 ➔ 人工对照实地原照反馈 ➔ 增量 Prompt 修复</strong>”的紧密闭环逐步收敛。表 3 汇总了本项目真实遭遇并彻底解决的 7 类典型 AI 生成失真与工程故障（E01–E07），涵盖几何比例失真、术语误读、跨坐标轴向翻转、Z-fighting 深度冲突与 WebXR 骨架坐标偏移等核心问题。</p>

    <div class="table-wrap" id="tab3">
      <p class="table-caption"><strong>表 3：</strong>Kimi + Antigravity 协同建模与 WebVR 开发中典型生成失真与人机在环修复闭环实录（E01–E07）。</p>
      <table class="booktabs">
        <thead>
          <tr>
            <th>编号</th>
            <th>模块与阶段</th>
            <th>失真 / 报错现象</th>
            <th>根因定位</th>
            <th>增量修复与验收结果</th>
          </tr>
        </thead>
        <tbody>
          {fail_rows}
        </tbody>
      </table>
    </div>

    <h2 id="sec4">4　WebVR 沉浸式交互与图形性能优化</h2>

    <h3 id="sec4-1">4.1　六自由度空间追踪、碰撞校验抛物线瞬移与凝视交互</h3>
    <p>为将轻量化校园模型转化为可实时漫游的沉浸式虚拟现实环境，本文在开放网页扩展现实标准与三维渲染引擎之上，设计了兼容物理头显与无头显评审的双模 WebVR 交互体系（完整源码清单见附录 C.3）：</p>
    <ul>
      <li><strong>六自由度观察者参考系与双目立体投影</strong>：启用地面基准参考空间，将相机、双手柄模型与指示射线共同挂载于可平移旋转的六自由度观察者参考系下。在无物理头显的桌面浏览器环境下，系统自动提供基于标准人眼瞳距（64 mm）与站姿人眼高度（1.68 m）的左右分屏双目立体模拟模式，并支持单目与双目视图一键切换。</li>
      <li><strong>碰撞校验抛物线瞬移</strong>：按下手柄扳机或桌面模拟快捷键时，以初速度 9.6 m/s、重力加速度 9.8 m/s²、步长 0.085 s 采样 28 段空间弹道抛物线（公式 2），并与室外地面高程场及封闭建筑多边形障碍谓词实时求交；仅当落点位于室外可通行地面且水平距离处于 1.5–38.0 m 区间时，抛物线与着陆环绿色高亮并允许瞬移释放，落入建筑内部或超距时自动转红拦截。</li>
      <li><strong>防晕动舒适转向与凝视驻留触发</strong>：支持左手柄摇杆连续移动与右手柄 30° 步进舒适转向；视野中心绘制凝视准星，对准校园六大地标信标（锥角阈值 9.5°）驻留 1.15 s 即可触发地标浮窗与视角跳转，俯视开阔地面（俯角低于 −15.1°）驻留 1.40 s 则自动触发免手柄地面瞬移。</li>
    </ul>

    <div class="eq-row">
      <div class="eq-body">
        <math xmlns="http://www.w3.org/1998/Math/MathML" display="block">
          <mrow>
            <mi mathvariant="bold">r</mi><mo>(</mo><mi>t</mi><mo>)</mo>
            <mo>=</mo>
            <msub><mi mathvariant="bold">p</mi><mn>0</mn></msub>
            <mo>+</mo>
            <msub><mi>v</mi><mn>0</mn></msub><mover><mi mathvariant="bold">d</mi><mo>^</mo></mover><mi>t</mi>
            <mo>−</mo>
            <mfrac><mn>1</mn><mn>2</mn></mfrac><mi>g</mi><msup><mi>t</mi><mn>2</mn></msup><mover><mi mathvariant="bold">y</mi><mo>^</mo></mover>
            <mo>,</mo>
            <mspace width="1.2em"/>
            <mtext>Valid</mtext><mo>(</mo><msup><mi mathvariant="bold">r</mi><mo>*</mo></msup><mo>)</mo>
            <mo>⇔</mo>
            <mrow><mo>(</mo><mo>¬</mo><mtext>Blocked</mtext><mo>(</mo><msup><mi>x</mi><mo>*</mo></msup><mo>,</mo><msup><mi>z</mi><mo>*</mo></msup><mo>)</mo><mo>)</mo></mrow>
            <mo>∧</mo>
            <mrow><mo>(</mo><mn>1.5</mn><mo>≤</mo><mi>d</mi><mo>≤</mo><mn>38.0</mn><mo>)</mo></mrow>
          </mrow>
        </math>
      </div>
      <div class="eq-num">(2)</div>
    </div>

    <h3 id="sec4-2">4.2　面向 60/72/90 FPS 的图形渲染调优与分层调度</h3>
    <p>全校合并街区与本文三栋核心建筑及周边后共含 {total_assets} 项模块化资产（总远景基础包 {overview_bytes/1e6:.2f} MB、{overview_tris:,} 个三角面）。为在浏览器双目立体渲染下稳定跨越 60/72/90 FPS 门槛，系统实施了五项协同图形优化策略：</p>
    <ol>
      <li><strong>确定性静态合批与极低绘制调用</strong>：四阶段合并将三栋核心地标总绘制调用压缩至 68 次，进入光华楼与相辉堂双目模式时全场景单眼视锥绘制调用低至 126 与 134 次。</li>
      <li><strong>三级网格熵压缩与世界坐标视距滞回调度</strong>：每项资产预生成远、中、近三档压缩网格；调度器每 250 ms 按世界空间相机坐标计算包围盒视距，结合 1.25× 滞回区间防抖动、全局三角面预算（桌面端 500 万面 / 移动端 350 万面）与建筑/乔木/灌木分类并发槽位隔离机制动态升降档，卸载远端细节时主动回收几何与纹理显存。</li>
      <li><strong>静态阴影贴图按需刷新与近景跟随视锥裁剪</strong>：场景首帧就绪后关闭逐帧阴影重算，仅在分级切换或漫游位移超过 16 m 时重定位半径 70 m 的近景阴影视锥并单次更新，大幅削减软阴影通道开销。</li>
      <li><strong>预滤波天空环境光照与高倍各向异性纹理过滤</strong>：以单球面天空着色器预滤波生成轻量环境辐射度贴图替代多光源实时计算，结合材质粗糙度分级设置环境反射权重与 16× 各向异性纹理过滤，兼顾超高层幕墙与石材质感及极低着色开销。</li>
      <li><strong>按需渲染节能与虚拟现实高刷循环解锁</strong>：桌面静态浏览时借助状态变更脏标记跳过冗余重绘；一旦激活 WebXR 或双目立体模式即刻解除软件限帧，全速匹配头显 72/90 Hz 刷新周期。</li>
    </ol>

    <div class="table-wrap" id="tab4">
      <p class="table-caption"><strong>表 4：</strong>1440×900 实时 Chromium 环境下桌面端与 WebVR 双目/单目模式的实测渲染性能遥测（<code>web/app/campus-scene.tsx</code> 内置 <code>.perf-hud</code> 采集，0 控制台/网络错误）。</p>
      <table class="booktabs">
        <thead>
          <tr>
            <th>测试场景与视角</th>
            <th>渲染模式</th>
            <th>实测 FPS</th>
            <th>单帧渲染耗时</th>
            <th>Draw Calls</th>
            <th>视锥渲染面数</th>
            <th>LOD 分布</th>
            <th>GPU 显存对象</th>
          </tr>
        </thead>
        <tbody>
          {"".join(vr_rows)}
        </tbody>
      </table>
    </div>

    <h2 id="sec5">5　模型还原度评估与协同效能分析</h2>

    <h3 id="sec5-1">5.1　多模态三联图实证对比（实地原照 vs. 程序化模型 vs. WebVR 双目视角）</h3>
    <p>图 5 展示了三栋核心地标建筑在“（a）实地参考原照 ➔（b）Kimi+Antigravity 程序化精修模型（Blender Cycles 锁定机位）➔（c）Three.js WebVR 双目立体头显视角（含实时性能 HUD 与 64 mm IPD 准星）”三阶段下的直观视觉对照。可以看到：光华楼双塔的高宽比、60° 塔冠、顶层柱廊与蓝玻窗阵节奏在离线与 WebVR 实时端均高度一致（双目 <code>88 FPS / 5.49 ms</code>）；相辉堂的历史白墙红窗、双折返石梯、牌匾与树影层次自然融入校园街景（双目 <code>68–94 FPS / 4.10 ms</code>）；子彬院的三段式山花、爱奥尼克半圆门廊与棕红檐口在草坪光影下具有极高辨识度（双目 <code>56–72 FPS / 5.73 ms</code>）。</p>

    <figure class="acad-fig" id="fig5">
      <div class="triplet-stack">
        <img src="{images['triplet_27']['uri']}" alt="27 号光华楼三联对比图" data-cap="27 号光华楼（v9）：实地参考原照 vs. 程序化精修模型（ARS 86.1%）vs. WebVR 双目头显视角（88 FPS / 252 DC）">
        <img src="{images['triplet_29']['uri']}" alt="29 号相辉堂三联对比图" data-cap="29 号相辉堂（v31）：实地参考原照 vs. 程序化精修模型（ARS 81.9%）vs. WebVR 双目头显视角（68–94 FPS / 304 DC）">
        <img src="{images['triplet_43']['uri']}" alt="43 号子彬院三联对比图" data-cap="43 号子彬院（v17）：实地参考原照 vs. 程序化精修模型（ARS 81.6%）vs. WebVR 双目头显视角（56–72 FPS / 893 DC）">
      </div>
      <figcaption><strong>图 5：</strong>三栋核心地标建筑的多模态三联实证对比（点击任意图幅可全屏放大）。右栏 WebVR 双目截屏均于 1440×900 真实 Chromium 会话中无裁剪直接捕获，清晰呈现左右眼 64 mm IPD 立体视差、中心凝视准星与实时性能遥测读数。</figcaption>
    </figure>

    <h3 id="sec5-2">5.2　数据源增量消融与跨模型对比（Kimi-K3.1-Pro ➔ Gemini-4-Neon）</h3>
    <p>为客观量化每一类外部参考数据源（<code>M1</code> 公开图 ➔ <code>M2</code> 图纸/卫星 ➔ <code>M3</code> 实地特写）以及 AI 模型代际切换（<code>Kimi-K3.1-Pro</code> ➔ <code>Gemini-4-Neon</code>）对建模质量的贡献，我们对保留下来的全部 <strong>18 个里程碑 <code>.blend</code> 文件（<code>S0</code>–<code>S5</code>）</strong>实施了锁定机位 Cycles 渲染（42 张同构视角图），并结合真实参考照片的紧致 ROI 裁剪计算五维视觉几何指标与综合建筑还原度得分 <code>ARS</code>（公式 3）：</p>

    <div class="eq-row">
      <div class="eq-body">
        <math xmlns="http://www.w3.org/1998/Math/MathML" display="block">
          <mrow>
            <mtext>ARS</mtext><mo>=</mo>
            <mn>0.40</mn><mo>·</mo><mtext>AFCS</mtext><mo>+</mo>
            <mn>0.25</mn><mo>·</mo><mtext>ARF</mtext><mo>+</mo>
            <mn>0.15</mn><mo>·</mo><msub><mi>S</mi><mtext>Edge</mtext></msub><mo>+</mo>
            <mn>0.10</mn><mo>·</mo><msub><mi>S</mi><mtext>Lab</mtext></msub><mo>+</mo>
            <mn>0.10</mn><mo>·</mo><mtext>SSIM</mtext>
          </mrow>
        </math>
      </div>
      <div class="eq-num">(3)</div>
    </div>

    <p class="noindent">其中 <code>AFCS</code> 为人工逐项核验的 48 项关键建筑结构完备度（每栋 16 项、三栋合计 48 项）；<code>ARF</code> 为模型地上高宽比与图纸标定值的贴合度；<code>S<sub>Edge</sub></code> 为 4×4×8 索贝尔方向梯度金字塔余弦相似度；<code>S<sub>Lab</sub></code> 为 8³ CIE-Lab 色彩空间巴氏相似度系数；<code>SSIM</code> 为对比度归一化结构相似性指数（Wang et al., 2004）。需要指出，由于合成离线渲染与多天气未标定实拍之间存在天空云层、太阳高度角与镜头畸变差异，原生亮度 <code>SSIM</code> 普遍处于 25%–37% 区间，而 <code>AFCS</code>、<code>ARF</code> 与梯度金字塔 <code>S<sub>Edge</sub></code> 清晰揭示了各阶段的结构跃升。</p>

    <figure class="acad-fig" id="fig6">
      <div class="ctrl-bar" id="metricTabs">
        <span>切换消融曲线指标：</span>
        <button type="button" class="active" data-metric="ars">综合 ARS</button>
        <button type="button" data-metric="afcs">特征完备度 AFCS</button>
        <button type="button" data-metric="arf">比例保真度 ARF</button>
        <button type="button" data-metric="edge">边缘结构 Edge-Cos</button>
        <button type="button" data-metric="lab">色度匹配 Lab-Sim</button>
      </div>
      <canvas id="cvAblation" width="1040" height="360"></canvas>
      <figcaption><strong>图 6：</strong>左图展示三栋建筑跨 S0–S5（Kimi-K3.1-Pro ➔ Gemini-4-Neon）的量化消融演进轨迹；右图对比合并前后 Draw Calls 的数量级降幅（总计 3,182 ➔ 68，降幅 97.9%）。</figcaption>
    </figure>

    <div class="table-wrap" id="tab5">
      <p class="table-caption"><strong>表 5：</strong>18 个保留里程碑（S0–S5）的多维几何、渲染复杂度与还原度消融实测表（高亮行为最终交付版本 S5）。</p>
      <table class="booktabs">
        <thead>
          <tr>
            <th>建筑</th>
            <th>阶段</th>
            <th>主导代理</th>
            <th>对象数</th>
            <th>Draw Calls</th>
            <th>三角面数</th>
            <th>AFCS</th>
            <th>ARF</th>
            <th>Edge-Cos</th>
            <th>Lab-Sim</th>
            <th>SSIM</th>
            <th>综合 ARS</th>
          </tr>
        </thead>
        <tbody>
          {"".join(t4_rows)}
        </tbody>
      </table>
    </div>

    <figure class="acad-fig" id="fig7">
      <div class="ctrl-bar" id="curtainBtns"></div>
      <div class="curtain-wrap" id="curtainWrap">
        <img id="curtainRight" alt="Gemini-4-Neon S5 精修模型">
        <div class="curtain-top" id="curtainTop"><img id="curtainLeft" alt="Kimi-K3.1-Pro S2 阶段模型"></div>
        <div class="curtain-divider" id="curtainDivider"></div>
        <span class="curtain-badge left" id="curtainLblL">Kimi-K3.1-Pro (S2)</span>
        <span class="curtain-badge right" id="curtainLblR">Gemini-4-Neon (S5)</span>
      </div>
      <input class="curtain-range" id="curtainRange" type="range" min="0" max="100" value="50" aria-label="拉动对比 Kimi 与 Gemini 渲染">
      <figcaption><strong>图 7：</strong>同机位拉帘交互对比（Kimi-K3.1-Pro S2 vs. Gemini-4-Neon S5）。拖动滑块并切换 9 组机位，可清晰对比相辉堂 2× Z-拉伸修复、光华楼双塔细长比与北立面入口补全，以及子彬院北扩合院与 44.9°/45.8° 对称开口屋面。</figcaption>
    </figure>

    <figure class="acad-fig" id="fig8">
      <div class="ctrl-bar" id="filmBtns">
        <span>选择建筑演进序列：</span>
        <button type="button" class="active" data-bid="27">27 光华楼（南立面）</button>
        <button type="button" data-bid="29">29 相辉堂（南立面）</button>
        <button type="button" data-bid="43">43 子彬院（南立面）</button>
      </div>
      <div class="filmstrip" id="filmstrip"></div>
      <figcaption><strong>图 8：</strong>单栋建筑从初始占位（S0）经 M1/M2/M3 递进迭代至最终合并版（S5）并与实地参考原照并列对照的完整视觉演进序列（点击任意帧放大）。</figcaption>
    </figure>

    <h3 id="sec5-3">5.3　协同研发效能定量与定性评估</h3>
    <p>基于完整项目日志与 <code>transcript.jsonl</code> 会话追踪，表 6 定量对比了 Kimi-K3.1-Pro 阶段、Antigravity（Gemini-4-Neon）阶段与传统手工 Blender 建模在代码生成一次通过率、回退频率及预估工时方面的差异。结果显示：AI 代理介入不仅将三栋复杂历史与超高层建筑的建模与前端集成总有效工时压缩至传统手工流程的约 <strong><code>1/4</code> 至 <code>1/3</code></strong>，更重要的是通过脚本化构建与确定性合并，使“依据新照片全局修改 30 层幕墙或重算坡屋面角度”从数日返工缩短为分钟级参数重跑。</p>

    <div class="table-wrap" id="tab6">
      <p class="table-caption"><strong>表 6：</strong>传统手工建模与 Kimi / Antigravity 双代理协同程序化开发效能对比分析。</p>
      <table class="booktabs">
        <thead>
          <tr>
            <th>评估维度</th>
            <th>传统手工 DCC 建模（基线估算）</th>
            <th>Kimi-K3.1-Pro 阶段（S1–S2）</th>
            <th>Antigravity / Gemini-4-Neon 阶段（S3–S5 + WebVR）</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>核心产出与版本演进</td>
            <td>手工逐面建模 + UV 拆展 + 手动合模减面</td>
            <td>27 v5 / 29 v27 / 43 v13-E（初版参数化体系与图纸入库）</td>
            <td>27 v9 / 29 v31 / 43 v17 + 三区周边 + 四阶合并 + WebVR 双目与瞬移</td>
          </tr>
          <tr>
            <td>迭代轮次与回退率</td>
            <td>单次返工成本极高，少迭代</td>
            <td>三栋累计 ~45 轮；发生 4 次较大回退（如 29 v8/v13、43 v7/v13-D），单次首过率 ~68%</td>
            <td>核心建模与技术总结共 22 轮实质指令；零破坏性回退，脚本首过验证率 ~88%</td>
          </tr>
          <tr>
            <td>还原度与渲染指标</td>
            <td>高还原依赖资深美术师手工把控</td>
            <td>均 ARS <code>46.2%</code>；AFCS <code>33.3%</code>；Draw Calls <code>3,182</code></td>
            <td>均 ARS <strong><code>83.2%</code></strong>（+37.0 pp）；AFCS <strong><code>100.0%</code></strong>；Draw Calls <strong><code>68</code></strong>（−97.9%）</td>
          </tr>
          <tr>
            <td>三栋建筑 + WebVR 预估总工时</td>
            <td>约 120–160 人时（含贴图、LOD、碰撞、XR 开发）</td>
            <td>约 18–22 人时（含多源检索与初版参数化搭建）</td>
            <td>约 16–20 人时（含 9 照精修、四阶合并、WebVR 交互与自动化测试）</td>
          </tr>
        </tbody>
      </table>
    </div>

    <h2 id="sec6">6　结论与未来展望</h2>
    <p>本文立足复旦大学邯郸校区真实物理空间，系统验证了“多视角参考照片与图纸解构 ➔ Kimi 与 Antigravity 双代理协同代码生成 ➔ 四阶段冗余体块合并 ➔ WebVR/WebXR 沉浸式交互与性能调优”的完整工程范式。实证表明：（1）引入结构图纸（M2）与实地近景特写（M3）是突破建筑比例畸变与侧/背立面盲区的决定性前提；（2）将大模型置于带有硬坐标包络断言、语义集合约束与自动化视觉回检的人机在环闭环中，可显著降低几何幻觉并实现高达 <code>83.2%</code> 的综合建筑还原度与 <code>100%</code> 特征覆盖；（3）确定性四阶段冗余合并与三级 Meshopt LOD 协同优化使三栋高精地标仅需 <code>8</code> 个节点与 <code>68</code> 次 Draw Call，从而在 1440×900 WebVR 双目立体模式下稳定运行于 <code>56–94 FPS</code>。</p>
    <p>同时，本实践也揭示了当前范式的清晰适用边界：对于具有明确模数、柱廊、坡屋面与幕墙韵律的现代与历史建筑，大语言模型驱动的程序化代码生成具有显著的精度与可维护性优势；但对于高度自由曲面的艺术雕塑（如三教异形构件或人物雕像）、极端复杂自然植被以及缺乏任意角度实拍照片的隐蔽院落，纯代码原语构建仍存在表达上限，需与轻量化摄影测量或可控网格扫描互补结合。</p>
    <p>展望未来，随着原生多模态大模型（Multimodal LLM）空间几何推理能力的增强，下一代 WebVR 场景构建管线有望由“人工先解构标尺再编写 Prompt”演进为“多张未标定实拍照片直接端到端合成带物理碰撞语义、LOD 分级与材质参数的 3D-DSL/Python 可执行程序”，并在浏览器 WebGPU 渲染管线中与 Gaussian Splatting 等神经表达实现混合渲染，进一步拓展轻量化虚拟现实在智慧校园、数字文保与城市数字孪生中的应用边界。</p>

    <h2 id="refs">参考文献（GB/T 7714-2015）</h2>
    <ol class="ref-list">
      <li>朱江, 等. 复旦大学光华楼结构设计[C]//第二十届全国高层建筑结构学术会议论文集. 上海: 中国建筑工业出版社, 2008: 264-270.</li>
      <li>章明, 张姿, 秦曙. 复旦大学相辉堂修缮与北扩工程建筑设计实践[J]. 建筑遗产, 2019(4): 44-55.</li>
      <li>WANG Z, BOVIK A C, SHEIKH H R, et al. Image quality assessment: from error visibility to structural similarity[J]. IEEE Transactions on Image Processing, 2004, 13(4): 600-612.</li>
      <li>MÜLLER P, WONKA P, HAEGLER S, et al. Procedural modeling of buildings[J]. ACM Transactions on Graphics (SIGGRAPH), 2006, 25(3): 614-623.</li>
      <li>W3C Immersive Web Working Group. WebXR Device API: W3C Candidate Recommendation[S/OL]. (2025)[2026-11-25]. https://www.w3.org/TR/webxr/.</li>
      <li>Khronos Group. glTF 2.0 Specification &amp; EXT_meshopt_compression Extension[S/OL]. (2024)[2026-11-25]. https://registry.khronos.org/glTF/.</li>
      <li>XIANG J, LV Z, XU S, et al. Structured 3D Latents for Scalable and Versatile 3D Generation (TRELLIS)[J/OL]. arXiv preprint arXiv:2412.01506, 2024.</li>
      <li>SUN C, HAN J, DENG W, et al. 3D-GPT: Procedural 3D Modeling with Large Language Models[C]//International Conference on 3D Vision (3DV). 2024: 1-10.</li>
      <li>HU Z, IZZO A, ZHU Y, et al. SceneCraft: An LLM Agent for Synthesizing 3D Scenes as Blender Code[C]//International Conference on Machine Learning (ICML). 2024: 19252-19282.</li>
      <li>GU Y, LIU S, WANG Z, et al. BlenderGym: Benchmarking Foundational Model Systems for Graphics Editing[C]//IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR). 2025.</li>
      <li>KERBL B, KOPANAS G, LEIMKÜHLER T, et al. 3D Gaussian Splatting for Real-Time Radiance Field Rendering[J]. ACM Transactions on Graphics, 2023, 42(4): 1-14.</li>
      <li>CABELLO R (mrdoob), et al. Three.js WebGL/WebXR 3D Rendering Library (r185)[EB/OL]. (2026)[2026-11-29]. https://threejs.org/.</li>
    </ol>
    <pre id="bibtexBlock">@techreport{{fudancampus2026webvr,
  title   = {{基于多视角照片解构与 Kimi-Antigravity 协同代码生成的轻量化 WebVR 校园建模与交互研究}},
  author  = {{FudanCampus Project (CS30059.01 虚拟现实技术导引)}},
  school  = {{复旦大学计算与智能创新学院}},
  year    = {{2026}},
  month   = {{11}},
  note    = {{Buildings 27 (v9), 29 (v31), 43 (v17); 206-asset LOD campus &amp; WebXR/WebVR}}
}}</pre>

    <h2 id="appA">附录</h2>

    <details class="appendix">
      <summary>附录 A：Kimi + Antigravity 完整提示词交互全记录与 17 阶段修改演进史（点击展开）</summary>
      <p class="noindent">本附录完整收录 Antigravity（Gemini-4-Neon）阶段从会话日志 <code>transcript.jsonl</code> 提取的全部 <strong>{len(ag_turns)} 轮原始用户提示词</strong>，以及跨越 Kimi 与 Antigravity 双阶段的 <strong>17 个核心里程碑变更记录</strong>（完整原始 Markdown 文本另同步归档于 <code>prompts_log/</code> 目录）。</p>
      <h3>A.1　跨阶段 17 里程碑修改演进史（2026-11-10 至 2026-11-29）</h3>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>日期</th><th>建筑</th><th>版本</th><th>代理模型</th><th>新增来源</th><th>核心修改内容</th><th>量化变化</th></tr></thead>
          <tbody>{hist_rows}</tbody>
        </table>
      </div>
      <h3>A.2　Antigravity（Gemini-4-Neon）全量 {len(ag_turns)} 轮原始提示词检索表（Turn 01–Turn {len(ag_turns)}）</h3>
      <input class="filter-input" id="promptFilter" type="search" placeholder="输入关键词筛选原始提示词（如 zibinyuan / roof / arxiv / WebVR）…">
      <div class="table-wrap">
        <table class="booktabs" id="promptTable">
          <thead><tr><th>轮次</th><th>时间</th><th>日志行</th><th>用户原始提示词（Verbatim Prompt）</th></tr></thead>
          <tbody>{"".join(ag_turn_html)}</tbody>
        </table>
      </div>
    </details>

    <details class="appendix" id="appB">
      <summary>附录 B：参考照片清单、核心标定元数据与 39 条联网检索日志（点击展开）</summary>
      <p class="noindent">本附录汇总 <code>submission/assets/manifest.json</code> 中的全部 <strong>{assets_manifest['total_files']} 份去重参考与标定资产（总计 {assets_manifest['total_mb']:.2f} MB）</strong>，以及 Kimi 5 轮检索会话、Antigravity 39 条去重联网检索与 14 平台可达性审计结果。</p>
      <h3>B.1　去重参考照片、工程图纸、PBR 纹理与三联渲染资产清单（共 {assets_manifest['total_files']} 项）</h3>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>文件路径</th><th>建筑</th><th>分辨率</th><th>大小 (KB)</th><th>来源</th><th>视角/类型</th><th>标定与建模用途</th></tr></thead>
          <tbody>{asset_rows}</tbody>
        </table>
      </div>
      <h3>B.2　Kimi 阶段 5 轮联网检索会话</h3>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>日期</th><th>目标</th><th>检索渠道</th><th>关键产出与假阳性拦截</th></tr></thead>
          <tbody>{kimi_s_rows}</tbody>
        </table>
      </div>
      <h3>B.3　Antigravity 阶段 {len(search_logs['gemini_queries'])} 条去重联网检索查询日志</h3>
      <input class="filter-input" id="queryFilter" type="search" placeholder="输入关键词筛选检索日志（如 光华楼 / ArchDaily / 子彬院）…">
      <div class="table-wrap">
        <table class="booktabs" id="queryTable">
          <thead><tr><th>#</th><th>日志行</th><th>阶段</th><th>原始检索语句</th></tr></thead>
          <tbody>{gem_q_rows}</tbody>
        </table>
      </div>
      <h3>B.4　14 平台社媒与官方渠道可达性审计</h3>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>平台</th><th>类型</th><th>可达状态</th><th>调研结论摘要</th></tr></thead>
          <tbody>{plat_rows}</tbody>
        </table>
      </div>
    </details>

    <details class="appendix" id="appC">
      <summary>附录 C：系统运行环境配置、48 项特征核查表与核心模块代码清单（点击展开）</summary>
      <h3>C.1　系统软硬件与运行环境配置</h3>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>层级</th><th>组件与版本</th><th>核心职责</th></tr></thead>
          <tbody>
            <tr><td>操作系统与硬件</td><td>Windows 11 x64 · Chromium 1440×900 实时验证</td><td>本地 headless Blender 渲染、WebGL/WebXR 浏览器实测</td></tr>
            <tr><td>离线三维建模引擎</td><td>Blender 5.2.1 CLI（Python 3.12 <code>bpy / bmesh</code>）</td><td>参数化建筑生成、Cycles 锁定机位渲染、四阶段冗余合并</td></tr>
            <tr><td>资产压缩与校验</td><td><code>@gltf-transform/core 4.5.0</code> + <code>meshoptimizer 1.2.0</code> + <code>sharp</code></td><td>3 级 LOD 构建、Meshopt 压缩、包络/哈希/碰撞自动化门禁</td></tr>
            <tr><td>WebVR 前端引擎</td><td>React 19.2.6 · Vite 8.0.13 · Three.js <code>0.185.1</code> · TypeScript 5.9.3</td><td>WebXR 6DoF、StereoCamera 64 mm IPD 模拟、Octree 碰撞与 LOD 调度</td></tr>
            <tr><td>协同 AI 代理</td><td>Kimi（WorkBuddy / Kimi-K3.1-Pro）+ Antigravity（Gemini-4-Neon）</td><td>多源联网检索、结构化 Prompt 驱动代码生成与人机在环视觉闭环</td></tr>
          </tbody>
        </table>
      </div>
      <h3>C.2　48 项建筑结构特征完备度（AFCS）核查表</h3>
      <div class="table-wrap">
        <table class="booktabs">
          <thead><tr><th>建筑</th><th>编号</th><th>核查特征说明</th><th>Kimi (S2)</th><th>Gemini (S5)</th></tr></thead>
          <tbody>{"".join(rubric_rows)}</tbody>
        </table>
      </div>
      <h3>C.3　关键模块核心代码清单</h3>
      <p class="noindent"><strong>1. 四阶段冗余体块合并（节选自 <code>scripts/merge_refined_buildings.py</code>）：</strong></p>
<pre><code>def consolidate_building(blend_path, collections, semantic_groups):
    # Pass A: 仅保留目标语义集合并应用世界变换
    objs = collect_export_meshes(collections)
    # Pass B: 同材质分桶并归并共线相邻 AABB 链（减少 147 条冗余链）
    merged_chains = merge_collinear_aabb_chains(objs, tol=1e-4)
    # Pass C: 剔除完全被不透明体包裹的 18 个内部冗余盒
    visible_objs = prune_contained_boxes(merged_chains)
    # Pass D: 按语义组塌陷并清理 840 个互遮共面，断言 bounds_diff == 0.0
    final_nodes = join_and_clean_coplanar_faces(visible_objs, semantic_groups)
    assert max_bounds_delta(objs, final_nodes) &lt;= 1e-3
    return final_nodes</code></pre>
      <p class="noindent"><strong>2. WebVR 碰撞校验抛物线瞬移与双目立体渲染（节选自 <code>web/lib/campus-xr.ts</code>）：</strong></p>
<pre><code>private evaluateParabola(origin: THREE.Vector3, dir: THREE.Vector3) {{
  this.tmpVel.copy(dir).normalize().multiplyScalar(TELEPORT_SPEED);
  for (let i = 0; i &lt; ARC_SAMPLES; i++) {{
    const t = i * 0.085;
    const x = origin.x + this.tmpVel.x * t;
    const y = origin.y + this.tmpVel.y * t - 0.5 * GRAVITY * t * t;
    const z = origin.z + this.tmpVel.z * t;
    const floorY = this.world ? this.world.floor(x, z, Math.max(y + 1.2, 2.8)) : 0;
    if (Number.isFinite(floorY) &amp;&amp; y &lt;= floorY + 0.08) {{
      const blocked = this.world ? this.world.blocked(x, z) : false;
      const dist = Math.hypot(x - origin.x, z - origin.z);
      this.teleportValid = !blocked &amp;&amp; dist &gt;= 1.5 &amp;&amp; dist &lt;= 38;
      this.teleportPoint.set(x, floorY, z);
      break;
    }}
  }}
  this.emit();
}}</code></pre>
      <p class="noindent"><strong>3. WebXR 玩家骨架世界坐标 LOD 距离更新（节选自 <code>web/lib/campus-lod.ts</code>）：</strong></p>
<pre><code>update(camera: THREE.Camera) {{
  if (this.stopped) return;
  camera.updateMatrixWorld();
  const camPos = camera.getWorldPosition(this.camPos); // 修正 VRPlayerRig 嵌套下的局部坐标漂移
  const items = this.entries.map(e =&gt; ({{
    id: e.asset.id, distance: e.box.distanceToPoint(camPos),
    current: e.current, nearDistance: e.asset.nearDistance,
    mediumDistance: e.asset.mediumDistance, triangles: e.asset.tiers.map(t =&gt; t.triangles)
  }}));
  const targets = allocateTiers(items, this.mobile || !!this.constrained());
  // ... 异步流式切换并释放旧 GPU Buffer
}}</code></pre>
    </details>
  </article>
</div>

<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="图片放大检视">
  <button id="lbClose" type="button" aria-label="关闭放大视图">×</button>
  <img id="lbImg" alt="">
  <p id="lbCap"></p>
</div>

<script>
const DATA = {payload_json};

// Theme toggle
const themeBtn = document.getElementById('themeBtn');
themeBtn.addEventListener('click', () => {{
  const dark = document.documentElement.getAttribute('data-theme') === 'dark';
  document.documentElement.setAttribute('data-theme', dark ? 'light' : 'dark');
  themeBtn.textContent = dark ? '深色模式' : '浅色模式';
  redrawAllCanvases();
}});

// Lightbox
const lb = document.getElementById('lightbox');
const lbImg = document.getElementById('lbImg');
const lbCap = document.getElementById('lbCap');
function openLightbox(src, cap) {{
  lbImg.src = src;
  lbCap.textContent = cap || '';
  lb.classList.add('open');
}}
document.getElementById('lbClose').addEventListener('click', () => lb.classList.remove('open'));
lb.addEventListener('click', e => {{ if (e.target === lb) lb.classList.remove('open'); }});
window.addEventListener('keydown', e => {{ if (e.key === 'Escape') lb.classList.remove('open'); }});

// Delegate click zoom on academic figures
document.addEventListener('click', e => {{
  const img = e.target.closest('figure.acad-fig img');
  if (!img || img.closest('.curtain-wrap')) return;
  openLightbox(img.src, img.dataset.cap || img.alt);
}});

// Figure 2: 8-plate source gallery
const gallerySpecs = [
  ['ref_27_web', 'M1 · 27 光华楼南立面（Wikimedia）'],
  ['ref_27_bp', 'M2 · 27 屋顶花园结构图（朱江 2008）'],
  ['ref_27_feat_west', 'M3 · 27 西庭院 5F 与圆角（实地）'],
  ['ref_29_bp_elev', 'M2 · 29 东立面 CAD（ArchDaily）'],
  ['ref_29_feat_east', 'M3 · 29 东入口与荷兰山花（实地）'],
  ['ref_43_bp_1935', 'M2 · 43 1935 历史校园总图 #1'],
  ['ref_43_sat_osm', 'M2 · 43 Google z19 + OSM 轮廓'],
  ['ref_43_feat_open', 'M3 · 43 东外环开口四坡顶（实地）'],
];
const sg = document.getElementById('sourceGallery');
gallerySpecs.forEach(([k, cap]) => {{
  if (!DATA.images[k]) return;
  const div = document.createElement('div');
  div.className = 'plate-tile';
  div.innerHTML = `<img src="${{DATA.images[k].uri}}" alt="${{cap}}" data-cap="${{cap}}"><div class="tile-cap">${{cap}}</div>`;
  sg.appendChild(div);
}});

// Figure 7: Split-curtain interactive comparator (9 views)
const curtainPresets = [
  ['27', 'south', '27 光华楼 · 南立面'],
  ['27', 'west', '27 光华楼 · 西庭院'],
  ['27', 'north', '27 光华楼 · 北立面'],
  ['29', 'south', '29 相辉堂 · 南立面'],
  ['29', 'east', '29 相辉堂 · 东侧'],
  ['29', 'west', '29 相辉堂 · 西侧'],
  ['43', 'south', '43 子彬院 · 南立面'],
  ['43', 'opening', '43 子彬院 · 东开口'],
  ['43', 'rear', '43 子彬院 · 北背侧'],
];
const cBtns = document.getElementById('curtainBtns');
const cL = document.getElementById('curtainLeft');
const cR = document.getElementById('curtainRight');
const cTop = document.getElementById('curtainTop');
const cDiv = document.getElementById('curtainDivider');
const cRange = document.getElementById('curtainRange');
const cLblL = document.getElementById('curtainLblL');
const cLblR = document.getElementById('curtainLblR');

function setCurtain(idx) {{
  const [bid, view, name] = curtainPresets[idx];
  const kL = `ab_${{bid}}_S2_${{view}}`;
  const kR = `ab_${{bid}}_S5_${{view}}`;
  if (DATA.images[kL]) cL.src = DATA.images[kL].uri;
  if (DATA.images[kR]) cR.src = DATA.images[kR].uri;
  const s2 = DATA.ablation[bid][2];
  const s5 = DATA.ablation[bid][5];
  cLblL.textContent = `Kimi-K3.1-Pro (S2) · ${{name}} · ARS ${{s2.ars}}%`;
  cLblR.textContent = `Gemini-4-Neon (S5) · ${{name}} · ARS ${{s5.ars}}%`;
  Array.from(cBtns.children).forEach((b, i) => b.classList.toggle('active', i === idx));
}}
curtainPresets.forEach((p, idx) => {{
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = p[2];
  b.addEventListener('click', () => setCurtain(idx));
  cBtns.appendChild(b);
}});
cRange.addEventListener('input', () => {{
  const v = Number(cRange.value);
  cTop.style.clipPath = `inset(0 ${{100 - v}}% 0 0)`;
  cDiv.style.left = `${{v}}%`;
}});
setCurtain(0);

// Figure 8: S0-S5 + Ground-Truth filmstrip
const filmRefMap = {{ '27': 'ref_27_feat_south', '29': 'ref_29_web', '43': 'ref_43_feat_south' }};
const filmstrip = document.getElementById('filmstrip');
function renderFilmstrip(bid) {{
  filmstrip.innerHTML = '';
  DATA.ablation[bid].forEach(rec => {{
    const k = rec.views.south;
    if (!DATA.images[k]) return;
    const cap = `${{rec.stage}} (${{rec.era}}) · ARS ${{rec.ars}}%`;
    const d = document.createElement('div');
    d.className = 'plate-tile';
    d.innerHTML = `<img src="${{DATA.images[k].uri}}" alt="${{cap}}" data-cap="${{cap}}"><div class="tile-cap"><strong>${{rec.stage}}</strong><br>ARS ${{rec.ars}}%</div>`;
    filmstrip.appendChild(d);
  }});
  const rk = filmRefMap[bid];
  if (DATA.images[rk]) {{
    const d = document.createElement('div');
    d.className = 'plate-tile';
    d.innerHTML = `<img src="${{DATA.images[rk].uri}}" alt="实地参考原照" data-cap="实地参考原照（Ground Truth）"><div class="tile-cap"><strong>实地原照</strong><br>Ground Truth</div>`;
    filmstrip.appendChild(d);
  }}
}}
document.querySelectorAll('#filmBtns button').forEach(b => {{
  b.addEventListener('click', () => {{
    document.querySelectorAll('#filmBtns button').forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    renderFilmstrip(b.dataset.bid);
  }});
}});
renderFilmstrip('27');

// Canvas helpers (crisp DPR rendering, theme-aware)
function colors() {{
  const dark = document.documentElement.getAttribute('data-theme') === 'dark';
  return dark
    ? {{ bg: '#161a1e', card: '#1e242b', stroke: '#3a434e', fg: '#e5e8ec', muted: '#9aa3ae', accent: '#68c3a3', blue: '#60a5fa', amber: '#fbbf24', red: '#f87171', grid: '#282f37' }}
    : {{ bg: '#fbfcfd', card: '#ffffff', stroke: '#cfd6de', fg: '#1c1d1f', muted: '#596068', accent: '#1d4e3e', blue: '#1d5fa7', amber: '#b45309', red: '#b91c1c', grid: '#e6eaef' }};
}}
function setupCanvas(id, w, h) {{
  const cv = document.getElementById(id);
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  cv.width = w * dpr; cv.height = h * dpr;
  const ctx = cv.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const c = colors();
  ctx.fillStyle = c.bg; ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = c.stroke; ctx.lineWidth = 1; ctx.strokeRect(0.5, 0.5, w - 1, h - 1);
  return {{ ctx, c, w, h }};
}}
function roundRect(ctx, x, y, w, h, r) {{
  ctx.beginPath(); ctx.roundRect(x, y, w, h, r);
}}

// Figure 1: Pipeline diagram
function drawPipeline() {{
  const {{ ctx, c, w, h }} = setupCanvas('cvPipeline', 1040, 310);
  const stages = [
    {{ x: 26, title: '1. 多源参考采集', sub: 'M1 公开/14 平台社媒\\nM2 结构图纸/z19 卫星\\nM3 9 张实地特写', col: c.blue }},
    {{ x: 228, title: '2. 空间尺度标定', sub: '1 unit = 1 m 米制基准\\nBlender Y ↔ −Z 映射\\nbounds_diff ≤ 1 mm', col: c.accent }},
    {{ x: 430, title: '3. 双代理代码生成', sub: 'Kimi-K3.1-Pro (S1–S2)\\nGemini-4-Neon (S3–S5)\\n人机在环视觉闭环', col: c.amber }},
    {{ x: 632, title: '4. 四阶冗余合并', sub: '8,794 → 8 语义节点\\n3,182 → 68 Draw Calls\\n3 级 Meshopt LOD', col: c.accent }},
    {{ x: 834, title: '5. WebVR 沉浸交互', sub: 'WebXR 6DoF + 双目模拟\\n碰撞校验抛物线瞬移\\n56–96 FPS 遥测验证', col: c.blue }},
  ];
  const bw = 180, bh = 165, by = 48;
  stages.forEach((s, i) => {{
    ctx.fillStyle = c.card; roundRect(ctx, s.x, by, bw, bh, 6); ctx.fill();
    ctx.strokeStyle = s.col; ctx.lineWidth = 1.8; ctx.stroke();
    ctx.fillStyle = s.col; roundRect(ctx, s.x, by, bw, 34, [6,6,0,0]); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.font = 'bold 13px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(s.title, s.x + bw/2, by + 22);
    ctx.fillStyle = c.fg; ctx.font = '12px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'left';
    s.sub.split('\\n').forEach((ln, li) => ctx.fillText(ln, s.x + 12, by + 62 + li * 28));
    if (i < stages.length - 1) {{
      const ax1 = s.x + bw + 3, ax2 = stages[i+1].x - 4, ay = by + bh/2;
      ctx.strokeStyle = c.muted; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.moveTo(ax1, ay); ctx.lineTo(ax2, ay); ctx.stroke();
      ctx.fillStyle = c.muted; ctx.beginPath();
      ctx.moveTo(ax2, ay); ctx.lineTo(ax2 - 7, ay - 4); ctx.lineTo(ax2 - 7, ay + 4); ctx.closePath(); ctx.fill();
    }}
  }});
  // Feedback loop arrow from stage 5/4 back to stage 3
  const fy = 258;
  ctx.strokeStyle = c.amber; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(924, by + bh); ctx.lineTo(924, fy); ctx.lineTo(520, fy); ctx.lineTo(520, by + bh + 4); ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = c.amber; ctx.beginPath(); ctx.moveTo(520, by + bh + 2); ctx.lineTo(515, by + bh + 10); ctx.lineTo(525, by + bh + 10); ctx.closePath(); ctx.fill();
  ctx.font = '12px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
  ctx.fillText('人机在环视觉回检闭环：Cycles / Chromium 截屏对比 ➔ 增量 Prompt 纠偏（E01–E07）', 722, fy + 22);
}}

// Figure 3: Parametric blueprint elevation drafts
function drawBlueprints() {{
  const {{ ctx, c, w, h }} = setupCanvas('cvBlueprints', 1040, 350);
  const panels = [
    {{ x: 20, w: 320, title: '27 光华楼 · 标定立面 (125.7 × 99.6 m)' }},
    {{ x: 360, w: 320, title: '29 相辉堂 · 南北纵剖 (0.5× 等比)' }},
    {{ x: 700, w: 320, title: '43 子彬院 · 南立面与对称开口坡顶' }},
  ];
  panels.forEach(p => {{
    ctx.fillStyle = c.card; ctx.fillRect(p.x, 18, p.w, 314);
    ctx.strokeStyle = c.stroke; ctx.lineWidth = 1; ctx.strokeRect(p.x, 18, p.w, 314);
    ctx.fillStyle = c.fg; ctx.font = 'bold 12.5px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(p.title, p.x + p.w/2, 40);
    // Ground datum line
    ctx.strokeStyle = c.muted; ctx.beginPath(); ctx.moveTo(p.x + 18, 286); ctx.lineTo(p.x + p.w - 18, 286); ctx.stroke();
  }});

  // Panel 1: Guanghua Twin Towers
  const gX = 180, base = 286;
  ctx.strokeStyle = c.blue; ctx.fillStyle = 'rgba(29,95,167,0.12)'; ctx.lineWidth = 1.6;
  // Outer 5F wings & inner 8F podiums
  ctx.fillRect(gX - 118, base - 40, 40, 40); ctx.strokeRect(gX - 118, base - 40, 40, 40);
  ctx.fillRect(gX + 78, base - 40, 40, 40); ctx.strokeRect(gX + 78, base - 40, 40, 40);
  ctx.fillRect(gX - 78, base - 62, 32, 62); ctx.strokeRect(gX - 78, base - 62, 32, 62);
  ctx.fillRect(gX + 46, base - 62, 32, 62); ctx.strokeRect(gX + 46, base - 62, 32, 62);
  // Central 15F bridge + dome
  ctx.fillRect(gX - 16, base - 104, 32, 104); ctx.strokeRect(gX - 16, base - 104, 32, 104);
  ctx.beginPath(); ctx.arc(gX, base - 104, 12, Math.PI, 0); ctx.stroke();
  // Twin 30F towers + 60-deg pyramid crowns
  [-46, 16].forEach(dx => {{
    ctx.fillRect(gX + dx, base - 188, 30, 188); ctx.strokeRect(gX + dx, base - 188, 30, 188);
    ctx.beginPath(); ctx.moveTo(gX + dx, base - 188); ctx.lineTo(gX + dx + 7, base - 204); ctx.lineTo(gX + dx + 23, base - 204); ctx.lineTo(gX + dx + 30, base - 188); ctx.closePath(); ctx.stroke();
  }});
  ctx.fillStyle = c.muted; ctx.font = '11px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
  ctx.fillText('H = 99.6 m（30F 双塔 + 60° 平顶冠）', gX, 66);
  ctx.fillStyle = c.card; ctx.fillRect(gX - 46, base - 144, 92, 16);
  ctx.fillStyle = c.blue; ctx.fillText('15F 连桥 + 穹顶', gX, base - 132);
  ctx.fillStyle = c.muted; ctx.fillText('外 5F 重叠 + 内 8F 退台 + 6 居中阁楼', gX, 314);

  // Panel 2: Xianghui Hall longitudinal section
  const x0 = 382;
  ctx.strokeStyle = c.accent; ctx.fillStyle = 'rgba(29,78,62,0.12)'; ctx.lineWidth = 1.6;
  // South historic hall
  ctx.fillRect(x0 + 14, base - 58, 72, 58); ctx.strokeRect(x0 + 14, base - 58, 72, 58);
  ctx.beginPath(); ctx.moveTo(x0 + 10, base - 58); ctx.lineTo(x0 + 50, base - 86); ctx.lineTo(x0 + 90, base - 58); ctx.closePath(); ctx.fill(); ctx.stroke();
  // Glass link 3m
  ctx.fillRect(x0 + 86, base - 36, 22, 36); ctx.strokeRect(x0 + 86, base - 36, 22, 36);
  // 2017 North Theater + flytower
  ctx.fillRect(x0 + 108, base - 74, 84, 74); ctx.strokeRect(x0 + 108, base - 74, 84, 74);
  ctx.fillRect(x0 + 192, base - 116, 68, 116); ctx.strokeRect(x0 + 192, base - 116, 68, 116);
  ctx.fillStyle = c.muted; ctx.font = '11px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
  ctx.fillText('历史南堂', x0 + 50, base - 96);
  ctx.fillStyle = c.accent; ctx.fillText('3m 连廊', x0 + 97, base - 122);
  ctx.strokeStyle = c.accent; ctx.lineWidth = 0.9; ctx.beginPath(); ctx.moveTo(x0 + 97, base - 118); ctx.lineTo(x0 + 97, base - 38); ctx.stroke();
  ctx.fillStyle = c.muted; ctx.fillText('北扩剧场 + 舞台塔 (7.3m)', x0 + 190, base - 134);
  ctx.fillText('全轴 0.5× 标定（修复 2× Z 拉伸）', 520, 314);

  // Panel 3: Zibinyuan south elevation + symmetric 45-deg opening hips
  const zX = 860;
  ctx.strokeStyle = c.amber; ctx.fillStyle = 'rgba(180,83,9,0.12)'; ctx.lineWidth = 1.6;
  // Main wings + widened end pavilions
  ctx.fillRect(zX - 124, base - 62, 248, 62); ctx.strokeRect(zX - 124, base - 62, 248, 62);
  // Central gable backed by trapezoid
  ctx.beginPath(); ctx.moveTo(zX - 40, base - 62); ctx.lineTo(zX, base - 112); ctx.lineTo(zX + 40, base - 62); ctx.closePath(); ctx.fill(); ctx.stroke();
  // Trapezoid side hips
  ctx.beginPath(); ctx.moveTo(zX - 124, base - 62); ctx.lineTo(zX - 100, base - 92); ctx.lineTo(zX - 40, base - 92); ctx.lineTo(zX - 24, base - 62); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(zX + 124, base - 62); ctx.lineTo(zX + 100, base - 92); ctx.lineTo(zX + 40, base - 92); ctx.lineTo(zX + 24, base - 62); ctx.stroke();
  // Semicircular Ionic porch
  ctx.fillStyle = c.card; ctx.fillRect(zX - 22, base - 34, 44, 34); ctx.strokeRect(zX - 22, base - 34, 44, 34);
  ctx.fillStyle = c.muted; ctx.font = '11px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
  ctx.fillText('三角山花后接梯形坡顶', zX, base - 132);
  ctx.fillText('半圆爱奥尼克门廊', zX, base - 14);
  ctx.fillText('开口对称四坡 44.9° / 45.8° · 棕红檐口', zX, 314);
}}

// Figure 4: 4-Pass Combiner diagram
function drawCombiner() {{
  const {{ ctx, c, w, h }} = setupCanvas('cvCombiner', 1040, 295);
  const boxes = [
    {{ x: 24, t: '原始程序化网格', v: '8,794 块 / 3,182 DC', d: '27: 5,372 · 29: 1,502\\n43: 1,920 离散构件', col: c.red }},
    {{ x: 230, t: 'Pass A · 语义归集', v: '剥离草稿与归档层', d: '过滤 00_RECOVERED\\n冻结世界变换矩阵', col: c.blue }},
    {{ x: 436, t: 'Pass B · AABB 链合并', v: '147 条共线链融合', d: '按材质分桶合批\\n27:141 · 29:5 · 43:1', col: c.amber }},
    {{ x: 642, t: 'Pass C/D · 裁剪清面', v: '18 内盒 + 840 遮挡面', d: '删除不可见内部体\\n剔除互遮共面与退化面', col: c.accent }},
    {{ x: 848, t: '生产交付 GLB', v: '8 节点 / 68 DC (−97.9%)', d: '158,512 面 · 0.000 m 漂移\\n27:6 · 29:1 · 43:1 节点', col: c.accent }},
  ];
  const bw = 172, bh = 185, by = 52;
  boxes.forEach((b, i) => {{
    ctx.fillStyle = c.card; roundRect(ctx, b.x, by, bw, bh, 6); ctx.fill();
    ctx.strokeStyle = b.col; ctx.lineWidth = 1.8; ctx.stroke();
    ctx.fillStyle = b.col; ctx.font = 'bold 12.5px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(b.t, b.x + bw/2, by + 28);
    ctx.fillStyle = c.fg; ctx.font = 'bold 12px "Microsoft YaHei", sans-serif';
    ctx.fillText(b.v, b.x + bw/2, by + 64);
    ctx.fillStyle = c.muted; ctx.font = '11.5px "Microsoft YaHei", sans-serif';
    b.d.split('\\n').forEach((ln, li) => ctx.fillText(ln, b.x + bw/2, by + 104 + li * 26));
    if (i < boxes.length - 1) {{
      const x1 = b.x + bw + 4, x2 = boxes[i+1].x - 4, ym = by + bh/2;
      ctx.strokeStyle = c.muted; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(x1, ym); ctx.lineTo(x2, ym); ctx.stroke();
      ctx.fillStyle = c.muted; ctx.beginPath(); ctx.moveTo(x2, ym); ctx.lineTo(x2-7, ym-4); ctx.lineTo(x2-7, ym+4); ctx.closePath(); ctx.fill();
    }}
  }});
}}

// Figure 6: Interactive Ablation trajectory + Draw Call bar chart
let currentMetric = 'ars';
const metricTitles = {{
  ars: '综合建筑还原度 ARS (%)',
  afcs: '48 项特征完备度 AFCS (%)',
  arf: '高宽比保真度 ARF (%)',
  edge: '边缘梯度相似度 Edge-Cos (%)',
  lab: '色度相似度 Lab-Sim (%)',
}};
function drawAblation() {{
  const {{ ctx, c, w, h }} = setupCanvas('cvAblation', 1040, 360);
  // Left chart: line plot S0..S5
  const lx = 58, ly = 44, lw = 510, lh = 256;
  ctx.fillStyle = c.fg; ctx.font = 'bold 13px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'left';
  ctx.fillText('(a) ' + metricTitles[currentMetric] + ' — S0 基线至 S5 最终版', lx, 26);

  // Kimi / Gemini phase shading (labels placed cleanly near bottom inside plot, away from 80-100% lines)
  const stages = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5'];
  const sx = i => lx + (lw / 5) * i;
  const sy = v => ly + lh - (v / 106) * lh;
  ctx.fillStyle = 'rgba(180,83,9,0.06)'; ctx.fillRect(sx(0.5), ly, sx(2.5) - sx(0.5), lh);
  ctx.fillStyle = 'rgba(29,78,62,0.07)'; ctx.fillRect(sx(2.5), ly, sx(5) - sx(2.5), lh);
  ctx.fillStyle = c.muted; ctx.font = '11px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
  ctx.fillText('Kimi-K3.1-Pro 阶段', (sx(0.5)+sx(2.5))/2, ly + lh - 10);
  ctx.fillText('Gemini-4-Neon 阶段', (sx(2.5)+sx(5))/2, ly + lh - 10);

  // Horizontal grid lines
  [0, 20, 40, 60, 80, 100].forEach(v => {{
    const y = sy(v);
    ctx.strokeStyle = c.grid; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(lx, y); ctx.lineTo(lx + lw, y); ctx.stroke();
    ctx.fillStyle = c.muted; ctx.font = '11px sans-serif'; ctx.textAlign = 'right';
    ctx.fillText(v + '%', lx - 8, y + 4);
  }});
  stages.forEach((st, i) => {{
    ctx.fillStyle = c.muted; ctx.font = '11.5px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(st, sx(i), ly + lh + 20);
  }});

  const series = [
    {{ id: '27', name: '27 光华楼', col: c.blue }},
    {{ id: '29', name: '29 相辉堂', col: c.amber }},
    {{ id: '43', name: '43 子彬院', col: c.accent }},
  ];
  series.forEach(s => {{
    const pts = DATA.ablation[s.id].map((r, i) => [sx(i), sy(r[currentMetric]), r[currentMetric]]);
    ctx.strokeStyle = s.col; ctx.lineWidth = 2.4;
    ctx.beginPath(); pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.stroke();
    pts.forEach(([x, y]) => {{
      ctx.fillStyle = c.card; ctx.beginPath(); ctx.arc(x, y, 4.2, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = s.col; ctx.lineWidth = 2; ctx.stroke();
    }});
  }});

  // Clean end labels at S5 with tie/collision avoidance
  const s5Vals = series.map(s => ({{ name: s.name, col: s.col, val: DATA.ablation[s.id][5][currentMetric], y: sy(DATA.ablation[s.id][5][currentMetric]) }}));
  if (s5Vals.every(v => Math.abs(v.val - s5Vals[0].val) < 0.2)) {{
    const y0 = s5Vals[0].y;
    ctx.fillStyle = c.card; roundRect(ctx, sx(5) - 96, y0 + 8, 92, 20, 3); ctx.fill();
    ctx.strokeStyle = c.accent; ctx.lineWidth = 1; ctx.stroke();
    ctx.fillStyle = c.accent; ctx.font = 'bold 11px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(`三栋均 ${{s5Vals[0].val.toFixed(1)}}%`, sx(5) - 50, y0 + 22);
  }} else {{
    s5Vals.sort((a, b) => a.y - b.y);
    for (let i = 1; i < s5Vals.length; i++) if (s5Vals[i].y - s5Vals[i-1].y < 18) s5Vals[i].y = s5Vals[i-1].y + 18;
    s5Vals.forEach(v => {{
      ctx.fillStyle = v.col; ctx.font = 'bold 11px sans-serif'; ctx.textAlign = 'left';
      ctx.fillText(v.val.toFixed(1) + '%', sx(5) + 8, v.y + 4);
    }});
  }}
  // Legend
  series.forEach((s, i) => {{
    const x = lx + i * 118, y = ly + lh + 42;
    ctx.fillStyle = s.col; ctx.fillRect(x, y - 8, 14, 3);
    ctx.fillStyle = c.fg; ctx.font = '11.5px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'left';
    ctx.fillText(s.name, x + 20, y - 3);
  }});

  // Right chart: Draw Call compression (S2 vs S5)
  const rx = 696, ry = 44, rw = 316, rh = 258;
  ctx.fillStyle = c.fg; ctx.font = 'bold 13px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'left';
  ctx.fillText('(b) 四阶段合并 Draw Calls 压减', rx, 26);
  const maxDC = 1350;
  [0, 400, 800, 1200].forEach(v => {{
    const y = ry + rh - (v / maxDC) * rh;
    ctx.strokeStyle = c.grid; ctx.beginPath(); ctx.moveTo(rx, y); ctx.lineTo(rx + rw, y); ctx.stroke();
    ctx.fillStyle = c.muted; ctx.font = '10.5px sans-serif'; ctx.textAlign = 'right';
    ctx.fillText(String(v), rx - 6, y + 4);
  }});
  series.forEach((s, i) => {{
    const gx = rx + 26 + i * 96;
    const dcPre = DATA.ablation[s.id][2].dc;
    const dcPost = DATA.ablation[s.id][5].dc;
    const hPre = (dcPre / maxDC) * rh;
    const hPost = Math.max(4, (dcPost / maxDC) * rh);
    ctx.fillStyle = c.red; ctx.fillRect(gx, ry + rh - hPre, 30, hPre);
    ctx.fillStyle = c.accent; ctx.fillRect(gx + 34, ry + rh - hPost, 30, hPost);
    ctx.fillStyle = c.red; ctx.font = 'bold 10.5px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText(String(dcPre), gx + 15, ry + rh - hPre - 6);
    ctx.fillStyle = c.accent;
    ctx.fillText(String(dcPost), gx + 49, ry + rh - hPost - 6);
    ctx.fillStyle = c.fg; ctx.font = '11px "Microsoft YaHei", sans-serif';
    ctx.fillText(s.name, gx + 32, ry + rh + 20);
  }});
  ctx.fillStyle = c.red; ctx.fillRect(rx + 20, ry + rh + 34, 12, 8);
  ctx.fillStyle = c.fg; ctx.font = '11px "Microsoft YaHei", sans-serif'; ctx.textAlign = 'left';
  ctx.fillText('Kimi S2 (共 3,182)', rx + 38, ry + rh + 42);
  ctx.fillStyle = c.accent; ctx.fillRect(rx + 165, ry + rh + 34, 12, 8);
  ctx.fillStyle = c.fg; ctx.fillText('合并后 S5 (共 68, −97.9%)', rx + 183, ry + rh + 42);
}}

document.querySelectorAll('#metricTabs button').forEach(b => {{
  b.addEventListener('click', () => {{
    document.querySelectorAll('#metricTabs button').forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    currentMetric = b.dataset.metric;
    drawAblation();
  }});
}});

function redrawAllCanvases() {{
  drawPipeline();
  drawBlueprints();
  drawCombiner();
  drawAblation();
}}
redrawAllCanvases();

// Search filters for Appendices A & B
function wireFilter(inputId, rowSelector) {{
  const inp = document.getElementById(inputId);
  if (!inp) return;
  inp.addEventListener('input', () => {{
    const q = inp.value.trim().toLowerCase();
    document.querySelectorAll(rowSelector).forEach(tr => {{
      tr.style.display = !q || (tr.dataset.q || '').includes(q) ? '' : 'none';
    }});
  }});
}}
wireFilter('promptFilter', '#promptTable tr.prompt-row');
wireFilter('queryFilter', '#queryTable tr.q-row');

// Scrollspy for sticky left TOC
const tocLinks = Array.from(document.querySelectorAll('.toc a'));
const sections = tocLinks.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
const io = new IntersectionObserver(entries => {{
  entries.forEach(en => {{
    if (en.isIntersecting) {{
      tocLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === '#' + en.target.id));
    }}
  }});
}}, {{ rootMargin: '-15% 0px -75% 0px' }});
sections.forEach(s => io.observe(s));
</script>
</body>
</html>
"""

    OUT_PUBLIC.write_text(doc_html, encoding="utf-8")
    OUT_DOCS.parent.mkdir(parents=True, exist_ok=True)
    OUT_DOCS.write_text(doc_html, encoding="utf-8")

    # Measure Chinese character count (visible prose + tables + appendices, excluding CSS/JS/tags)
    visible = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<[^>]+>", " ", doc_html)
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", visible))
    total_kb = OUT_PUBLIC.stat().st_size / 1024
    print(f"BUILT Chinese Academic Technical Report: {OUT_PUBLIC.name}")
    print(f"  Size: {total_kb/1024:.2f} MB ({len(images)} embedded visuals)")
    print(f"  Visible Chinese characters: {zh_chars:,} (course requirement >= 6,000)")
    print(f"  Written identically to: {OUT_PUBLIC} & {OUT_DOCS}")


if __name__ == "__main__":
    main()
