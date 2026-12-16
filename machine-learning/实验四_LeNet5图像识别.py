"""实验四  基于卷积神经网络的图像识别（LeNet-5 + FashionMNIST）

单文件版：本文件包含该实验所需的全部代码与环境配置，不依赖同目录下的其他 .py 文件，
直接运行即可复现实验报告中的图表与指标。

运行： python 实验四_LeNet5图像识别.py
输出： output/exp4/  下的图片（png）、表格（csv）与指标（results.json）

数据准备：FashionMNIST 由 torchvision 首次运行时自动下载到 data/raw/fashion/；需已安装 torch/torchvision。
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

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for _cand in (ROOT / "vendor" / "dl", ROOT.parent / "vendor" / "dl"):   # 本地解压的 torch / torchvision
    if _cand.exists():
        sys.path.insert(0, str(_cand))
        break

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
import torchvision
import torchvision.transforms as transforms
import matplotlib.pyplot as plt


OUT = outdir("exp4")
DATA_ROOT = ROOT / "data" / "raw" / "fashion"
R = {}
SEED = 42

CLASSES = ["T-shirt/Top 上衣", "Trouser 裤子", "Pullover 套衫", "Dress 连衣裙", "Coat 外套",
           "Sandal 凉鞋", "Shirt 衬衫", "Sneaker 运动鞋", "Bag 包", "Ankle boot 短靴"]
CLASSES_EN = ["T-shirt/top", "Trouser", "Pullover", "Dress", "Coat", "Sandal", "Shirt", "Sneaker", "Bag", "Ankle boot"]


# ---------------------------------------------------------------------------
class LeNet5(nn.Module):
    """经典 LeNet-5（输入 1×28×28，输出 10 类 logits）。"""

    def __init__(self, num_classes: int = 10):
        super().__init__()
        self.conv1 = nn.Conv2d(1, 6, kernel_size=5)        # 28x28 -> 24x24
        self.pool1 = nn.AvgPool2d(2, 2)                    # 24x24 -> 12x12
        self.conv2 = nn.Conv2d(6, 16, kernel_size=5)       # 12x12 -> 8x8
        self.pool2 = nn.AvgPool2d(2, 2)                    # 8x8 -> 4x4
        self.fc1 = nn.Linear(16 * 4 * 4, 120)
        self.fc2 = nn.Linear(120, 84)
        self.fc3 = nn.Linear(84, num_classes)

    def forward(self, x):
        x = torch.relu(self.conv1(x))
        x = self.pool1(x)
        x = torch.relu(self.conv2(x))
        x = self.pool2(x)
        x = x.flatten(1)
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        return self.fc3(x)


def build_loaders(batch_size: int, workers: int = 0):
    tf = transforms.Compose([transforms.ToTensor(),
                             transforms.Normalize((0.2860,), (0.3530,))])
    # 官方 S3 镜像可能受限，失败时回退到 GitHub 源
    torchvision.datasets.FashionMNIST.mirrors = [
        "https://ossci-datasets.s3.amazonaws.com/fashion-mnist/",
        "http://fashion-mnist.s3-website.eu-central-1.amazonaws.com/",
    ]
    train_set = torchvision.datasets.FashionMNIST(DATA_ROOT, train=True, download=True, transform=tf)
    test_set = torchvision.datasets.FashionMNIST(DATA_ROOT, train=False, download=True, transform=tf)
    train_loader = DataLoader(train_set, batch_size=batch_size, shuffle=True, num_workers=workers)
    test_loader = DataLoader(test_set, batch_size=512, shuffle=False, num_workers=workers)
    return train_set, test_set, train_loader, test_loader


def evaluate(model, loader, device):
    model.eval()
    correct, total, loss_sum = 0, 0, 0.0
    crit = nn.CrossEntropyLoss(reduction="sum")
    all_pred, all_true = [], []
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            out = model(x)
            loss_sum += crit(out, y).item()
            pred = out.argmax(1)
            correct += (pred == y).sum().item()
            total += y.size(0)
            all_pred.append(pred.cpu().numpy())
            all_true.append(y.cpu().numpy())
    return correct / total, loss_sum / total, np.concatenate(all_pred), np.concatenate(all_true)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--lr", type=float, default=0.01)
    ap.add_argument("--momentum", type=float, default=0.9)
    ap.add_argument("--workers", type=int, default=0)
    args = ap.parse_args()

    torch.manual_seed(SEED)
    np.random.seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device, " torch:", torch.__version__)

    banner("1. 数据加载与预处理")
    train_set, test_set, train_loader, test_loader = build_loaders(args.batch_size, args.workers)
    print(f"训练集 {len(train_set)} 张，测试集 {len(test_set)} 张，图像尺寸 {train_set[0][0].shape}，类别数 10")
    R["data"] = {"train": len(train_set), "test": len(test_set), "shape": [1, 28, 28],
                 "classes": CLASSES_EN, "normalize": {"mean": 0.2860, "std": 0.3530},
                 "batch_size": args.batch_size}

    # 样本展示
    fig, axes = plt.subplots(2, 5, figsize=(9, 4))
    for i, ax in enumerate(axes.ravel()):
        idx = np.where(np.array(train_set.targets) == i)[0][0]
        img, lab = train_set[idx]
        ax.imshow(img.squeeze(), cmap="gray")
        ax.set_title(CLASSES[i], fontsize=8)
        ax.axis("off")
    fig.suptitle("FashionMNIST 每类样本示例")
    fig.tight_layout()
    savefig(fig, OUT / "fig1_samples.png")

    banner("2. 搭建 LeNet-5")
    model = LeNet5().to(device)
    total_params = sum(p.numel() for p in model.parameters())
    print(model)
    print("参数量:", total_params)
    R["model"] = {"name": "LeNet5", "params": int(total_params),
                  "structure": ["Conv2d(1,6,5)+ReLU", "AvgPool2d(2,2)", "Conv2d(6,16,5)+ReLU",
                                "AvgPool2d(2,2)", "Linear(256,120)+ReLU", "Linear(120,84)+ReLU",
                                "Linear(84,10)"]}

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=args.lr, momentum=args.momentum)
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=4, gamma=0.5)

    banner("3. 训练")
    hist = []
    t_start = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        run_loss, run_correct, seen = 0.0, 0, 0
        t0 = time.time()
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            out = model(x)
            loss = criterion(out, y)
            loss.backward()
            optimizer.step()
            run_loss += loss.item() * y.size(0)
            run_correct += (out.argmax(1) == y).sum().item()
            seen += y.size(0)
        scheduler.step()
        test_acc, test_loss, _, _ = evaluate(model, test_loader, device)
        rec = {"epoch": epoch, "train_loss": round(run_loss / seen, 5),
               "train_acc": round(run_correct / seen, 5),
               "test_loss": round(test_loss, 5), "test_acc": round(test_acc, 5),
               "lr": round(optimizer.param_groups[0]["lr"], 6), "seconds": round(time.time() - t0, 1)}
        hist.append(rec)
        print(f"Epoch {epoch:2d}/{args.epochs}  loss={rec['train_loss']:.4f}  "
              f"train_acc={rec['train_acc']:.4f}  test_acc={rec['test_acc']:.4f}  ({rec['seconds']}s)", flush=True)
    R["history"] = hist
    R["train_seconds"] = round(time.time() - t_start, 1)

    # 曲线
    ep = [h["epoch"] for h in hist]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    axes[0].plot(ep, [h["train_loss"] for h in hist], "o-", label="训练损失")
    axes[0].plot(ep, [h["test_loss"] for h in hist], "s--", label="测试损失")
    axes[0].set_xlabel("Epoch"), axes[0].set_ylabel("交叉熵损失")
    axes[0].set_title("损失曲线"), axes[0].legend()
    axes[1].plot(ep, [h["train_acc"] for h in hist], "o-", label="训练准确率")
    axes[1].plot(ep, [h["test_acc"] for h in hist], "s--", label="测试准确率")
    axes[1].set_xlabel("Epoch"), axes[1].set_ylabel("准确率")
    axes[1].set_title("准确率曲线"), axes[1].legend()
    fig.tight_layout()
    savefig(fig, OUT / "fig2_curves.png")

    banner("4. 测试集评估")
    test_acc, test_loss, pred, true = evaluate(model, test_loader, device)
    print(f"最终测试准确率 {test_acc:.4f}，测试损失 {test_loss:.4f}")
    R["final"] = {"test_acc": round(float(test_acc), 4), "test_loss": round(float(test_loss), 4),
                  "last_train_acc": hist[-1]["train_acc"]}

    from sklearn.metrics import confusion_matrix, classification_report
    cm = confusion_matrix(true, pred)
    report = classification_report(true, pred, target_names=CLASSES_EN, digits=4, output_dict=True)
    R["per_class"] = {k: {"precision": round(v["precision"], 4), "recall": round(v["recall"], 4),
                          "f1": round(v["f1-score"], 4)} for k, v in report.items() if k in CLASSES_EN}
    R["confusion"] = cm.tolist()

    fig, ax = plt.subplots(figsize=(6.8, 6))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(10)), ax.set_xticklabels(CLASSES_EN, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(10)), ax.set_yticklabels(CLASSES_EN, fontsize=8)
    ax.set_xlabel("预测类别"), ax.set_ylabel("真实类别")
    ax.set_title(f"LeNet-5 在 FashionMNIST 测试集上的混淆矩阵（准确率 {test_acc:.2%}）")
    for i in range(10):
        for j in range(10):
            if cm[i, j]:
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=6.5,
                        color="w" if cm[i, j] > cm.max() * 0.5 else "k")
    fig.colorbar(im, ax=ax, shrink=0.8)
    savefig(fig, OUT / "fig3_confusion.png")

    # 错误样本
    wrong = np.where(pred != true)[0][:10]
    fig, axes = plt.subplots(2, 5, figsize=(10, 4.2))
    for ax, idx in zip(axes.ravel(), wrong):
        img, _ = test_set[idx]
        ax.imshow(img.squeeze(), cmap="gray")
        ax.set_title(f"真:{CLASSES_EN[true[idx]]}\n预:{CLASSES_EN[pred[idx]]}", fontsize=7)
        ax.axis("off")
    fig.suptitle("部分错分样本")
    fig.tight_layout()
    savefig(fig, OUT / "fig4_misclassified.png")

    torch.save(model.state_dict(), OUT / "lenet5_fashionmnist.pth")
    dump_json(R, OUT / "results.json")
    banner(f"实验四完成，最终测试准确率 {test_acc:.4f}，结果在 {OUT}")


if __name__ == "__main__":
    main()
