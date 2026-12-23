# -*- coding: utf-8 -*-
"""
豆瓣电影/图书 短评采集（Playwright + 持久化登录，好评/差评分开抓，保证正负均衡）

- 短评自带 1~5 星评分，映射成正/负标签：
      4~5 星 -> 正面，1~2 星 -> 负面，3 星（中性）跳过
- 用 percent_type 筛选：h=好评 / l=差评，各抓一批，避免正负失衡
- 登录判定：dbcl2 cookie 存在即已登录；未登录则打开登录页扫码
- 输出：../sentiment-analysis/comments.csv（utf-8-sig，列：评论、星级、标签）

运行：python douban_scraper.py
"""
import csv
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright

# ===================== 配置区（改这里） =====================
USER_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_profile")  # 登录态持久化目录（本地生成，不入库）
KIND = "movie"          # movie=电影 / book=图书
SUBJECT_ID = "1292052"  # 电影《肖申克的救赎》
TARGET_POS = 200        # 目标好评数
TARGET_NEG = 200        # 目标差评数
MAX_PAGES = 40          # 每类最多翻多少页（每页 20 条）
HEADLESS = True         # 已登录后可用无头模式静默抓取；首次登录请改 False
OUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sentiment-analysis", "comments.csv")
LOGIN_URL = "https://accounts.douban.com/passport/login"
LOGIN_TIMEOUT = 300
# ==========================================================


def comments_url(start: int, percent_type: str) -> str:
    if KIND == "book":
        return (f"https://book.douban.com/subject/{SUBJECT_ID}/comments/"
                f"?start={start}&limit=20&status=P&percent_type={percent_type}")
    return (f"https://movie.douban.com/subject/{SUBJECT_ID}/comments"
            f"?start={start}&limit=20&status=P&percent_type={percent_type}")


def is_logged_in(context) -> bool:
    return "dbcl2" in {c["name"] for c in context.cookies()}


def wait_for_login(context) -> bool:
    if is_logged_in(context):
        print("[登录] 已检测到登录状态，直接开始采集。", flush=True)
        return True

    page = context.new_page()
    print("=" * 60, flush=True)
    print("未登录豆瓣，正在打开登录页，请扫码。", flush=True)
    print("用手机豆瓣 App 扫浏览器里的二维码并确认登录。", flush=True)
    print("=" * 60, flush=True)
    try:
        page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=30000)
    except Exception:
        pass

    deadline = time.time() + LOGIN_TIMEOUT
    while time.time() < deadline:
        if is_logged_in(context):
            print("[登录] 成功！", flush=True)
            page.close()
            return True
        time.sleep(3)

    page.close()
    print("[登录] 等待超时，未检测到登录。", flush=True)
    return False


def star_of(item) -> int:
    """从评论项里取星级 1~5；取不到返回 None。"""
    el = item.query_selector(".comment-info span[class^='allstar']")
    if not el:
        return None
    cls = el.get_attribute("class") or ""
    m = re.search(r"allstar(\d+)", cls)
    return int(m.group(1)) // 10 if m else None


def crawl_side(page, percent_type: str, target: int) -> dict:
    """采集某一侧（h 好评 / l 差评），返回 {文本: (星级, 标签)}。"""
    side = "好评" if percent_type == "h" else "差评"
    collected = {}
    for page_idx in range(MAX_PAGES):
        start = page_idx * 20
        url = comments_url(start, percent_type)

        for _ in range(3):  # PoW 挑战浏览器会自动求解并重载，这里重试兜底
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass
            try:
                page.wait_for_selector(".comment-item", timeout=15000)
                break
            except Exception:
                time.sleep(2)

        items = page.query_selector_all(".comment-item")
        if not items:
            print(f"[{side}] 第 {page_idx + 1} 页（start={start}）无短评，已翻完。", flush=True)
            break

        for it in items:
            star = star_of(it)
            if star is None or star == 3:
                continue
            short = it.query_selector(".short")
            text = short.inner_text().strip() if short else ""
            if not text:
                continue
            label = "正面" if star >= 4 else "负面"
            if text not in collected:
                collected[text] = (star, label)

        print(f"[{side}] 第 {page_idx + 1} 页（start={start}）累计 {len(collected)} 条", flush=True)
        if len(collected) >= target:
            break
        time.sleep(1.2)
    return collected


def save(rows: dict):
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["评论", "星级", "标签"])
        for text, (star, label) in rows.items():
            w.writerow([text, star, label])
    print(f"[保存] 已写入 {OUT_CSV}（{len(rows)} 条）", flush=True)


def main():
    if not os.path.isdir(USER_DATA_DIR):
        os.makedirs(USER_DATA_DIR)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            USER_DATA_DIR,
            headless=HEADLESS,
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"],
        )
        if not wait_for_login(context):
            context.close()
            print("未登录，退出。", flush=True)
            sys.exit(1)

        page = context.new_page()
        pos = crawl_side(page, "h", TARGET_POS)
        neg = crawl_side(page, "l", TARGET_NEG)
        page.close()
        context.close()

    rows = {**pos, **neg}
    if not rows:
        print("未采集到任何短评，请检查 SUBJECT_ID / KIND 是否正确。", flush=True)
        sys.exit(1)

    save(rows)
    p_cnt = sum(1 for v in rows.values() if v[1] == "正面")
    n_cnt = len(rows) - p_cnt
    print(f"完成：共 {len(rows)} 条，正面 {p_cnt} 条 / 负面 {n_cnt} 条。", flush=True)


if __name__ == "__main__":
    main()
