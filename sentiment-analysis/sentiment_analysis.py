# -*- coding: utf-8 -*-
"""
情感分析作业：朴素贝叶斯 vs 逻辑回归 × 三种文本表示，对比测试准确率

三种文本表示（特征选择步骤不实现）：
  ① 词频/计数向量     —— sklearn CountVectorizer
  ② 整句所有 token 的平均向量 —— fastText 中文词向量 cc.zh.300（jieba 分词后逐词取向量求平均）
  ③ TF-IDF           —— sklearn TfidfVectorizer

两个模型：
  - 朴素贝叶斯：①③ 用 MultinomialNB（特征为非负词频/权重）；
                ② 词向量是连续实值、含负数，MultinomialNB 不适用，改用 GaussianNB。
  - 逻辑回归：三种表示都使用 LogisticRegression。

数据切割：sklearn.model_selection.train_test_split（第三章，分层抽样保证正负比例一致）

运行：D:/anaconda3/python.exe sentiment_analysis.py
"""
import os
import re
import sys
import logging

import numpy as np
import pandas as pd
import jieba

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB, GaussianNB
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

jieba.setLogLevel(logging.WARNING)  # 关掉 jieba 的 “Building prefix dict” 提示

# ===================== 配置区（改这里） =====================
DATA_PATH = r"D:\sentiment_analysis\comments.csv"   # 评论数据文件（.csv 或 .xlsx）
TEXT_COL = None       # 文本列名；None = 自动识别（评论/text/content/正文/review/title）
LABEL_COL = None      # 标签列名；None = 自动识别（label/标签/情感/sentiment/正负）
LABEL_MAP = None      # 手工指定标签映射，如 {"正面": 1, "负面": 0}；None = 自动推断
KV_PATH = r"D:\fasttext-crawl\cc.zh.300.kv"          # fastText 词向量（gensim 二进制）
TEST_SIZE = 0.2       # 测试集比例
RANDOM_STATE = 42     # 随机种子，保证结果可复现

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"           # 画图用中文字体
# ==========================================================

# 正向/负向标签的常见写法（自动推断时用）
_POS_WORDS = {"1", "正", "正面", "积极", "好评", "喜欢", "满意", "pos", "positive", "正向", "推荐"}
_NEG_WORDS = {"0", "负", "负面", "消极", "差评", "不喜欢", "不满意", "neg", "negative", "负向", "吐槽"}


def load_data(path):
    """读取 csv / xlsx，返回 DataFrame。"""
    if not os.path.exists(path):
        sys.exit(f"[错误] 找不到数据文件：{path}\n请修改脚本顶部 DATA_PATH。")
    if path.lower().endswith((".xlsx", ".xls")):
        df = pd.read_excel(path)
    else:
        try:
            df = pd.read_csv(path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(path, encoding="gbk")
    print(f"[数据] 读取 {path}，共 {len(df)} 行，列：{list(df.columns)}")
    return df


def pick_column(df, cands, kind):
    """按候选名自动挑列。"""
    for c in cands:
        if c in df.columns:
            return c
    # 找不到就报错并提示所有列名
    sys.exit(f"[错误] 未找到{kind}列，候选：{cands}\n实际列名：{list(df.columns)}\n"
             f"请在脚本顶部把 TEXT_COL / LABEL_COL 指定成实际列名。")


def normalize_labels(series):
    """把各种写法的标签归一成 0(负)/1(正)。返回 (labels, 映射说明)。"""
    raw = series.astype(str).str.strip()
    uniq = sorted(set(raw))

    # 已经是 0/1
    if uniq == ["0", "1"]:
        return raw.astype(int), "0=负, 1=正"
    # 数值型（如 -1/1 或 1/2）
    if all(s.replace(".", "", 1).replace("-", "", 1).isdigit() for s in uniq):
        vals = sorted({float(s) for s in uniq})
        if len(vals) == 2:
            lo, hi = vals
            m = {str(int(lo)): 0, str(int(hi)): 1}
            if LABEL_MAP is None:
                return raw.map(m).astype(int), f"{m}（数值取小=负、大=正）"
    # 文本型：靠关键词映射
    if LABEL_MAP:
        return raw.map(LABEL_MAP), str(LABEL_MAP)
    m = {}
    for s in uniq:
        low = s.lower()
        if low in _POS_WORDS:
            m[s] = 1
        elif low in _NEG_WORDS:
            m[s] = 0
    if set(m.values()) == {0, 1} and all(s in m for s in uniq):
        return raw.map(m).astype(int), str(m)
    sys.exit(f"[错误] 无法自动识别标签取值 {uniq}\n"
             f"请在脚本顶部 LABEL_MAP 里写明映射，例如 LABEL_MAP = {{'{uniq[0]}': 1, '{uniq[-1]}': 0}}")


def tokenize(text):
    """jieba 分词，去掉空白、纯标点/数字 token。①③ 的 vectorizer 与 ② 都用它。"""
    if not isinstance(text, str):
        return []
    out = []
    for t in jieba.cut(text):
        t = t.strip()
        if t and re.search(r"[\u4e00-\u9fffA-Za-z]", t):  # 保留含中文/字母的 token
            out.append(t)
    return out


def load_kv(path):
    """加载 fastText 词向量（gensim KeyedVectors，秒级）。"""
    from gensim.models import KeyedVectors
    import time
    t = time.time()
    kv = KeyedVectors.load(path)
    print(f"[词向量] 加载 {path}：{len(kv)} 词 × {kv.vector_size} 维，耗时 {time.time()-t:.1f}s")
    return kv


def get_vector(kv, word):
    """取词向量；词表外(OOV)的复合词退化为其单字向量的平均。"""
    if word in kv:
        return kv[word]
    chars = [c for c in word if c in kv]
    if chars:
        return np.mean([kv[c] for c in chars], axis=0)
    return None


def embed_avg(texts, kv):
    """整句所有 token 的平均向量。"""
    dim = kv.vector_size
    vecs, oov_tok, tot_tok = [], 0, 0
    for text in texts:
        toks = tokenize(text)
        tot_tok += len(toks)
        embs = []
        for t in toks:
            v = get_vector(kv, t)
            if v is None:
                oov_tok += 1
            else:
                embs.append(v)
        vecs.append(np.mean(embs, axis=0) if embs else np.zeros(dim))
    if tot_tok:
        print(f"[平均向量] token 覆盖率 {100*(1-oov_tok/tot_tok):.1f}%（{tot_tok-oov_tok}/{tot_tok} 命中词表）")
    return np.vstack(vecs)


def run_one_representation(name, X_train, X_test, y_train, y_test, use_multinomial):
    """在一个表示上训练朴素贝叶斯 + 逻辑回归，返回两个准确率。"""
    nb = MultinomialNB() if use_multinomial else GaussianNB()
    lr = LogisticRegression(max_iter=2000, solver="liblinear")

    nb.fit(X_train, y_train)
    lr.fit(X_train, y_train)

    acc_nb = accuracy_score(y_test, nb.predict(X_test))
    acc_lr = accuracy_score(y_test, lr.predict(X_test))
    print(f"  {name}: 朴素贝叶斯={acc_nb:.4f}  逻辑回归={acc_lr:.4f}")
    return acc_nb, acc_lr


def make_chart(df, path):
    """画分组柱状图对比准确率。"""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    if os.path.exists(FONT_PATH):
        font_manager.fontManager.addfont(FONT_PATH)
        plt.rcParams["font.sans-serif"] = ["SimHei"]
    plt.rcParams["axes.unicode_minus"] = False

    x = np.arange(len(df))
    w = 0.36
    fig, ax = plt.subplots(figsize=(8, 5.5))
    b1 = ax.bar(x - w/2, df["朴素贝叶斯"] * 100, w, label="朴素贝叶斯", color="#3987e5")
    b2 = ax.bar(x + w/2, df["逻辑回归"] * 100, w, label="逻辑回归", color="#256abf")
    for bars in (b1, b2):
        for r in bars:
            ax.annotate(f"{r.get_height():.1f}%", (r.get_x() + r.get_width()/2, r.get_height()),
                        ha="center", va="bottom", fontsize=10)
    ax.set_xticks(x)
    ax.set_xticklabels(df.index, fontsize=11)
    ax.set_ylabel("测试准确率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("三种文本表示 × 两模型 准确率对比")
    ax.legend()
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"[图表] 已保存 {path}")


def main():
    df = load_data(DATA_PATH)

    text_col = TEXT_COL or pick_column(df, ["评论", "text", "content", "正文", "review", "title"], "文本")
    label_col = LABEL_COL or pick_column(df, ["label", "标签", "情感", "sentiment", "正负", "label_"], "标签")

    texts = df[text_col].astype(str).tolist()
    y, label_note = normalize_labels(df[label_col])
    print(f"[数据] 文本列={text_col}，标签列={label_col}，标签含义={label_note}")
    print(f"[数据] 正样本 {int(y.sum())} 条，负样本 {int(len(y) - y.sum())} 条\n")

    # 第三章：sklearn 数据切割（分层，保证训练/测试正负比例一致）
    texts_train, texts_test, y_train, y_test = train_test_split(
        texts, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y)
    print(f"[切分] 训练集 {len(texts_train)} 条，测试集 {len(texts_test)} 条（test_size={TEST_SIZE}）\n")

    results = {}

    # ① 词频/计数向量
    print("=" * 60 + "\n① 词频/计数向量 (CountVectorizer)")
    cv = CountVectorizer(tokenizer=tokenize)
    X_tr = cv.fit_transform(texts_train)
    X_te = cv.transform(texts_test)
    results["① 词频向量"] = run_one_representation("① 词频向量", X_tr, X_te, y_train, y_test, use_multinomial=True)

    # ② 整句 token 平均向量（fastText）
    print("\n② 整句 token 平均向量 (fastText)")
    kv = load_kv(KV_PATH)
    X_tr = embed_avg(texts_train, kv)
    X_te = embed_avg(texts_test, kv)
    results["② 平均词向量"] = run_one_representation("② 平均词向量", X_tr, X_te, y_train, y_test, use_multinomial=False)

    # ③ TF-IDF
    print("\n③ TF-IDF (TfidfVectorizer)")
    tv = TfidfVectorizer(tokenizer=tokenize)
    X_tr = tv.fit_transform(texts_train)
    X_te = tv.transform(texts_test)
    results["③ TF-IDF"] = run_one_representation("③ TF-IDF", X_tr, X_te, y_train, y_test, use_multinomial=True)

    # 汇总
    res_df = pd.DataFrame(results, index=["朴素贝叶斯", "逻辑回归"]).T
    print("\n" + "=" * 60 + "\n【准确率对比汇总】\n")
    print(res_df.round(4).to_string())
    print("\n注：①③ 朴素贝叶斯用 MultinomialNB；② 平均词向量含负值，改用 GaussianNB。")

    res_df.to_csv(os.path.join(OUT_DIR, "accuracy_result.csv"), encoding="utf-8-sig")
    print(f"\n[结果] 已保存 accuracy_result.csv")
    make_chart(res_df, os.path.join(OUT_DIR, "accuracy_comparison.png"))


if __name__ == "__main__":
    main()
