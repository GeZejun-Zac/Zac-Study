"""实验一  财政收入影响因素分析及预测模型

单文件版：本文件包含该实验所需的全部代码与环境配置，不依赖同目录下的其他 .py 文件，
直接运行即可复现实验报告中的图表与指标。

运行： python 实验一_财政收入影响因素分析及预测.py
输出： output/exp1/  下的图片（png）、表格（csv）与指标（results.json）

数据准备：data/raw/fiscal/ 下需有 revenue.xls、VAT.xls、sales_tax.xls、enterprise_income.xls、personal_Income.xls 五张表（已随项目提供）。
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

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LassoCV, RidgeCV
from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler


OUT = outdir("exp1")
ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw" / "fiscal"
R = {"datasets": {}}
SEED = 42
HS = [3, 5, 8, 12]
ALPHAS = [1e-4, 1e-3, 1e-2, 1e-1]

# 财政总收入表的自变量编号 → 含义（与实验指导书的 13 个指标一一对应，x6 年末总人口未入选）
REVENUE_NAMES = {
    "x1": "社会从业人数", "x2": "在岗职工工资总额", "x3": "社会消费品零售总额",
    "x4": "城镇居民人均可支配收入", "x5": "城镇居民人均消费性支出", "x7": "全社会固定资产投资额",
}

DATASETS = [
    {"key": "revenue", "label": "财政总收入", "file": "revenue.xls", "unit": "亿元", "names": REVENUE_NAMES},
    {"key": "VAT", "label": "增值税", "file": "VAT.xls", "unit": "万元", "names": {}},
    {"key": "sales_tax", "label": "政府性基金收入", "file": "sales_tax.xls", "unit": "万元", "names": {}},
    {"key": "enterprise", "label": "企业所得税", "file": "enterprise_income.xls", "unit": "万元", "names": {}},
    {"key": "personal", "label": "个人所得税", "file": "personal_Income.xls", "unit": "万元", "names": {}},
]


# ---------------------------------------------------------------------------
def load_tables():
    tables = []
    for d in DATASETS:
        p = RAW / d["file"]
        df = pd.read_excel(p)
        df = df.rename(columns={df.columns[0]: "年份"})
        df = df.loc[:, [c for c in df.columns if not str(c).startswith("Unnamed")]]
        df = df.drop(columns=[c for c in df.columns if str(c).startswith("y_pred")], errors="ignore")
        feats = [c for c in df.columns if str(c).startswith("x")]
        # 有 y_pred 的表单独保留
        raw = pd.read_excel(p)
        raw = raw.rename(columns={raw.columns[0]: "年份"})
        ypred = raw["y_pred"] if "y_pred" in raw.columns else None
        df["y"] = pd.to_numeric(df["y"], errors="coerce")
        for f in feats:
            df[f] = pd.to_numeric(df[f], errors="coerce")
        tables.append({**d, "df": df.sort_values("年份").reset_index(drop=True),
                       "features": feats, "ypred": None if ypred is None else ypred.reset_index(drop=True)})
    return tables


def display_names(d: dict) -> list[str]:
    return [d["names"].get(f, str(f)) for f in d["features"]]


# ---------------------------------------------------------------------------
def adaptive_lasso(X, y, gamma=1.0, seed=SEED):
    ridge = RidgeCV(alphas=np.logspace(-3, 3, 25)).fit(X, y)
    beta0 = ridge.coef_
    w = np.power(np.abs(beta0) + 1e-6, -gamma)
    w = w / w.mean()
    lasso = LassoCV(cv=5, alphas=np.logspace(-4, 1, 80), max_iter=50000,
                    random_state=seed).fit(X * w, y)
    return lasso.coef_ / w, lasso.alpha_, ridge.alpha_


def vif_table(X, names):
    corr = np.corrcoef(X, rowvar=False)
    inv = np.linalg.pinv(corr)
    return [{"变量": n, "VIF": round(float(inv[i, i]), 2)} for i, n in enumerate(names)]


def gm11(x0, steps=2):
    x0 = np.asarray(x0, float)
    if (x0 <= 0).any():
        x0 = x0 - x0.min() + 1.0
    n = len(x0)
    x1 = np.cumsum(x0)
    z1 = 0.5 * (x1[1:] + x1[:-1])
    B = np.column_stack([-z1, np.ones_like(z1)])
    a, b = np.linalg.lstsq(B, x0[1:], rcond=None)[0]

    def x1h(k):
        return (x0[0] - b / a) * np.exp(-a * k) + b / a if abs(a) > 1e-12 else x0[0] * (k + 1)

    fitted = np.array([x1h(k) - x1h(k - 1) for k in range(n)])
    future = np.array([x1h(n - 1 + i) - x1h(n - 2 + i) for i in range(1, steps + 1)])
    e = x0 - fitted
    s1, s2 = x0.std(ddof=1), e.std(ddof=1)
    C = float(s2 / s1) if s1 > 0 else np.nan
    P = float(np.mean(np.abs(e - e.mean()) < 0.6745 * s1))
    return {"a": float(a), "b": float(b), "fitted": fitted, "future": future,
            "C": round(C, 4), "P": round(P, 4)}


def grade(C):
    return "好" if C < 0.35 else "合格" if C < 0.5 else "勉强合格" if C < 0.65 else "不合格"


def fit_bp(h, alpha, Xtr, ytr, Xte, seeds=(0, 1, 2)):
    preds = []
    for sd in seeds:
        net = MLPRegressor(hidden_layer_sizes=(h,), activation="tanh", solver="lbfgs",
                           alpha=alpha, max_iter=20000, tol=1e-7, random_state=sd)
        net.fit(Xtr, ytr)
        preds.append(net.predict(Xte))
    return np.mean(preds, axis=0)


def run_dataset(d: dict, make_figs: bool = False):
    df = d["df"]
    feats = d["features"]
    names = display_names(d)
    train = df[df["y"].notna()].reset_index(drop=True)
    future = df[df["y"].isna()].reset_index(drop=True)
    X_raw = train[feats].values.astype(float)
    y = train["y"].values.astype(float)
    years = train["年份"].values
    scaler = StandardScaler().fit(X_raw)
    X = scaler.transform(X_raw)
    yz = (y - y.mean()) / y.std(ddof=0)
    # 财政收入呈指数增长，BP 的目标取对数后建模更平稳（预测时再指数还原）
    log_mode = bool((y > 0).all())
    yt = np.log(y) if log_mode else y.copy()
    yt_mu, yt_sd = yt.mean(), yt.std(ddof=0)
    ytz = (yt - yt_mu) / yt_sd

    def inv(arr):
        v = arr * yt_sd + yt_mu
        return np.exp(v) if log_mode else v

    vifs = vif_table(X, names)
    coef_al, alpha_al, alpha_r = adaptive_lasso(X, yz)
    lasso = LassoCV(cv=5, alphas=np.logspace(-4, 1, 80), max_iter=50000, random_state=SEED).fit(X, yz)
    ridge = RidgeCV(alphas=np.logspace(-3, 3, 25)).fit(X, yz)
    pearson = [float(np.corrcoef(X[:, i], yz)[0, 1]) for i in range(len(feats))]

    idx = [i for i in range(len(feats)) if abs(coef_al[i]) > 1e-6]
    if not idx:
        idx = list(range(len(feats)))
    sel_names = [names[i] for i in idx]

    # GM(1,1)
    gm_rows, gm_series = [], {}
    for i in idx:
        col = feats[i]
        res = gm11(train[col].values, len(future) or 2)
        gm_series[names[i]] = res
        row = {"指标": names[i], "发展系数a": round(res["a"], 5), "灰作用量b": round(res["b"], 3),
               "后验差比C": res["C"], "小误差概率P": res["P"], "精度等级": grade(res["C"])}
        if len(future):
            row["2014预测"] = round(float(res["future"][0]), 3)
            if len(future) > 1:
                row["2015预测"] = round(float(res["future"][1]), 3)
            row["表中原值"] = round(float(future[col].values[0]), 3)
        gm_rows.append(row)

    # 外推特征：优先使用表中已给出的 2014/2015 年自变量值（表内即灰色外推结果），缺失时用本文 GM 预测
    if len(future):
        X_future = future[[feats[i] for i in idx]].values.astype(float)
    else:
        X_future = np.array([gm_series[names[i]]["future"] for i in idx]).T
    X_future_std = (X_future - scaler.mean_[idx]) / scaler.scale_[idx]

    # LOOCV 网格（误差按原量纲的相对误差计算）
    n = len(y)
    scores = {}
    for h in HS:
        for a in ALPHAS:
            errs = []
            for i in range(n):
                mask = np.ones(n, bool)
                mask[i] = False
                p = fit_bp(h, a, X[mask][:, idx], ytz[mask], X[i:i + 1][:, idx], seeds=(0,))[0]
                p_orig = float(inv(np.array([p]))[0])
                errs.append(abs(p_orig - y[i]) / abs(y[i]))
            scores[(h, a)] = float(np.mean(errs) * 100)
    best = min(scores, key=scores.get)

    fit = inv(fit_bp(best[0], best[1], X[:, idx], ytz, X[:, idx], seeds=(0, 1, 2, 3, 4)))
    fut_raw = inv(fit_bp(best[0], best[1], X[:, idx], ytz, X_future_std, seeds=(0, 1, 2, 3, 4)))

    metrics = {"R2": round(float(r2_score(y, fit)), 4),
               "RMSE": round(float(np.sqrt(mean_squared_error(y, fit))), 3),
               "MAPE": round(float(mean_absolute_percentage_error(y, fit) * 100), 2),
               "LOOCV": round(scores[best], 2)}

    out = {
        "key": d["key"], "label": d["label"], "unit": d["unit"], "features": names,
        "n": int(n), "years": f"{years.min()}-{years.max()}",
        "future_years": [int(v) for v in future["年份"].values] if len(future) else [],
        "vif": vifs,
        "coef": {"adaptive": coef_al.tolist(), "lasso": lasso.coef_.tolist(),
                 "ridge": ridge.coef_.tolist(), "pearson": pearson,
                 "alpha_al": round(float(alpha_al), 4), "alpha_l": round(float(lasso.alpha_), 4),
                 "alpha_ridge": round(float(alpha_r), 4)},
        "selected": sel_names,
        "n_selected": len(idx),
        "gm": gm_rows,
        "bp": {"h": best[0], "alpha": best[1], "grid": {f"{h}|{a}": round(v, 2) for (h, a), v in scores.items()}},
        "metrics": metrics,
        "fit": fit.tolist(), "y": y.tolist(), "years_list": [int(v) for v in years],
        "desc": {c: {"mean": round(float(train[c].mean()), 3), "std": round(float(train[c].std(ddof=1)), 3),
                     "min": round(float(train[c].min()), 3), "max": round(float(train[c].max()), 3)}
                 for c in feats + ["y"]},
        "pred": {int(future["年份"].values[i]): round(float(fut_raw[i]), 3) for i in range(len(future))},
        "future_features": {int(future["年份"].values[i]): {names[j]: float(future[feats[idx[j]]].values[i])
                                                            for j in range(len(idx))} for i in range(len(future))},
    }

    # 与教材 y_pred 对比
    if d["ypred"] is not None:
        yp = pd.to_numeric(d["ypred"], errors="coerce").values
        mask = ~np.isnan(yp[:len(y)])
        if mask.any():
            out["textbook"] = {
                "fit_rmse": round(float(np.sqrt(mean_squared_error(y[mask], yp[:len(y)][mask])), ), 3),
                "fit_mape": round(float(mean_absolute_percentage_error(y[mask], yp[:len(y)][mask]) * 100), 2),
                "pred": {int(future["年份"].values[i]): round(float(yp[len(y) + i]), 2) for i in range(len(future))}}
    return out


def main():
    t0 = time.time()
    banner("1. 读取 5 张财政收入表")
    tables = load_tables()
    for d in tables:
        df = d["df"]
        print(f"{d['label']:6s} {d['file']:24s} {len(df)} 行  自变量 {d['features']}  "
              f"y 非空 {df['y'].notna().sum()} 条")

    overview = []
    for d in tables:
        df = d["df"]
        tr = df[df["y"].notna()]
        overview.append({"数据集": d["label"], "文件": d["file"], "样本期": f"{int(df['年份'].min())}-{int(df['年份'].max())}",
                         "训练样本": int(len(tr)), "自变量个数": len(d["features"]),
                         "预测年份": "、".join(str(int(v)) for v in df[df["y"].isna()]["年份"]) or "—"})
    R["overview"] = overview

    banner("2. 逐表建模（Adaptive-Lasso → GM(1,1) → BP）")
    for d in tables:
        res = run_dataset(d, make_figs=(d["key"] == "revenue"))
        R["datasets"][d["key"]] = res
        m = res["metrics"]
        print(f"{d['label']:6s} 选中 {res['n_selected']} 个特征 {res['selected']}  "
              f"R²={m['R2']:.4f} MAPE={m['MAPE']:.2f}% LOOCV={m['LOOCV']:.2f}%  "
              f"预测={res['pred']}")

    # ---------------- 图表（以财政总收入为主） ----------------
    rev = R["datasets"]["revenue"]
    df = tables[0]["df"]
    tr = df[df["y"].notna()]
    fu = df[df["y"].isna()]

    banner("3. 作图")
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(tr["年份"], tr["y"], "o-", ms=3.5, label="实际值")
    if rev.get("fit"):
        ax.plot(tr["年份"], rev["fit"], "s--", ms=3, label="组合模型拟合")
    ax.plot(list(rev["pred"].keys()), list(rev["pred"].values()), "r*", ms=11, label="本文预测（2014-2015）")
    if "textbook" in rev:
        ax.plot(list(rev["textbook"]["pred"].keys()), list(rev["textbook"]["pred"].values()), "gD",
                ms=6, mfc="none", label="教材给定预测值")
    ax.set_xlabel("年份"), ax.set_ylabel("财政总收入（亿元）")
    ax.set_title("财政总收入：实际值、模型拟合与 2014—2015 年预测")
    ax.legend(fontsize=8)
    savefig(fig, OUT / "图1_财政总收入拟合与预测.png")

    feats = tables[0]["features"]
    names = display_names(tables[0])
    corr = tr[feats + ["y"]].corr()
    fig, ax = plt.subplots(figsize=(7.4, 6))
    im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    lab = names + ["财政总收入"]
    ax.set_xticks(range(len(lab))), ax.set_xticklabels(lab, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(lab))), ax.set_yticklabels(lab, fontsize=8)
    for i in range(len(lab)):
        for j in range(len(lab)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7,
                    color="w" if abs(corr.iloc[i, j]) > 0.6 else "k")
    ax.set_title("自变量与财政总收入的 Pearson 相关系数")
    fig.colorbar(im, ax=ax, shrink=0.8)
    savefig(fig, OUT / "图2_相关性热力图.png")

    vifs = rev["vif"]
    order = sorted(vifs, key=lambda d: d["VIF"])
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.barh([d["变量"] for d in order], [d["VIF"] for d in order], color="#4C72B0")
    ax.axvline(10, ls="--", c="r", label="经验阈值 10")
    ax.set_xlabel("VIF"), ax.set_title("财政总收入模型各自变量的方差膨胀因子")
    ax.legend()
    savefig(fig, OUT / "图3_VIF.png")

    c = rev["coef"]
    idx = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    ax.bar(idx - 0.26, c["adaptive"], 0.26, label="Adaptive-Lasso")
    ax.bar(idx, c["lasso"], 0.26, label="Lasso")
    ax.bar(idx + 0.26, c["ridge"], 0.26, label="Ridge", alpha=0.85)
    ax.set_xticks(idx), ax.set_xticklabels(names, rotation=25, ha="right", fontsize=8)
    ax.axhline(0, c="k", lw=0.8)
    ax.set_ylabel("标准化回归系数")
    ax.set_title("财政总收入：三种正则化方法的系数对比")
    ax.legend(fontsize=8)
    savefig(fig, OUT / "图4_三方法系数对比.png")

    gm = rev["gm"]
    k = min(4, len(gm))
    fig, axes = plt.subplots(1, k, figsize=(4 * k, 3.4))
    axes = np.atleast_1d(axes)
    for ax, row in zip(axes, gm[:k]):
        nm = row["指标"]
        col = feats[[i for i, n in enumerate(names) if n == nm][0]]
        res = gm11(tr[col].values, 2)
        ax.plot(tr["年份"], tr[col], "o-", ms=3, label="实际值")
        ax.plot(tr["年份"], res["fitted"], "s--", ms=3, label="GM(1,1) 拟合")
        ax.plot(tr["年份"].iloc[-1:].tolist() + [2014, 2015][:len(fu)], 
                [tr[col].values[-1]] + list(res["future"][:len(fu)]), "r*", ms=9, label="外推")
        ax.set_title(f"{nm}（C={row['后验差比C']:.3f}）", fontsize=9)
        ax.legend(fontsize=6)
    fig.suptitle("GM(1,1) 对核心自变量的拟合与 2014—2015 年外推", fontsize=10)
    fig.tight_layout()
    savefig(fig, OUT / "图5_GM11拟合.png")

    g = rev["bp"]["grid"]
    mat = np.array([[g[f"{h}|{a}"] for a in ALPHAS] for h in HS])
    fig, ax = plt.subplots(figsize=(4.8, 3.4))
    im = ax.imshow(mat, cmap="YlOrRd")
    ax.set_xticks(range(len(ALPHAS))), ax.set_xticklabels([f"α={a:g}" for a in ALPHAS], fontsize=8)
    ax.set_yticks(range(len(HS))), ax.set_yticklabels([f"h={h}" for h in HS], fontsize=8)
    for i in range(len(HS)):
        for j in range(len(ALPHAS)):
            ax.text(j, i, f"{mat[i, j]:.2f}", ha="center", va="center", fontsize=8)
    ax.set_title("财政总收入：LOOCV 平均相对误差（%）")
    fig.colorbar(im, ax=ax, shrink=0.85)
    savefig(fig, OUT / "图6_BP网格.png")

    fig, ax = plt.subplots(figsize=(8, 3.6))
    labels = [v["label"] for v in R["datasets"].values()]
    v14 = [list(v["pred"].values())[0] if v["pred"] else np.nan for v in R["datasets"].values()]
    v15 = [list(v["pred"].values())[1] if len(v["pred"]) > 1 else np.nan for v in R["datasets"].values()]
    norm14 = [a / b for a, b in zip(v14, [v["y"][-1] for v in R["datasets"].values()])]
    norm15 = [a / b for a, b in zip(v15, [v["y"][-1] for v in R["datasets"].values()])]
    x = np.arange(len(labels))
    ax.bar(x - 0.18, norm14, 0.36, label="2014 / 末年")
    ax.bar(x + 0.18, norm15, 0.36, label="2015 / 末年")
    ax.axhline(1, ls="--", c="gray", lw=0.8)
    ax.set_xticks(x), ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("相对末年实际值的倍数")
    ax.set_title("五类财政收入 2014、2015 年预测值相对 2013 年的变化（统一口径）")
    ax.legend()
    savefig(fig, OUT / "图7_分项预测对比.png")

    # 逐年相对误差
    errs = [(abs(fi - yi) / yi) * 100 for fi, yi in zip(rev["fit"], rev["y"])]
    fig, ax = plt.subplots(figsize=(8.4, 3.4))
    ax.bar(rev["years_list"], errs, color="#DD8452", width=0.7)
    ax.set_xticks(rev["years_list"][::2])
    ax.set_xticklabels([str(y) for y in rev["years_list"][::2]])
    ax.axhline(float(np.mean(errs)), ls="--", c="r", label=f"平均 MAPE={np.mean(errs):.2f}%")
    ax.set_xlabel("年份"), ax.set_ylabel("相对误差（%）")
    ax.set_title("财政总收入组合模型逐年相对误差")
    ax.legend()
    savefig(fig, OUT / "图8_逐年误差.png")

    dump_json(R, OUT / "results.json")
    banner(f"实验一完成，用时 {time.time() - t0:.1f}s，结果在 {OUT}")


if __name__ == "__main__":
    main()





