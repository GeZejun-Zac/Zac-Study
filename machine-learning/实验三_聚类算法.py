"""实验三  聚类算法（K-means / DBSCAN / 层次聚类 / 葡萄酒）

单文件版：本文件包含该实验所需的全部代码与环境配置，不依赖同目录下的其他 .py 文件，
直接运行即可复现实验报告中的图表与指标。

运行： python 实验三_聚类算法.py
输出： output/exp3/  下的图片（png）、表格（csv）与指标（results.json）

数据准备：无需外部数据，sklearn 现场生成或内置。
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# ---------------------------------------------------------------------------
# 公共配置（原 common.py 的内容，已并入本文件，便于单文件运行）
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RAW = DATA / "raw"
OUT_DIR = ROOT / "output"

# 并行度：默认用满所有核；受限环境可用 DM_N_JOBS=1 关闭多进程
N_JOBS = int(os.environ.get("DM_N_JOBS", "-1"))

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DengXian", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.dpi": 110,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 10,
})


def outdir(exp: str) -> Path:
    p = OUT_DIR / exp
    p.mkdir(parents=True, exist_ok=True)
    return p


def savefig(fig, path, close: bool = True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    if close:
        plt.close(fig)
    return path


def dump_json(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def default(o):
        try:
            if isinstance(o, (np.integer,)):
                return int(o)
            if isinstance(o, (np.floating,)):
                return float(o)
            if isinstance(o, np.ndarray):
                return o.tolist()
        except Exception:
            pass
        return str(o)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=default)
    return path


def banner(title: str):
    line = "=" * 70
    print(f"\n{line}\n{title}\n{line}", flush=True)

print("数据目录:", DATA)
# ---------------------------------------------------------------------------

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering
from sklearn.datasets import make_blobs, make_moons, load_wine
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score, silhouette_samples, adjusted_rand_score, normalized_mutual_info_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from scipy.cluster.hierarchy import dendrogram, linkage as scipy_linkage


OUT = outdir("exp3")
R = {}  # 汇总结果，供报告使用


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def hopkins(X: np.ndarray, m: int | None = None, seed: int = 42) -> float:
    """Hopkins 统计量：越接近 1 越说明数据存在聚类趋势，0.5 左右接近随机。"""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    m = int(0.1 * n) if m is None else m
    mins, maxs = X.min(axis=0), X.max(axis=0)
    U = rng.uniform(mins, maxs, size=(m, d))
    nn = NearestNeighbors(n_neighbors=2).fit(X)
    u = nn.kneighbors(U, n_neighbors=1)[0].ravel()          # 随机点到最近真实点
    idx = rng.choice(n, m, replace=False)
    w = nn.kneighbors(X[idx], n_neighbors=2)[0][:, 1]       # 真实点到最近邻
    return float(u.sum() / (u.sum() + w.sum()))


def knee_point(xs, ys):
    """用「点到弦的最大距离」近似找拐点，返回下标。"""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    x0, y0, x1, y1 = xs[0], ys[0], xs[-1], ys[-1]
    # 点到首尾连线的垂直距离（二维叉积展开，避免 np.cross 的弃用警告）
    denom = np.hypot(y1 - y0, x1 - x0)
    d = np.abs((y1 - y0) * xs - (x1 - x0) * ys + x1 * y0 - y1 * x0) / denom
    return int(np.argmax(d))


def scatter_clusters(ax, X, labels, centers=None, title=""):
    uniq = sorted(set(labels))
    cmap = plt.get_cmap("tab10")
    for i, lab in enumerate(uniq):
        m = labels == lab
        if lab == -1:
            ax.scatter(X[m, 0], X[m, 1], s=12, c="lightgray", marker="x", label="噪声")
        else:
            ax.scatter(X[m, 0], X[m, 1], s=12, color=cmap(i % 10), label=f"簇{lab}")
    if centers is not None:
        ax.scatter(centers[:, 0], centers[:, 1], s=140, c="k", marker="*", label="质心")
    ax.set_title(title)
    ax.set_xticks([]), ax.set_yticks([])
    ax.legend(fontsize=7, loc="best", framealpha=0.6)


# ---------------------------------------------------------------------------
# 1. K-means：blobs 数据
# ---------------------------------------------------------------------------
def part_kmeans():
    banner("1. K-means：make_blobs 数据")
    X, y_true = make_blobs(n_samples=1000, centers=4, cluster_std=1.0, random_state=0)

    fig, ax = plt.subplots(figsize=(5.2, 4))
    ax.scatter(X[:, 0], X[:, 1], s=12, c="#4C72B0")
    ax.set_title(f"原始数据（n=1000, 真实簇数=4）")
    ax.set_xlabel("特征 1"), ax.set_ylabel("特征 2")
    savefig(fig, OUT / "kmeans_01_raw.png")

    # 肘部法则
    ks = list(range(1, 11))
    sse = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(X)
        sse.append(km.inertia_)
    k_knee = ks[knee_point(ks, sse)]

    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot(ks, sse, "o-", color="#4C72B0")
    ax.axvline(k_knee, ls="--", c="r", label=f"肘部 k={k_knee}")
    ax.set_xlabel("簇数 k"), ax.set_ylabel("误差平方和 SSE")
    ax.set_title("K-means 肘部法则：SSE 随 k 变化")
    ax.legend()
    savefig(fig, OUT / "kmeans_02_elbow.png")

    # 轮廓系数（k=2..8）
    sil_rows = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(X)
        s = silhouette_score(X, km.labels_)
        sil_rows.append({"k": k, "silhouette": round(float(s), 4), "SSE": round(float(km.inertia_), 2)})
    best = max(sil_rows, key=lambda r: r["silhouette"])

    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot([r["k"] for r in sil_rows], [r["silhouette"] for r in sil_rows], "s-", color="#DD8452")
    ax.axvline(best["k"], ls="--", c="r", label=f"最优 k={best['k']}")
    ax.set_xlabel("簇数 k"), ax.set_ylabel("轮廓系数")
    ax.set_title("不同 k 值下的平均轮廓系数")
    ax.legend()
    savefig(fig, OUT / "kmeans_03_silhouette.png")

    # 最优方案 vs 肘部方案
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    for ax, k in zip(axes, [k_knee if k_knee >= 2 else 2, best["k"]]):
        km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(X)
        scatter_clusters(ax, X, km.labels_, km.cluster_centers_, f"k={k}（SSE={km.inertia_:.0f}）")
    fig.suptitle("K-means 聚类结果对比")
    savefig(fig, OUT / "kmeans_04_result.png")

    # 轮廓图
    km = KMeans(n_clusters=best["k"], n_init=10, random_state=0).fit(X)
    sv = silhouette_samples(X, km.labels_)
    fig, ax = plt.subplots(figsize=(6, 4))
    y_lower = 10
    for i in range(best["k"]):
        vals = np.sort(sv[km.labels_ == i])
        y_upper = y_lower + len(vals)
        ax.fill_betweenx(np.arange(y_lower, y_upper), 0, vals, alpha=0.8)
        ax.text(-0.05, y_lower + 0.5 * len(vals), f"簇{i}")
        y_lower = y_upper + 10
    ax.axvline(best["silhouette"], ls="--", c="r", label=f"均值 {best['silhouette']:.3f}")
    ax.set_xlabel("轮廓系数"), ax.set_ylabel("样本")
    ax.set_title(f"k={best['k']} 时各样本轮廓系数")
    ax.legend()
    savefig(fig, OUT / "kmeans_05_silhouette_plot.png")

    R["kmeans"] = {
        "n": 1000, "true_k": 4, "elbow_k": k_knee, "best_k": best["k"],
        "best_silhouette": best["silhouette"], "sse_elbow": round(float(sse[k_knee - 1]), 2),
        "sse_best": round(float(KMeans(n_clusters=best["k"], n_init=10, random_state=0).fit(X).inertia_), 2),
        "table": sil_rows,
        "ari_best_vs_true": round(float(adjusted_rand_score(y_true, km.labels_)), 4),
    }
    print("肘部 k =", k_knee, " 轮廓系数最优 k =", best["k"], R["kmeans"]["ari_best_vs_true"])


# ---------------------------------------------------------------------------
# 2. DBSCAN：moons 数据 + Hopkins
# ---------------------------------------------------------------------------
def part_dbscan():
    banner("2. DBSCAN：make_moons 数据")
    X, y_true = make_moons(n_samples=500, noise=0.1, random_state=42)
    H = hopkins(X)
    Hs = [hopkins(X, seed=s) for s in range(30)]
    H_mean, H_min, H_max = float(np.mean(Hs)), float(np.min(Hs)), float(np.max(Hs))

    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    ax.scatter(X[:, 0], X[:, 1], s=12, c="#55A868")
    ax.set_title(f"原始数据（两个月牙，n=500） Hopkins 均值={H_mean:.3f}")
    ax.set_xlabel("特征 1"), ax.set_ylabel("特征 2")
    savefig(fig, OUT / "dbscan_01_raw.png")

    fig, ax = plt.subplots(figsize=(5.6, 3.2))
    ax.hist(Hs, bins=12, color="#4C72B0")
    ax.axvline(0.5, ls="--", c="gray", label="随机数据 H≈0.5")
    ax.axvline(H_mean, ls="-", c="r", label=f"均值 {H_mean:.3f}")
    ax.set_xlabel("Hopkins 统计量"), ax.set_ylabel("频数")
    ax.set_title("Hopkins 统计量 30 次重复抽样分布")
    ax.legend(fontsize=8)
    savefig(fig, OUT / "dbscan_00_hopkins.png")

    # k-距离曲线确定 eps
    k = 5
    dist, _ = NearestNeighbors(n_neighbors=k).fit(X).kneighbors(X)
    kdist = np.sort(dist[:, -1])
    eps_knee = float(kdist[knee_point(np.arange(len(kdist)), kdist)])

    # 网格搜索：以 k-距离拐点为基准上下浮动，结合轮廓系数与「簇数不过度切分」约束选参
    grid = []
    for eps in np.round(eps_knee * np.array([0.7, 0.85, 1.0, 1.15, 1.3]), 3):
        for ms in (3, 5, 8, 10):
            lab = DBSCAN(eps=float(eps), min_samples=ms).fit_predict(X)
            n_cl = len(set(lab)) - (1 if -1 in lab else 0)
            noise = float((lab == -1).mean())
            s = float(silhouette_score(X, lab)) if n_cl >= 2 and noise < 0.4 else -1.0
            grid.append({"eps": float(eps), "min_samples": ms, "n_clusters": n_cl,
                         "noise_ratio": round(noise, 4), "silhouette": round(s, 4)})
    two = [g for g in grid if g["n_clusters"] == 2 and g["noise_ratio"] < 0.4]
    ok = [g for g in grid if g["n_clusters"] >= 2 and g["noise_ratio"] < 0.4]
    best = max(two, key=lambda g: g["silhouette"]) if two else max(ok, key=lambda g: g["silhouette"])

    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot(kdist, color="#4C72B0")
    ax.axhline(eps_knee, ls="--", c="r", label=f"拐点 eps={eps_knee:.3f}")
    ax.set_xlabel("样本（按第 5 近邻距离排序）"), ax.set_ylabel("第 5 近邻距离")
    ax.set_title("DBSCAN 参数选择：k-距离曲线（k=5）")
    ax.legend()
    savefig(fig, OUT / "dbscan_02_kdist.png")

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, eps, t in zip(axes, [eps_knee * 0.6, eps_knee, eps_knee * 1.8],
                          ["eps 偏小（过分割）", "eps=拐点值", "eps 偏大（欠分割）"]):
        lab = DBSCAN(eps=float(eps), min_samples=best["min_samples"]).fit_predict(X)
        n_cl = len(set(lab)) - (1 if -1 in lab else 0)
        scatter_clusters(ax, X, lab, None, f"{t}\neps={eps:.3f}, 簇数={n_cl}, 噪声={np.mean(lab == -1):.1%}")
    fig.suptitle("DBSCAN 邻域半径 eps 对聚类结果的影响")
    savefig(fig, OUT / "dbscan_03_eps_compare.png")

    lab = DBSCAN(eps=best["eps"], min_samples=best["min_samples"]).fit_predict(X)
    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    scatter_clusters(ax, X, lab, None,
                     f"DBSCAN 最优：eps={best['eps']}, min_samples={best['min_samples']}\n"
                     f"轮廓系数={best['silhouette']:.3f}, 噪声比={best['noise_ratio']:.1%}")
    savefig(fig, OUT / "dbscan_04_result.png")

    R["dbscan"] = {"hopkins": round(H, 4), "eps_knee": round(eps_knee, 3), "k": k,
                   "best": best, "grid": sorted(grid, key=lambda g: -g["silhouette"])[:8],
                   "labels_ari_vs_true": round(float(adjusted_rand_score(y_true, lab)), 4),
                   "n_clusters_true": 2,
                   "hopkins_runs": {"mean": round(H_mean, 4), "min": round(H_min, 4), "max": round(H_max, 4),
                                    "n": 30}}
    print("Hopkins 30 次:", round(H_mean, 4), round(H_min, 4), round(H_max, 4), " best =", best)


# ---------------------------------------------------------------------------
# 3. 层次聚类：一维数据
# ---------------------------------------------------------------------------
def part_agglo():
    banner("3. Agglomerative：一维数据")
    np.random.seed(0)
    data = np.concatenate((np.random.normal(1, 0.5, 30),
                           np.random.normal(3, 0.3, 20),
                           np.random.normal(5, 0.4, 25))).reshape(-1, 1)
    vals = data.ravel()

    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.scatter(np.arange(len(vals)), vals, s=16, c="#4C72B0")
    ax.set_xlabel("样本序号"), ax.set_ylabel("取值")
    ax.set_title("一维数据分布（真实由 3 个正态分布混合生成）")
    savefig(fig, OUT / "agglo_01_data.png")

    # 不同簇数与连接方式
    combos = [(3, "ward"), (3, "complete"), (3, "average"), (3, "single"),
              (4, "ward"), (2, "ward")]
    fig, axes = plt.subplots(2, 3, figsize=(13, 6))
    rows = []
    for ax, (k, link) in zip(axes.ravel(), combos):
        model = AgglomerativeClustering(n_clusters=k, metric="euclidean", linkage=link)
        lab = model.fit_predict(data)
        for i in range(k):
            ax.scatter(np.arange(len(vals))[lab == i], vals[lab == i], s=18, label=f"簇{i}")
        ax.set_title(f"n_clusters={k}, linkage={link}")
        ax.set_xlabel("样本序号"), ax.set_ylabel("取值")
        ax.legend(fontsize=7)
        sil = silhouette_score(data, lab) if len(set(lab)) > 1 else float("nan")
        rows.append({"n_clusters": k, "linkage": link, "silhouette": round(float(sil), 4)})
    fig.suptitle("层次聚类：簇数与连接方式的影响（ward=最小方差，average=平均距离，complete=最大距离，single=最近邻）")
    fig.tight_layout()
    savefig(fig, OUT / "agglo_02_compare.png")

    # 树状图
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, method in zip(axes, ["ward", "complete"]):
        Z = scipy_linkage(data, method=method)
        dendrogram(Z, ax=ax, no_labels=True, color_threshold=0)
        ax.set_title(f"树状图（linkage={method}）")
        ax.set_xlabel("样本"), ax.set_ylabel("距离")
        ax.axhline(1.0, ls="--", c="r")
    fig.tight_layout()
    savefig(fig, OUT / "agglo_03_dendrogram.png")

    R["agglo"] = {"n": int(len(vals)), "true_groups": 3, "rows": rows}
    print(rows)


# ---------------------------------------------------------------------------
# 4. 葡萄酒数据
# ---------------------------------------------------------------------------
def part_wine():
    banner("4. 葡萄酒数据集聚类")
    wine = load_wine()
    X, y = wine.data, wine.target
    names_cn = ["酒精", "苹果酸", "灰分", "灰分碱度", "镁", "总酚", "黄酮类", "非黄酮类酚",
                "原花青素", "颜色强度", "色调", "稀释酒 OD280/OD315", "脯氨酸"]

    Xs = StandardScaler().fit_transform(X)
    pca = PCA(n_components=0.95).fit(Xs)
    Z = pca.transform(Xs)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    n_show = len(pca.explained_variance_ratio_)
    ax.bar(range(1, n_show + 1), pca.explained_variance_ratio_, alpha=0.85, label="单个主成分")
    ax.plot(range(1, n_show + 1), np.cumsum(pca.explained_variance_ratio_), "o-", c="r", label="累计")
    ax.axhline(0.95, ls="--", c="gray")
    ax.axvline(pca.n_components_, ls=":", c="k", label=f"保留 {pca.n_components_} 维")
    ax.set_xlabel("主成分"), ax.set_ylabel("解释方差比例")
    ax.set_title("葡萄酒数据 PCA：累计解释方差（阈值 95%）")
    ax.legend(fontsize=8)
    savefig(fig, OUT / "wine_01_pca_var.png")

    ks = list(range(1, 11))
    sse = [KMeans(n_clusters=k, n_init=10, random_state=0).fit(Z).inertia_ for k in ks]
    k_knee = ks[knee_point(ks, sse)]
    sils = []
    for k in range(2, 9):
        lab = KMeans(n_clusters=k, n_init=10, random_state=0).fit_predict(Z)
        sils.append({"k": k, "silhouette": round(float(silhouette_score(Z, lab)), 4)})
    k_best = max(sils, key=lambda r: r["silhouette"])["k"]

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].plot(ks, sse, "o-", color="#4C72B0")
    axes[0].axvline(k_knee, ls="--", c="r", label=f"拐点 k={k_knee}")
    axes[0].set_title("肘部法则（PCA 降维后）"), axes[0].set_xlabel("k"), axes[0].set_ylabel("SSE")
    axes[0].legend()
    axes[1].plot([r["k"] for r in sils], [r["silhouette"] for r in sils], "s-", color="#DD8452")
    axes[1].axvline(k_best, ls="--", c="r", label=f"最优 k={k_best}")
    axes[1].set_title("轮廓系数"), axes[1].set_xlabel("k"), axes[1].set_ylabel("轮廓系数")
    axes[1].legend()
    fig.tight_layout()
    savefig(fig, OUT / "wine_02_elbow_sil.png")

    k = 3
    km = KMeans(n_clusters=k, n_init=50, random_state=0).fit(Z)
    lab = km.labels_
    ari = adjusted_rand_score(y, lab)
    nmi = normalized_mutual_info_score(y, lab)
    sil = silhouette_score(Z, lab)

    # 与真实标签的列联表
    ct = np.zeros((3, 3), int)
    for a, b in zip(y, lab):
        ct[a, b] += 1

    # t-SNE 可视化
    ts = TSNE(n_components=2, perplexity=30, random_state=0, init="pca").fit_transform(Xs)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, labels, title in [(axes[0], y, "真实品种标签"), (axes[1], lab, "K-means 聚类结果（k=3）")]:
        for c in range(3):
            m = labels == c
            ax.scatter(ts[m, 0], ts[m, 1], s=18, alpha=0.85, label=f"类{c}")
        ax.set_title(title), ax.set_xticks([]), ax.set_yticks([]), ax.legend(fontsize=8)
    fig.suptitle(f"葡萄酒数据 t-SNE 可视化（ARI={ari:.3f}, NMI={nmi:.3f}, 轮廓系数={sil:.3f}）")
    fig.tight_layout()
    savefig(fig, OUT / "wine_03_tsne.png")

    # 特征贡献：簇间方差分析 F 值 + 各簇标准化均值
    from sklearn.feature_selection import f_classif
    F, _ = f_classif(Xs, lab)
    prof = np.vstack([Xs[lab == c].mean(axis=0) for c in range(k)])
    fig, ax = plt.subplots(figsize=(9, 3.8))
    im = ax.imshow(prof, cmap="RdBu_r", vmin=-1.6, vmax=1.6, aspect="auto")
    ax.set_xticks(range(13)), ax.set_xticklabels(names_cn, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(k)), ax.set_yticklabels([f"簇{c}" for c in range(k)])
    for i in range(k):
        for j in range(13):
            ax.text(j, i, f"{prof[i, j]:.1f}", ha="center", va="center", fontsize=6.5)
    ax.set_title("各簇 13 个化学成分的标准化均值（红高蓝低）")
    fig.colorbar(im, ax=ax, shrink=0.85)
    savefig(fig, OUT / "wine_04_profile.png")

    order = np.argsort(-F)
    top = [{"feature": names_cn[i], "F": round(float(F[i]), 2),
            "means": [round(float(prof[c, i]), 3) for c in range(k)]} for i in order[:6]]

    # 外部/内部指标与簇规模
    from sklearn.metrics import calinski_harabasz_score
    ch = float(calinski_harabasz_score(Z, lab))
    sizes = [int((lab == c).sum()) for c in range(k)]
    mapping = {c: int(np.bincount(y[lab == c], minlength=3).argmax()) for c in range(k)}
    acc = float(np.mean([mapping[l] == t for l, t in zip(lab, y)]))

    # DBSCAN 在同一数据上的参数扫描
    scan = []
    best_db = {"ari": -1}
    for eps in np.round(np.arange(0.8, 2.8, 0.1), 1):
        l2 = DBSCAN(eps=float(eps), min_samples=5).fit_predict(Z)
        n_cl = len(set(l2)) - (1 if -1 in l2 else 0)
        noise = int((l2 == -1).sum())
        a2 = float(adjusted_rand_score(y, l2))
        scan.append({"eps": float(eps), "n_clusters": n_cl, "noise": noise, "ari": round(a2, 4)})
        if n_cl >= 2 and a2 > best_db["ari"]:
            best_db = {"eps": float(eps), "ari": round(a2, 4), "n_clusters": n_cl, "noise": noise}
    R["wine"] = {"n": int(X.shape[0]), "p": int(X.shape[1]), "pca_components": int(pca.n_components_),
                 "pca_var": round(float(pca.explained_variance_ratio_.sum()), 4),
                 "elbow_k": k_knee, "sil_best_k": k_best, "sil_table": sils,
                 "final_k": k, "ari": round(float(ari), 4), "nmi": round(float(nmi), 4),
                 "silhouette": round(float(sil), 4), "confusion": ct.tolist(), "top_features": top,
                 "ch": round(ch, 2), "sizes": sizes, "purity_acc": round(acc, 4),
                 "dbscan_scan": scan, "dbscan_best": best_db}
    print("PCA 维数", pca.n_components_, " 肘部", k_knee, " 轮廓最优", k_best)
    print("ARI", round(ari, 4), "NMI", round(nmi, 4), "sil", round(sil, 4), "CH", round(ch, 2), "簇规模", sizes)
    print("wine-DBSCAN 最优:", best_db)


if __name__ == "__main__":
    part_kmeans()
    part_dbscan()
    part_agglo()
    part_wine()
    dump_json(R, OUT / "results.json")
    banner(f"实验三完成，结果已写入 {OUT}")
