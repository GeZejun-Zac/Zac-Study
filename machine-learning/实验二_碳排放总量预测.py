"""实验二  上市公司碳排放总量影响因素分析及预测

单文件版：本文件包含该实验所需的全部代码与环境配置，不依赖同目录下的其他 .py 文件，
直接运行即可复现实验报告中的图表与指标。

运行： python 实验二_碳排放总量预测.py
输出： output/exp2/  下的图片（png）、表格（csv）与指标（results.json）

数据准备：data/raw/ 下需有《上市公司-碳排放数据测算（1990-2022年）.xlsx》；首次运行会自动清洗为 data/processed/carbon_clean.csv。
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


# ---------------------------------------------------------------------------
# 碳排放原始表清洗（原 prep_carbon.py 的内容，已并入本文件）
# ---------------------------------------------------------------------------
RAW_XLSX = RAW / "上市公司-碳排放数据测算（1990-2022年）.xlsx"
PROCESSED = DATA / "processed" / "carbon_clean.csv"

ITEM_MAP = {
    "化石燃料燃烧排放": "化石燃料",
    "生物质燃料燃烧排放": "生物质燃料",
    "原料开采逃逸排放": "原料开采逃逸",
    "石油和天然气系统逃逸排放": "油气系统逃逸",
    "电力调入调出间接碳排放": "电力间接",
    "生产过程排放": "生产过程",
    "固体废弃物焚烧排放": "固废焚烧",
    "污水处理导致的排放": "污水处理",
    "土地利用方式转变（森林转为工业用地）导致的排放": "土地利用转变",
}


def prepare_carbon() -> Path:
    """原始 xlsx -> data/processed/carbon_clean.csv（已存在则直接返回）。"""
    if PROCESSED.exists():
        return PROCESSED
    if not RAW_XLSX.exists():
        raise FileNotFoundError(
            f"未找到原始数据 {RAW_XLSX}；请把《上市公司-碳排放数据测算（1990-2022年）.xlsx》放到 data/raw/ 下")
    df = pd.read_excel(RAW_XLSX, sheet_name=0)
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
    df = df.rename(columns=ITEM_MAP)
    df = df.rename(columns={"上市公司碳排放总量（万吨）": "碳排放总量"})
    df = df.drop(columns=[c for c in df.columns if str(c).startswith(("1-", "2-", "3-", "4-"))], errors="ignore")

    items = list(ITEM_MAP.values())
    df["总量重算"] = df[items].sum(axis=1) / 10000.0
    diff = (df["总量重算"] - df["碳排放总量"]).abs()
    print("总量交叉校验：最大绝对差 %.6f 万吨" % diff.max())

    df["季度"] = df["月份"].map({3: 1, 6: 2, 9: 3, 12: 4}).astype(int)
    df["年度"] = df["年份"]
    df = df.sort_values(["股票代码", "会计期间"]).reset_index(drop=True)
    df["碳排放总量"] = df["总量重算"].round(4)
    df = df.drop(columns=["总量重算"])
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED, index=False, encoding="utf-8-sig")
    print("清洗完成：", df.shape, "->", PROCESSED)
    return PROCESSED


import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LassoCV, LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor


warnings.filterwarnings("ignore")
OUT = outdir("exp2")
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "processed" / "carbon_clean.csv"

ITEMS = ["化石燃料", "生物质燃料", "原料开采逃逸", "油气系统逃逸", "电力间接",
         "生产过程", "固废焚烧", "污水处理", "土地利用转变"]
ITEM_CN = {
    "化石燃料": "化石燃料燃烧", "生物质燃料": "生物质燃烧", "原料开采逃逸": "原料开采逃逸",
    "油气系统逃逸": "油气系统逃逸", "电力间接": "电力调入调出间接", "生产过程": "生产过程",
    "固废焚烧": "固废焚烧", "污水处理": "污水处理", "土地利用转变": "土地利用转变",
}
R = {}
SEED = 42


# ---------------------------------------------------------------------------
def load_and_clean():
    banner("1. 数据加载与清洗")
    df = pd.read_csv(DATA, parse_dates=["会计期间"])
    n0, f0 = len(df), df["股票代码"].nunique()
    df = df[df["碳排放总量"] > 0].copy()
    cnt = df.groupby("股票代码").size()
    keep = cnt[cnt >= 20].index
    df = df[df["股票代码"].isin(keep)].copy()
    zero_ratio = (df[ITEMS] == 0).mean().round(3)
    info = {"原始行数": n0, "原始企业数": f0, "清洗后行数": len(df),
            "清洗后企业数": int(df["股票代码"].nunique()),
            "年份范围": f"{df['年份'].min()}-{df['年份'].max()}",
            "分项为零比例": {ITEM_CN[k]: float(v) for k, v in zero_ratio.items()}}
    print(info)
    return df, info


def build_panel(df: pd.DataFrame):
    """构造第 t 季度特征 -> 第 t+1 季度排放总量（万吨）的预测样本。"""
    df = df.sort_values(["股票代码", "会计期间"]).copy()
    g = df.groupby("股票代码", sort=False)

    for c in ITEMS:
        df[f"log_{c}"] = np.log1p(df[c] / 1e4)              # 吨 -> 万吨 后取对数
        df[f"share_{c}"] = df[c] / (df[ITEMS].sum(axis=1) + 1e-9)

    df["log_total"] = np.log1p(df["碳排放总量"])
    df["qoq"] = df["log_total"] - g["log_total"].shift(1)
    df["yoy"] = df["log_total"] - g["log_total"].shift(4)
    df["roll4"] = g["log_total"].transform(lambda s: s.rolling(4, min_periods=2).mean())
    df["firm_hist_mean"] = g["log_total"].transform(lambda s: s.expanding().mean())
    df["quarter"] = df["季度"]
    df["t_trend"] = df["年份"] + (df["季度"] - 1) / 4.0

    df["y_next"] = g["log_total"].shift(-1)
    df["y_next_raw"] = g["碳排放总量"].shift(-1)

    df = df.dropna(subset=["y_next", "qoq", "yoy", "roll4"]).reset_index(drop=True)
    return df


def make_matrix(df: pd.DataFrame, top_ind: list[str]):
    feats = [f"log_{c}" for c in ITEMS] + [f"share_{c}" for c in ITEMS] + \
            ["log_total", "qoq", "yoy", "roll4", "firm_hist_mean", "t_trend"]
    X = df[feats].copy()
    for q in (2, 3, 4):
        X[f"q{q}"] = (df["quarter"] == q).astype(int)
    for ind in top_ind:
        X[f"ind_{ind}"] = (df["行业"] == ind).astype(int)
    return X, df["y_next"].values, df["y_next_raw"].values


# ---------------------------------------------------------------------------
def evaluate(name, y_true_log, y_pred_log, out: dict):
    yt, yp = np.expm1(y_true_log), np.expm1(np.clip(y_pred_log, 0, 12))
    out[name] = {
        "R2_log": round(float(r2_score(y_true_log, y_pred_log)), 4),
        "MSE_log": round(float(mean_squared_error(y_true_log, y_pred_log)), 4),
        "MAE_log": round(float(mean_absolute_error(y_true_log, y_pred_log)), 4),
        "R2": round(float(r2_score(yt, yp)), 4),
        "MSE": round(float(mean_squared_error(yt, yp)), 2),
        "MAE": round(float(mean_absolute_error(yt, yp)), 2),
    }
    return out[name]


def main():
    t0 = time.time()
    prepare_carbon()
    df, info = load_and_clean()
    R["data"] = info

    banner("2. 描述统计与相关性分析")
    desc = df[ITEMS + ["碳排放总量"]].describe().T
    desc.columns = ["样本数", "均值", "标准差", "最小值", "25%", "中位数", "75%", "最大值"]
    desc.to_csv(OUT / "表1_描述统计.csv", encoding="utf-8-sig")
    R["desc"] = desc.round(3).to_dict(orient="index")

    corr_cols = ITEMS + ["碳排放总量"]
    corr = df[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(7.6, 6.2))
    im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    labels = [ITEM_CN.get(c, c) for c in corr_cols]
    ax.set_xticks(range(len(corr_cols))), ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(corr_cols))), ax.set_yticklabels(labels, fontsize=8)
    for i in range(len(corr_cols)):
        for j in range(len(corr_cols)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=6.5,
                    color="w" if abs(corr.iloc[i, j]) > 0.6 else "k")
    ax.set_title("各分项排放与排放总量的 Pearson 相关系数")
    fig.colorbar(im, ax=ax, shrink=0.8)
    savefig(fig, OUT / "图1_相关性热力图.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].hist(df["碳排放总量"], bins=80, color="#4C72B0")
    axes[0].set_title("碳排放总量分布（原始，右偏严重）")
    axes[0].set_xlabel("万吨"), axes[0].set_ylabel("频数")
    axes[1].hist(np.log1p(df["碳排放总量"]), bins=80, color="#DD8452")
    axes[1].set_title("log(1+碳排放总量) 分布")
    axes[1].set_xlabel("log 值"), axes[1].set_ylabel("频数")
    fig.tight_layout()
    savefig(fig, OUT / "图2_目标分布.png")

    # 分项占比
    share_mean = df[ITEMS].div(df[ITEMS].sum(axis=1), axis=0).mean()
    share_mean.index = [ITEM_CN[i] for i in ITEMS]
    share_mean = share_mean.sort_values()
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.barh(share_mean.index, share_mean.values * 100, color="#55A868")
    for y, v in enumerate(share_mean.values * 100):
        ax.text(v + 0.3, y, f"{v:.1f}%", va="center", fontsize=8)
    ax.set_xlabel("平均占比（%）")
    ax.set_title("九类排放源在企业碳排放总量中的平均占比")
    savefig(fig, OUT / "图3_排放源占比.png")

    df = build_panel(df)
    print("建模样本数:", len(df))

    banner("3. 标准化、划分训练/测试集")
    ind_freq = df["行业"].value_counts()
    top_ind = list(ind_freq.head(12).index)
    X, y, y_raw = make_matrix(df, top_ind)
    years = df["年份"].values
    tr = years <= 2019
    te = years >= 2020
    print("训练 %d / 测试 %d" % (tr.sum(), te.sum()))
    R["split"] = {"train": int(tr.sum()), "test": int(te.sum()),
                  "train_range": "≤2019", "test_range": "2020-2022Q1",
                  "n_features_raw": int(X.shape[1]), "top_industries": top_ind}

    scaler = StandardScaler().fit(X[tr])
    Xs = scaler.transform(X)

    # ------------------------------------------------------------------
    banner("4. 特征筛选")
    corr_target = pd.Series({c: np.corrcoef(X[c][tr], y[tr])[0, 1] for c in X.columns})
    corr_pick = corr_target[corr_target.abs() >= 0.10]

    lasso = LassoCV(cv=5, random_state=SEED, max_iter=20000,
                    alphas=np.logspace(-5, 0, 60)).fit(Xs[tr], y[tr])
    lasso_coef = pd.Series(lasso.coef_, index=X.columns)
    lasso_pick = lasso_coef[lasso_coef.abs() > 1e-6]

    rf_sel = RandomForestRegressor(n_estimators=100, max_depth=12, min_samples_leaf=20,
                                   max_features=0.5, n_jobs=N_JOBS, random_state=SEED).fit(Xs[tr], y[tr])
    rf_imp = pd.Series(rf_sel.feature_importances_, index=X.columns).sort_values(ascending=False)
    rf_pick = rf_imp.head(15)

    union = sorted(set(lasso_pick.index) | set(rf_pick.index) | set(corr_pick.index))
    final = []
    for c in sorted(union, key=lambda c: -rf_imp[c]):
        if all(abs(np.corrcoef(X[c], X[k])[0, 1]) < 0.95 for k in final):
            final.append(c)
    print(f"相关系数法 {len(corr_pick)} 个 / Lasso {len(lasso_pick)} 个 / RF top15 -> 并集 {len(union)} 个 -> 去共线后 {len(final)} 个")
    R["select"] = {
        "corr_pick": list(corr_pick.sort_values(key=abs, ascending=False).index),
        "lasso_alpha": round(float(lasso.alpha_), 4),
        "lasso_pick": list(lasso_pick.index),
        "rf_top": [{"feature": k, "importance": round(float(v), 4)} for k, v in rf_pick.items()],
        "final": final,
        "dropped": [c for c in X.columns if c not in final],
    }

    fig, ax = plt.subplots(figsize=(7.6, 5.4))
    top20 = rf_imp.head(20).iloc[::-1]
    ax.barh(top20.index, top20.values, color="#4C72B0")
    ax.set_xlabel("随机森林特征重要性（不纯度下降）")
    ax.set_title("特征重要性排序（Top 20）")
    savefig(fig, OUT / "图4_特征重要性.png")

    # ------------------------------------------------------------------
    banner("5. 多模型训练与对比")
    models = {
        "线性回归": LinearRegression(),
        "随机森林": RandomForestRegressor(n_estimators=150, max_depth=14, min_samples_leaf=10,
                                       max_features=0.5, n_jobs=N_JOBS, random_state=SEED),
        "XGBoost": XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.08,
                                subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
                                n_jobs=N_JOBS, random_state=SEED, tree_method="hist"),
        "BP神经网络": MLPRegressor(hidden_layer_sizes=(64, 32), activation="relu", solver="adam",
                               alpha=1e-3, learning_rate_init=5e-4, batch_size=512,
                               max_iter=100, early_stopping=True, n_iter_no_change=8,
                               random_state=SEED),
    }

    idx_final = [X.columns.get_loc(c) for c in final]
    metrics = {"筛选后特征": {}}
    preds = {}
    for name, model in models.items():
        key = f"{name}|筛选后特征"
        m = model
        m.fit(Xs[np.ix_(tr, idx_final)], y[tr])
        ptr = m.predict(Xs[np.ix_(tr, idx_final)])
        pt = m.predict(Xs[np.ix_(te, idx_final)])
        evaluate(key + "|train", y[tr], ptr, metrics["筛选后特征"])
        evaluate(key + "|test", y[te], pt, metrics["筛选后特征"])
        preds[key] = pt
        print(f"{name:8s} train R2={metrics['筛选后特征'][key + '|train']['R2_log']:.4f}  "
              f"test R2={metrics['筛选后特征'][key + '|test']['R2_log']:.4f}  "
              f"test MAE={metrics['筛选后特征'][key + '|test']['MAE']:.1f} 万吨", flush=True)
    R["metrics"] = metrics

    rows = [(k, v) for k, v in metrics["筛选后特征"].items() if k.endswith("|test")]
    names = [k.split("|")[0] for k, _ in rows]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].bar(names, [v["R2_log"] for _, v in rows], color="#4C72B0")
    axes[0].set_title("测试集 R²（log 尺度）"), axes[0].set_ylim(0, 1)
    for i, (_, v) in enumerate(rows):
        axes[0].text(i, v["R2_log"] + 0.02, f"{v['R2_log']:.3f}", ha="center", fontsize=8)
    axes[1].bar(names, [v["MAE"] for _, v in rows], color="#DD8452")
    axes[1].set_title("测试集 MAE（万吨）")
    for i, (_, v) in enumerate(rows):
        axes[1].text(i, v["MAE"], f"{v['MAE']:.0f}", ha="center", va="bottom", fontsize=8)
    fig.tight_layout()
    savefig(fig, OUT / "图5_模型对比.png")

    pd.DataFrame(metrics["筛选后特征"]).T.to_csv(OUT / "表2_模型指标.csv", encoding="utf-8-sig")

    best_full = max([k for k, _ in rows], key=lambda k: metrics["筛选后特征"][k]["R2_log"])
    best_name = best_full.split("|")[0]
    best_pred_key = best_full.replace("|test", "")
    R["best_model"] = {"name": best_name, "key": best_full,
                       "test": metrics["筛选后特征"][best_full]}

    yt, yp = np.expm1(y[te]), np.expm1(np.clip(preds[best_pred_key], 0, 12))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].scatter(yt, yp, s=6, alpha=0.25, color="#4C72B0")
    lim = [0, np.percentile(yt, 99.5)]
    axes[0].plot(lim, lim, "r--", lw=1)
    axes[0].set_xlim(lim), axes[0].set_ylim(lim)
    axes[0].set_xlabel("实际值（万吨）"), axes[0].set_ylabel("预测值（万吨）")
    axes[0].set_title(f"{best_name}：预测 vs 实际（2020 年后测试集）")
    axes[0].text(0.05, 0.9, f"R2={metrics['筛选后特征'][best_full]['R2_log']:.3f}",
                 transform=axes[0].transAxes, fontsize=9)
    resid = yp - yt
    axes[1].hist(np.clip(resid, -np.percentile(np.abs(resid), 99), np.percentile(np.abs(resid), 99)),
                 bins=60, color="#55A868")
    axes[1].set_title("残差分布（万吨）"), axes[1].set_xlabel("预测值-实际值"), axes[1].set_ylabel("频数")
    fig.tight_layout()
    savefig(fig, OUT / "图6_预测效果.png")

    # 同季度拟合（上界参照）
    banner("6. 同季度拟合（恒等式参照）")
    base = LinearRegression().fit(Xs[tr], np.log1p(df.loc[tr, "碳排放总量"]))
    p_in = base.predict(Xs[te])
    R["same_quarter_r2"] = round(float(r2_score(df.loc[te, "碳排放总量"], np.expm1(np.clip(p_in, 0, 12)))), 4)
    print("同季度回归 R2 =", R["same_quarter_r2"])

    # 典型企业时序
    banner("7. 典型企业预测曲线")
    te_df = df[te]
    big = te_df.groupby("股票代码")["碳排放总量"].mean().sort_values(ascending=False).index[:3]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for f in big:
        sub = df[(df["股票代码"] == f) & (df["年份"] >= 2018)].sort_values("会计期间")
        ax.plot(sub["会计期间"], sub["碳排放总量"], "o-", ms=3, lw=1.2, label=f"企业 {int(f)}")
    ax.set_ylabel("碳排放总量（万吨）"), ax.set_xlabel("季度")
    ax.set_title("样本企业季度碳排放走势（取测试期排放量最大的 3 家）")
    ax.legend(fontsize=8)
    savefig(fig, OUT / "图7_企业时序.png")

    # 未来一季度预测
    banner("8. 未来季度预测（2022Q1 -> 2022Q2）")
    last = df[df["会计期间"] == df["会计期间"].max()].copy()
    Xl, _, _ = make_matrix(last, top_ind)
    model_best = models[best_name]
    model_best.fit(Xs[np.ix_(tr, idx_final)], y[tr])
    pl = model_best.predict(scaler.transform(Xl)[:, idx_final])
    last["预测下季度"] = np.expm1(np.clip(pl, 0, 12))
    total_actual = float(last["碳排放总量"].sum())
    total_pred = float(last["预测下季度"].sum())
    R["future"] = {"base_quarter": str(last["会计期间"].max().date()), "n_firms": int(len(last)),
                   "actual_total": round(total_actual, 1), "pred_total": round(total_pred, 1),
                   "change_ratio": round(total_pred / total_actual - 1, 4),
                   "top_firms": [{"code": int(r["股票代码"]), "actual": round(float(r["碳排放总量"]), 1),
                                  "pred": round(float(r["预测下季度"]), 1)}
                                 for _, r in last.nlargest(5, "碳排放总量").iterrows()]}
    print(R["future"])

    # 行业维度
    ind_mean = df.groupby("行业")["碳排放总量"].mean().sort_values(ascending=False).head(10)
    R["industry"] = [{"industry": k, "mean": round(float(v), 1),
                      "share": round(float(df.loc[df['行业'] == k, '碳排放总量'].sum() /
                                      df['碳排放总量'].sum()), 4)} for k, v in ind_mean.items()]

    dump_json(R, OUT / "results.json")
    banner(f"实验二完成，用时 {time.time() - t0:.1f}s，结果在 {OUT}")


if __name__ == "__main__":
    main()
