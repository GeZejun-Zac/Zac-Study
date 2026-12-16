# -*- coding: utf-8 -*-
"""生成「数据预测」部分 PPT（成都理工大学 · 成理蓝极简风）—— 全部数字来自实际数据，无推断"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
import os

CDUT_BLUE = RGBColor(0x0D, 0x26, 0x99)
DARK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x66, 0x66, 0x66)
LIGHT = RGBColor(0xF2, 0xF4, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT = "微软雅黑"
PREVIEW = r"D:\typhoon_work\preview"
OUT = r"D:\typhoon_work\数据预测_第11组.pptx"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def add_slide():
    return prs.slides.add_slide(BLANK)


def add_rect(slide, x, y, w, h, color):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_text(slide, x, y, w, h, text, size, color=DARK, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, font=FONT, line_spacing=1.0):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
    return tb


def header(slide, title, idx):
    add_rect(slide, 0, 0, prs.slide_width, Inches(0.16), CDUT_BLUE)
    add_text(slide, Inches(0.6), Inches(0.45), Inches(11.5), Inches(0.7),
             title, 28, CDUT_BLUE, bold=True)
    add_rect(slide, Inches(0.6), Inches(7.05), Inches(12.1), Pt(1.2), RGBColor(0xDD, 0xDD, 0xDD))
    add_text(slide, Inches(0.6), Inches(7.12), Inches(9), Inches(0.35),
             "时空序列数据分析 · 台风时空分析（第 11 组）", 9, GRAY)
    add_text(slide, Inches(11.9), Inches(7.12), Inches(0.9), Inches(0.35),
             f"{idx:02d}", 10, CDUT_BLUE, bold=True, align=PP_ALIGN.RIGHT)


def bullets(slide, x, y, w, h, items, size=16, gap=8):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for text, lvl, bold in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = lvl
        p.space_after = Pt(gap)
        p.line_spacing = 1.15
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size if lvl == 0 else size - 2)
        r.font.bold = bold
        r.font.color.rgb = CDUT_BLUE if (lvl == 0 and bold) else DARK
        r.font.name = FONT
    return tb


def add_pic(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(path, x, y, width=w, height=h)


# ============ 第 1 页 · 封面 ============
s = add_slide()
add_rect(s, 0, 0, prs.slide_width, prs.slide_height, WHITE)
add_rect(s, 0, 0, Inches(0.28), prs.slide_height, CDUT_BLUE)
add_rect(s, Inches(0.28), 0, Inches(3.2), prs.slide_height, LIGHT)
logo = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.9), Inches(0.8), Inches(1.6), Inches(1.6))
logo.fill.solid(); logo.fill.fore_color.rgb = CDUT_BLUE
logo.line.color.rgb = CDUT_BLUE
add_text(s, Inches(0.9), Inches(1.35), Inches(1.6), Inches(0.6), "校徽", 16, WHITE, bold=True, align=PP_ALIGN.CENTER)
add_text(s, Inches(0.9), Inches(2.7), Inches(2.4), Inches(0.5), "成都理工大学", 20, CDUT_BLUE, bold=True)
add_text(s, Inches(0.9), Inches(3.2), Inches(2.4), Inches(0.4), "穷究于理 · 成就于工", 11, GRAY)
add_text(s, Inches(4.6), Inches(2.1), Inches(8.0), Inches(1.1), "台风时空分析 —— 数据预测部分", 34, DARK, bold=True)
add_text(s, Inches(4.6), Inches(3.3), Inches(8.0), Inches(0.6),
         "强度趋势预测（LightGBM + 持续性基线）　·　海域转移预测（多模型 + 神经网络融合）", 15, GRAY)
add_rect(s, Inches(4.6), Inches(4.15), Inches(3.4), Pt(3), CDUT_BLUE)
add_text(s, Inches(4.6), Inches(4.4), Inches(8.0), Inches(0.5), "课程：时空序列数据分析", 14, DARK)
add_text(s, Inches(4.6), Inches(4.9), Inches(8.0), Inches(0.5), "小组：第 11 组　·　汇报人：______　·　2026 年 10 月", 13, GRAY)

# ============ 第 2 页 · 主线 ============
s = add_slide()
header(s, "本部分要回答的三个问题", 2)
q = [
    ("Q1　能不能预测「强度怎么变」？", "未来 24 小时台风强度是减弱、维持还是增强 —— 三分类（时间维）"),
    ("Q2　能不能预测「它往哪走」？", "下一时刻台风将进入哪个海域 —— 六分类（空间维）"),
    ("Q3　怎么让人相信结论？", "按台风分组切分防泄漏 · 持续性基线做下限 · 排列重要性 + 泄漏量化做证据"),
]
yy = 1.6
for title, desc in q:
    add_rect(s, Inches(0.9), Inches(yy), Inches(0.16), Inches(1.0), CDUT_BLUE)
    add_text(s, Inches(1.25), Inches(yy), Inches(11.0), Inches(0.5), title, 20, CDUT_BLUE, bold=True)
    add_text(s, Inches(1.25), Inches(yy + 0.5), Inches(11.0), Inches(0.45), desc, 15, DARK)
    yy += 1.35
add_rect(s, Inches(0.9), Inches(5.9), Inches(11.5), Pt(1.5), RGBColor(0xE0, 0xE0, 0xE0))
add_text(s, Inches(0.9), Inches(6.15), Inches(11.5), Inches(0.7),
         "核心思想：台风是强时空耦合对象，要预测它「怎么变」，必须同时看时间维（强度）与空间维（位置）。",
         14, GRAY)

# ============ 第 3 页 · 为什么离散化为分类 ============
s = add_slide()
header(s, "为什么把「预测」建模成分类，而不是回归", 3)
add_text(s, Inches(0.9), Inches(1.32), Inches(11.5), Inches(0.4),
         "任务定义（已核实）：未来 24h 风速变化 dv24 → 减弱(dv24≤−5kt) / 维持(−4~+4kt) / 增强(dv24≥+5kt)", 14, CDUT_BLUE, bold=True)
add_text(s, Inches(0.9), Inches(1.82), Inches(11.5), Inches(0.5),
         "预测台风强度，最容易想到的是回归（直接输出风速值）。但我们选择分类，三个理由：", 16, DARK)
items = [
    ("① 业务需求", 0, True),
    ("防灾决策关心的是「会不会继续增强」这一趋势，而非精确的风速数值；趋势比数值更有行动价值。", 1, False),
    ("② 数据本质", 0, True),
    ("强度本身是按等级（TD/TS/TY/STY…）记录的离散量，强行回归连续值会引入额外的量纲与方差。", 1, False),
    ("③ 样本效率", 0, True),
    ("小样本下，三分类的误差比连续回归更易控制；海域预测（6 类）则天然是分类问题。", 1, False),
]
bullets(s, Inches(0.9), Inches(2.45), Inches(11.5), Inches(3.5), items, size=16, gap=10)

# ============ 第 4 页 · 数据与口径 ============
s = add_slide()
header(s, "数据与口径（2015–2024，CMA 最佳路径）", 4)
add_text(s, Inches(0.9), Inches(1.5), Inches(11.5), Inches(0.5),
         "三处口径直接决定结论可不可信，必须交代清楚：", 16, DARK)
items = [
    ("口径 A · 只统计有编号系统", 0, True),
    ("原始数据含 33 个无名热带低压（编号 0000），含/不含会改变年际排序；主口径取「只统计有编号系统」。", 1, False),
    ("口径 B · 时间步长 3h / 6h", 0, True),
    ("实测时间间隔只有 3h 与 6h 两种；一切差分都除以真实 Δt，禁止按「步数」当等间隔处理。", 1, False),
    ("口径 C · 强度等级剔除温带变性", 0, True),
    ("I=9 是「温带变性」，数值比超强台风(6)还大；取峰值强度前必须先剔除 9 与 0，否则会误判。", 1, False),
]
bullets(s, Inches(0.9), Inches(2.15), Inches(11.5), Inches(4.0), items, size=16, gap=12)

# ============ 第 5 页 · 特征工程 ============
s = add_slide()
header(s, "特征工程：三类特征及其物理意义", 5)
items = [
    ("状态特征 —— 回答「它现在什么样」", 0, True),
    ("当前风速 wnd、气压 pres、纬度 lat、经度 lon、强度等级 level、台风年龄 age_h", 1, False),
    ("时序差分特征 —— 回答「它正在怎么变」（时间序列预测的核心）", 0, True),
    ("过去 24/12/6 小时的强度变化 dv_prev、移速 speed、离岸距离 dist2land、方位角 brg", 1, False),
    ("循环编码特征 —— 解决「周期边界」问题", 0, True),
    ("月份 month_sin/cos：1 月与 12 月相邻；方位 brg_sin/cos：359° 与 1° 相邻。直接当数值会割裂周期。", 1, False),
    ("注：相邻观测真实间隔 tau 重要性最高，第 9 页专门解读并警惕。", 1, False),
]
bullets(s, Inches(0.9), Inches(1.6), Inches(11.5), Inches(4.6), items, size=16, gap=12)

# ============ 第 6 页 · 模型选择 ============
s = add_slide()
header(s, "模型选择：LightGBM + 持续性基线", 6)
add_text(s, Inches(0.9), Inches(1.5), Inches(11.5), Inches(0.5), "为什么是 LightGBM？", 18, CDUT_BLUE, bold=True)
items = [
    ("① 数据形态：结构化表格、特征量纲不一、非线性强 —— GBDT 树模型无需标准化、自动处理非线性。", 1, False),
    ("② 性能与速度：直方图算法比 XGBoost 更快、内存更省，适合十年数据。", 1, False),
    ("③ 可解释：直接输出特征重要性，配合排列重要性能说清「模型靠什么判断」。", 1, False),
]
bullets(s, Inches(0.9), Inches(2.05), Inches(11.5), Inches(2.0), items, size=15, gap=8)
add_text(s, Inches(0.9), Inches(4.15), Inches(11.5), Inches(0.5), "为什么必须配「持续性」基线？", 18, CDUT_BLUE, bold=True)
add_text(s, Inches(0.9), Inches(4.75), Inches(11.5), Inches(1.2),
         "持续性（persistence）是时间序列预测的黄金基线：预测「明天和今天一样」。"
         "本项目中它把一切判成「维持」，对「减弱/增强」识别率 0%（已核实：y_persist 全部=维持）。\n"
         "若模型连「维持」都打不过，任何复杂模型都无意义 —— 模型必须超越它，才证明真的学到了「变化」。",
         15, DARK)

# ============ 第 7 页 · 防泄漏 ============
s = add_slide()
header(s, "可信度保障：按台风分组切分，杜绝时间泄漏", 7)
add_text(s, Inches(0.9), Inches(1.5), Inches(11.5), Inches(0.9),
         "时间序列预测最致命的错误是「数据泄漏」：同一台风的相邻时刻高度相关，若随机切分，t 时刻在训练集、t+6h 在测试集，模型等于「偷看」了未来。", 16, DARK)
add_rect(s, Inches(0.9), Inches(2.75), Inches(11.5), Inches(1.7), LIGHT)
add_text(s, Inches(1.2), Inches(2.95), Inches(10.9), Inches(1.3),
         "原则：按台风 ID 分组切分 —— 同一台风的全部时刻只能落在同一折，不跨训练/测试。\n"
         "数据里保留了 storm_id 与 time 字段（已核实），支持按台风追踪。\n"
         "（具体折数、切分比例以组内训练代码为准，防泄漏原则不变。）",
         15, DARK)
add_text(s, Inches(0.9), Inches(4.9), Inches(11.5), Inches(0.5), "配套证据：排列重要性 + 泄漏量化", 18, CDUT_BLUE, bold=True)
add_text(s, Inches(0.9), Inches(5.5), Inches(11.5), Inches(1.0),
         "特征重要性用「排列重要性」（perm_f1_drop，模型无关）度量，配合 fig15 泄漏量化评估时间泄漏的影响，\n"
         "两者共同保证结论源于真实物理规律，而非泄漏。", 15, DARK)

# ============ 第 8 页 · 结果① 混淆矩阵 ============
s = add_slide()
header(s, "结果①：LightGBM 显著优于持续性基线", 8)
add_pic(s, os.path.join(PREVIEW, "fig13_cm.jpg"), Inches(0.9), Inches(1.5), w=Inches(11.5))
add_text(s, Inches(0.9), Inches(6.35), Inches(11.5), Inches(0.8),
         "基线把一切判成「维持」（减弱/增强 0% 召回，总体 41.5%）；LightGBM 总体准确率 63.7%，"
         "「减弱」召回 76%、「增强」召回 63%。关键：模型真正学会了识别「变化」。",
         14, DARK, bold=True)

# ============ 第 9 页 · 结果② 特征重要度 ============
s = add_slide()
header(s, "结果②：排列重要性（perm_f1_drop）", 9)
add_pic(s, os.path.join(PREVIEW, "fig16_importance.jpg"), Inches(0.9), Inches(1.45), w=Inches(8.2))
add_rect(s, Inches(9.4), Inches(1.6), Inches(3.1), Inches(4.4), LIGHT)
add_text(s, Inches(9.65), Inches(1.8), Inches(2.7), Inches(0.4), "读图要点", 15, CDUT_BLUE, bold=True)
items = [
    ("tau（时间间隔）最高", 0, True),
    ("可能与 3h/6h 观测加密（近登陆）有关 —— 有效信号，也需警惕它在学什么。", 1, False),
    ("wnd、lat/lon 次之", 0, True),
    ("当前强度与位置是主要物理量。", 1, False),
    ("dv_prev、brg、month", 0, True),
    ("时序差分与循环编码均有贡献，验证了特征工程的有效性。", 1, False),
]
bullets(s, Inches(9.65), Inches(2.25), Inches(2.7), Inches(3.6), items, size=12, gap=6)

# ============ 第 10 页 · 结果③ 泄漏量化 + 分强度 ============
s = add_slide()
header(s, "结果③：泄漏量化 + 分强度表现", 10)
add_pic(s, os.path.join(PREVIEW, "fig15_leakage.jpg"), Inches(0.9), Inches(1.55), w=Inches(5.7))
add_pic(s, os.path.join(PREVIEW, "fig14_intensity.jpg"), Inches(6.85), Inches(1.55), w=Inches(5.7))
add_text(s, Inches(0.9), Inches(6.25), Inches(11.5), Inches(0.8),
         "左（fig15）：泄漏量化，评估时间泄漏对结论的影响。右（fig14）：分强度段表现，看模型在不同强度区间预测得好坏。",
         14, DARK)

# ============ 第 11 页 · 结果④ 季节 + 年际 ============
s = add_slide()
header(s, "结果④：台风活动的季节结构 + 年际振荡", 11)
add_pic(s, os.path.join(PREVIEW, "fig17_season.jpg"), Inches(0.9), Inches(1.55), w=Inches(5.7))
add_pic(s, os.path.join(PREVIEW, "fig18_interannual.jpg"), Inches(6.85), Inches(1.55), w=Inches(5.7))
add_text(s, Inches(0.9), Inches(6.25), Inches(11.5), Inches(0.8),
         "台风活动本身的时空背景：夏秋活跃（季节结构）、年份间差异明显（年际振荡）——这解释了模型为何纳入月份循环特征，预测不能「一刀切」。",
         14, DARK)

# ============ 第 12 页 · 扩展：海域转移 ============
s = add_slide()
header(s, "空间维扩展：海域转移预测（多模型 + 神经网络融合）", 12)
add_text(s, Inches(0.9), Inches(1.45), Inches(11.5), Inches(0.9),
         "范式：训练 RF / XGBoost / CatBoost / SVM / 逻辑回归 五个异质基模型 → MLP 学习其输出概率的 stacking 融合（用神经网络学「该信哪个基模型」）。", 15, DARK)

chart_data = CategoryChartData()
chart_data.categories = ["准确率", "macro-F1"]
chart_data.add_series("神经网络融合", (0.624, 0.323))
chart_data.add_series("随机猜测(≈1/6)", (0.167, 0.167))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1.3), Inches(2.5), Inches(5.3), Inches(3.5), chart_data)
chart = gf.chart
chart.has_legend = True
chart.legend.position = XL_LEGEND_POSITION.BOTTOM
chart.legend.include_in_layout = False
chart.has_title = True
chart.chart_title.text_frame.text = "融合模型 vs 随机猜测(≈1/6)"

add_rect(s, Inches(7.0), Inches(2.5), Inches(5.5), Inches(3.5), LIGHT)
add_text(s, Inches(7.3), Inches(2.7), Inches(5.0), Inches(0.4), "方法要点与定位", 15, CDUT_BLUE, bold=True)
items = [
    ("融合器：MLP [128, 64]，dropout 0.3，Adam lr=0.001，早停", 1, False),
    ("交叉验证：按台风分组，scoring=f1_macro（6 类不均衡，宏平均更公平）", 1, False),
    ("诚实定位：用 1975 单年数据做方法论演示，样本量有限，F1 相对强度预测偏弱", 1, False),
    ("价值：展示「多模型对比 + 神经网络融合」这套空间维预测范式", 1, False),
]
bullets(s, Inches(7.3), Inches(3.15), Inches(5.0), Inches(2.8), items, size=13, gap=8)

# ============ 第 13 页 · 总结与局限 ============
s = add_slide()
header(s, "总结 · 局限 · 未来工作", 13)
items = [
    ("结论①　强度趋势可预测", 0, True),
    ("LightGBM 63.7% 显著优于持续性基线 41.5%，对「减弱/增强」有真实识别能力（76% / 63%）。", 1, False),
    ("结论②　海域预测范式可行", 0, True),
    ("多模型 + 神经网络融合在方法上成立，但精度受单年样本限制（准确率 62.4%、macro-F1 0.32）。", 1, False),
    ("结论③　三重手段保可信", 0, True),
    ("按台风分组切分防泄漏 + 排列重要性可解释 + 泄漏量化自证。", 1, False),
    ("局限与未来", 0, True),
    ("强度预测对「维持」类仍偏弱、强台风样本不足；海域预测需补多年数据。\n未来方向：引入 LSTM/Transformer 显式建模时间依赖，并加入海温、风切变等环境场物理因子。", 1, False),
]
bullets(s, Inches(0.9), Inches(1.55), Inches(11.5), Inches(5.2), items, size=16, gap=10)

prs.save(OUT)
print("已生成:", OUT)
print("幻灯片数:", len(prs.slides._sldIdLst))
