# -*- coding: utf-8 -*-
"""按 数据收集/数据挖掘/建模 三段，把小组 PPT 原文原图排进成都理工答辩模板"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from PIL import Image

TEMPLATE = r"C:\Users\<user>\Desktop\成都理工大学-PPT\答辩5.pptx"
IMG = r"D:\typhoon_work\ppt_imgs"
OUT = r"D:\typhoon_work\台风时空分析_第11组.pptx"

DARK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x66, 0x66, 0x66)
BLUE = RGBColor(0x1F, 0x4E, 0x79)

prs = Presentation(TEMPLATE)
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst):
    rId = sldId.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
    prs.part.drop_rel(rId)
    sldIdLst.remove(sldId)

LAY_TITLE = prs.slide_layouts[0]
LAY_CONTENT = prs.slide_layouts[1]
LAY_SECTION = prs.slide_layouts[2]
LAY_TITLEONLY = prs.slide_layouts[5]


def new_slide(layout):
    return prs.slides.add_slide(layout)


def set_title(slide, text, size=None):
    t = slide.shapes.title
    if t is not None:
        t.text = text
        if size:
            for p in t.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)


def fill(tf, items, size=13, color=DARK):
    tf.clear()
    for i, (text, lvl, bold, c) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = lvl
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = text
        r.font.bold = bold
        r.font.size = Pt(size)
        r.font.color.rgb = c


def get_inches(path, max_w, max_h):
    with Image.open(path) as im:
        w, h = im.size
    ar = w / h
    w_in = max_w
    h_in = w_in / ar
    if h_in > max_h:
        h_in = max_h
        w_in = h_in * ar
    return w_in, h_in


def content_slide(title, bullets, takeaway=None, label=None):
    """纯文字页"""
    s = new_slide(LAY_CONTENT)
    set_title(s, title, 20)
    ph = s.placeholders[1]
    items = []
    if label:
        items.append((label, 0, True, BLUE))
    for b in bullets:
        items.append((b, 1 if label else 0, False, DARK))
    if takeaway:
        items.append((takeaway, 0, True, BLUE))
    fill(ph.text_frame, items, size=14)
    return s


def img_slide(title, img_name, bullets, takeaway):
    """图 + 文字页"""
    s = new_slide(LAY_TITLEONLY)
    set_title(s, title, 20)
    p = os.path.join(IMG, img_name)
    w_in, h_in = get_inches(p, 8.5, 2.7)
    x = (10 - w_in) / 2
    s.shapes.add_picture(p, Inches(x), Inches(1.45), width=Inches(w_in), height=Inches(h_in))
    # takeaway
    if takeaway:
        tb = s.shapes.add_textbox(Inches(0.7), Inches(4.25), Inches(8.6), Inches(0.4))
        r = tb.text_frame.paragraphs[0].add_run()
        r.text = takeaway
        r.font.bold = True
        r.font.size = Pt(13)
        r.font.color.rgb = BLUE
    # bullets
    tb2 = s.shapes.add_textbox(Inches(0.7), Inches(4.65), Inches(8.6), Inches(0.85))
    tf = tb2.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = b
        r.font.size = Pt(11)
        r.font.color.rgb = DARK
    return s


# ================= 封面 =================
s = new_slide(LAY_TITLE)
set_title(s, "西北太平洋台风频次、强度与累积能量的时空分异\n及我国沿海危险性分区")
s.placeholders[1].text = "（2015—2024）—— 基于 CMA 最佳路径数据的 0.5° 格网分析\n\n第 11 组　（数据收集与清洗）· 张开冉（数据挖掘）· （建模与评估）"

# ================= 目录 =================
s = new_slide(LAY_CONTENT)
set_title(s, "目录 CONTENTS", 24)
fill(s.placeholders[1].text_frame, [
    ("01　数据收集（含数据清洗）", 0, True, DARK),
    ("02　数据挖掘", 0, True, DARK),
    ("03　建模（含模型评估）", 0, True, DARK),
], size=18)

# ============ 第一部分 数据收集（含数据清洗） ============
s = new_slide(LAY_SECTION)
set_title(s, "01　数据收集（含数据清洗）", 32)
fill(s.placeholders[1].text_frame, [("数据源 · 口径 · 质控", 0, False, DARK)])

content_slide("数据源：定稿数据优先于实时业务数据", [
    "三条路取舍：CMA 最佳路径（定稿、可引用）／台风网接口（实时，后期修订）／IBTrACS（近年为暂定值）。",
    "官方站挂 WAF 返回 468 挑战页 → 改用 jsdelivr 镜像，2015–2024 十个文件全部可下。",
    "2025 年册无镜像，决定做满十年（保持口径一致）。",
    "字段仅 6 列：时间 / 强度等级 / 经纬度 / 中心气压 / 最大风速 —— 无登陆字段、无风圈半径。",
], "▶ 选定 CMA 最佳路径，364 KB 十年数据已全部落地")

img_slide("逐年气旋数：含不含无名 TD 会改变年际排序", "slide04.png",
    ["10 年共 284 个气旋：有编号 251、无名热带低压 33。",
     "年均 28.4（全部）／25.1（仅编号）；2018 最多 34，2023 最少 20。"],
    "▶ 频次口径必须显式声明，并做双口径敏感性对比")

img_slide("数据不是等间隔：不做时间加权会把加密段高估一倍", "slide05.png",
    ["实测 3 小时段 1171 个、6 小时段 7557 个；2017 年起登陆台风在登陆前后加密。",
     "若按“点次”直接求和，加密段会被系统性高估约一倍。"],
    "▶ 一切差分必须除以真实 Δt，这是后续所有计算的前提")

img_slide("轨迹总览：强台风生成区显著偏东偏南", "slide06.png",
    ["超强台风（深红）的生成点明显偏东（145–165°E）、偏南。"],
    "▶ 台风活动集中在两条走廊，不是均匀铺满整个海域")

img_slide("按行进距离归一化后，轨迹有共同的生命周期形状", "slide07.png",
    ["按累积行进距离归一化，路径形态与移动快慢无关。",
     "峰值出现在生命史 τ≈0.4 附近，四组形状一致但幅度分层。"],
    "▶ 强台风在生命史前 1/3 完成主要增强，之后趋于衰减")

img_slide("登陆判定：数据没有登陆字段，用几何求交自己算", "slide08.png",
    ["对每条线段（非相邻两点）求与陆地多边形交集，取交线起点为登陆点。",
     "面积阈值 300 km²；离陆 6h 内再入陆视为同一次登陆。",
     "实况复核：Doksuri、Hato、Mangkhut、Rai 全部命中。"],
    "▶ 中国登陆年均 6.8 个，与气象局公布的“年均约 7 个”一致")

# ============ 第二部分 数据挖掘 ============
s = new_slide(LAY_SECTION)
set_title(s, "02　数据挖掘", 32)
fill(s.placeholders[1].text_frame, [("时间维 · 空间维 · 时空耦合", 0, False, DARK)])

img_slide("频次峰值与能量峰值错位：秋季台风少而强", "slide10.png",
    ["生成月份双峰：8 月 60 个（主峰），次峰 10 月 38 个（与 7 月持平）。",
     "秋季台风个数少但单个能量高，ACE 峰值滞后于频次峰值。"],
    "▶ 8 月生成最多，但累积能量的峰值落后 1–2 个月")

img_slide("十年只有 10 个年值：强台风占比剧烈振荡，趋势不可检验", "slide11.png",
    ["强台风及以上占比 27.3% ~ 70.4%，年际噪声淹没趋势。",
     "若谈趋势应改用逐月频次泊松回归（120 个月度观测）。"],
    "▶ 只做描述，不宣称任何趋势")

content_slide("聚类方法：为什么是 DTW + k-medoids，而不是 DBSCAN", [
    "按行进距离重采样成 50 个等距节点，消除生命史长度差异，只比形状。",
    "距离用 DTW（Sakoe-Chiba 带 10%N），允许时间轴弹性对齐。",
    "聚类用 k-medoids：medoid 是真实台风可直接命名，且不产生噪声类。",
    "不用 DBSCAN：对象不匹配、必然噪声标签、eps 无物理含义、给不出可命名模态。",
], "▶ 方法可解释性与分区式任务的性质共同决定", "方法规范")

img_slide("k 的选择有客观依据：轮廓系数与 CH 同时最大于 k=2", "slide14.png",
    ["轮廓系数 0.540（k=2）远高；k=6、7 因最小簇 <5% 被排除。",
     "层次聚类(average linkage)对照 ARI=0.504，算法选择不敏感。"],
    "▶ 加“最小簇 ≥5%”硬约束，避免切出无意义的碎簇")

img_slide("路径归为两类模态，且与登陆倾向系统相关", "slide15.png",
    ["西行登陆型（156，55%）：生成于 137.5°E/13.2°N，登陆率 85%。",
     "转向北上型（128，45%）：生成于 140.3°E/17.1°N，登陆率 63%。"],
    "▶ 西行登陆型占 55% 却贡献了绝大部分登陆事件")

img_slide("两类模态在生成月、强度剖面、登陆率上全面分化", "slide16.png",
    ["西行型覆盖整个风季；转向型高度集中在 7–9 月。",
     "转向型平均总行程 4212 km，明显长于西行型的 3105 km。"],
    "▶ 登陆率差异达 22 个百分点，证明分型不是统计噪声")

content_slide("危险性指数：显式定义，且必须按 Δt 时间加权", [
    "频次项 F(g)=Σ Δt/6（时间加权停留量，不是点次）。",
    "强度项 A(g)=Σ V²·Δt/6（与标准 ACE 同口径）。",
    "H(g)=0.5·F̃ + 0.5·Ã，再用分位数分五档。",
    "⚠️ 不做 Δt 加权，3h 加密段会让点次求和被高估约一倍。",
], "▶ 这样定义才能避免加密段被高估，并与 ACE 口径对齐", "方法规范")

img_slide("危险性分区：高值区集中在南海北部与菲律宾海", "slide18.png",
    ["4264 个有活动格网；最高值在 128.75°E/19.75°N 与 119.75°E/20.75°N。",
     "111.25°E/17.25°N 一格十年内被 10 个台风经过，是频次最高格网。"],
    "▶ 即西行登陆路径的必经走廊，而非均匀分布在我国沿岸")

img_slide("LISA 多尺度：热点位置稳定，但边界随尺度漂移", "slide19.png",
    ["全局 Moran's I = 0.4925（p=0.001, z=119），台风活动高度成片。",
     "⚠️ 局部检验只在有活动格网上做，否则 10000+ 零值会淹没结论。"],
    "▶ 这是 MAUP 的直接证据，也是做三尺度检验的原因")

img_slide("结论对主观选择不敏感，但对尺度部分敏感", "slide20.png",
    ["三套权重、分位数归一化、剔除无名TD 的 Spearman ρ 全部 >0.98。",
     "Moran's I 随尺度变粗升高（0.164→0.492→0.754）；Jaccard 重叠仅 0.25~0.43。"],
    "▶ 权重、归一化、口径 ρ>0.98；尺度上只做到部分稳健")

# ============ 第三部分 建模（含模型评估） ============
s = new_slide(LAY_SECTION)
set_title(s, "03　建模（含模型评估）", 32)
fill(s.placeholders[1].text_frame, [("任务 · 模型 · 评估 · 泄漏实证", 0, False, DARK)])

content_slide("任务界定：我们不做台风强度预报", [
    "标签：ΔV₂₄ = V(t+24h) − V(t)，三分类（增强 ≥+5 / 维持 ±5 内 / 减弱 ≤−5 m/s）。",
    "阈值依据：实测三类占比 26.6% / 41.5% / 31.9%，分布均衡。",
    "特征 16 个，全部来自轨迹自身（强度、前期变化、移速移向、位置、生命史阶段、距陆距离）。",
    "基线 = 持续性（全预测“维持”），任何模型打不过它就没有价值。",
], "▶ 回答的是“在信息受限条件下，强度变化有多大程度上可预测”", "诚实边界")

img_slide("模型显著优于持续性基线，但只在中间强度段", "slide23.png",
    ["LightGBM 分组CV macro-F1=0.647，持续性基线 0.195。",
     "分强度：STS 段最好 0.643，TD 段 0.464、超强台风段 0.503 都退化。",
     "回归均值效应：超强台风真实增强率 12.1%，模型只预测 7.1%。"],
    "▶ 两端都退化，超强台风段的增强被系统性低估")

img_slide("★ 数据泄漏的实证：换个划分方式，凭空多出 17% 性能", "slide24.png",
    ["LightGBM：随机 CV 0.755 vs 分组 CV 0.647 → 虚高 +0.108（+17%）。",
     "逻辑回归：随机 0.644 vs 分组 0.641 → 仅 +0.003（模型太简单学不到个体特征）。"],
    "▶ 按台风分组交叉验证是必须的，否则整个模型评估都不可信")

img_slide("可预测性的天花板来自环境场缺失", "slide25.png",
    ["置换重要性前三：生命史进度 τ（0.252）、当前风速（0.171）、纬度（0.148）。",
     "距陆地距离（0.054）与前期强度变化（0.050）贡献有限。"],
    "▶ 最重要因子全部是轨迹自身信息，说明模型已在榨干现有数据")

content_slide("五条主要结论", [
    "1. 频次无趋势：十年 284 个气旋，强台风占比 27.3%~70.4% 振荡，年际噪声淹没趋势。",
    "2. 频次峰值（8 月）与累积能量峰值错位，秋季台风“少而强”。",
    "3. 路径两类模态：西行登陆型（55%，登陆率 85%）与转向北上型（45%，登陆率 63%）。",
    "4. 危险性高值区集中南海北部与菲律宾海；Moran's I=0.49 显著，但精确边界随尺度漂移。",
    "5. 24h 强度变化相对持续性基线有实质增益（macro-F1 0.195→0.647），环境场缺失是天花板。",
], "▶ 每一条都有对应的图和表支撑")

content_slide("已知局限：全部来自实测复核，不是推测", [
    "没有风圈半径 → 做不了严格的风雨影响范围，危险性只能用“格网过境强度”刻画。",
    "登陆判定会漏判：窄半岛、群岛型、快速连续登陆。",
    "十年样本做不了趋势检验；格网危险性边界依赖尺度选择。",
    "强度模型近似：距陆距离在经纬度平面计算，高纬东西向会高估约 1.3 倍。",
], "▶ 把边界说清楚，结论才可信", "自我限制")

content_slide("代码与数据：全流程可复现", [
    "环境：独立 conda 环境 typhoon（Python 3.12）。",
    "parse_cma → landfall → grid_cube → track_cluster → hazard_grid → intensity_model → make_figures。",
], "▶ 一条命令跑通，随机种子固定 SEED=42", "交付物")

# ================= 谢谢 =================
s = new_slide(LAY_TITLE)
set_title(s, "谢谢，请老师批评指正", 32)
s.placeholders[1].text = "数据来源：中国气象局热带气旋资料中心 tcdata.typhoon.org.cn\nYing et al. (2014) J. Atmos. Oceanic Technol. · Lu et al. (2021)"

prs.save(OUT)
print("已生成:", OUT)
print("幻灯片数:", len(prs.slides._sldIdLst))
