"""Generate the deterministic demo dataset used by 数绘 ShuHui.

Run from the repository root:
    python scripts/make_demo_data.py
"""

from __future__ import annotations

import csv
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

SEED = 20251218
N_ORDERS = 960

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "xingye_cafe_2025.csv"

CITIES = {
    "上海": {"store": "安福路店", "weight": 24},
    "杭州": {"store": "西湖店", "weight": 17},
    "成都": {"store": "太古里店", "weight": 16},
    "深圳": {"store": "南山店", "weight": 15},
    "北京": {"store": "三里屯店", "weight": 15},
    "苏州": {"store": "平江路店", "weight": 13},
}

CATEGORIES = {
    "咖啡豆": {
        "weight": 28,
        "products": [
            ("埃塞俄比亚耶加雪菲 250g", 128),
            ("哥伦比亚慧兰 250g", 108),
            ("云南日晒小粒 200g", 88),
        ],
    },
    "挂耳咖啡": {
        "weight": 25,
        "products": [
            ("花香挂耳礼盒", 79),
            ("深烘挂耳 10 包", 49),
            ("浅烘挂耳 10 包", 52),
        ],
    },
    "冷萃液": {
        "weight": 18,
        "products": [
            ("冷萃浓缩液 6 瓶", 99),
            ("柚子冷萃液 4 瓶", 68),
            ("榛果冷萃液 4 瓶", 72),
        ],
    },
    "咖啡器具": {
        "weight": 15,
        "products": [
            ("树脂手冲滤杯", 159),
            ("便携随行杯", 129),
            ("手冲电子秤", 199),
            ("冷萃分享壶", 239),
        ],
    },
    "周边礼盒": {
        "weight": 14,
        "products": [
            ("星野分享礼盒", 299),
            ("城市限定礼盒", 329),
            ("咖啡 × 香氛礼盒", 359),
        ],
    },
}

CHANNELS = [("门店", 48), ("小程序", 33), ("外卖平台", 19)]
MONTH_FACTOR = {
    1: 1.10,
    2: 0.88,
    3: 0.95,
    4: 1.00,
    5: 1.08,
    6: 1.12,
    7: 1.16,
    8: 1.10,
    9: 1.02,
    10: 1.12,
    11: 1.22,
    12: 1.35,
}
WEEKDAY_FACTOR = {0: 0.86, 1: 0.88, 2: 0.90, 3: 0.96, 4: 1.10, 5: 1.26, 6: 1.18}


def weighted_choice(rng: random.Random, pairs: list[tuple[str, int]]) -> str:
    return rng.choices([name for name, _ in pairs], weights=[w for _, w in pairs], k=1)[0]


def build_days() -> list[date]:
    start = date(2025, 1, 1)
    return [start + timedelta(days=i) for i in range(365)]


def choose_date(rng: random.Random, days: list[date]) -> date:
    weights = [MONTH_FACTOR[d.month] * WEEKDAY_FACTOR[d.weekday()] for d in days]
    return rng.choices(days, weights=weights, k=1)[0]


def category_weights(month: int, weekday: int) -> list[tuple[str, int]]:
    cold_boost = 8 if month in (6, 7, 8) else 0
    gift_boost = 10 if month == 12 else (4 if month in (1, 2) else 0)
    weights = {
        "咖啡豆": 28,
        "挂耳咖啡": 25,
        "冷萃液": 18 + cold_boost,
        "咖啡器具": 15,
        "周边礼盒": 14 + gift_boost,
    }
    return [(name, value) for name, value in weights.items()]


def main() -> None:
    rng = random.Random(SEED)
    days = build_days()
    chosen_dates = sorted(choose_date(rng, days) for _ in range(N_ORDERS))

    rows = []
    for index, order_date in enumerate(chosen_dates, start=1):
        city = weighted_choice(rng, [(name, info["weight"]) for name, info in CITIES.items()])
        category = weighted_choice(rng, category_weights(order_date.month, order_date.weekday()))
        product, price = rng.choice(CATEGORIES[category]["products"])
        channel = weighted_choice(rng, CHANNELS)

        if category in ("咖啡器具", "周边礼盒"):
            quantity = 1 if rng.random() < 0.88 else 2
        else:
            quantity = rng.choices([1, 2, 3, 4], weights=[66, 24, 8, 2], k=1)[0]

        if channel == "门店":
            discount = rng.uniform(0.95, 1.0)
        else:
            discount = rng.uniform(0.86, 1.0)
        if order_date.month == 12:
            discount = min(discount, rng.uniform(0.88, 0.97))
        if category == "周边礼盒" and order_date.month == 12:
            discount = min(discount, 0.92)

        amount = round(price * quantity * discount, 2)
        member = "是" if rng.random() < 0.58 else "否"

        rating: str | float
        if rng.random() < 0.035:
            rating = ""
        else:
            channel_bonus = {"门店": 0.1, "小程序": 0.02, "外卖平台": -0.12}[channel]
            category_bonus = {"咖啡器具": 0.12, "周边礼盒": 0.08}.get(category, 0.0)
            rating = round(
                max(3.0, min(5.0, 4.42 + channel_bonus + category_bonus + rng.gauss(0, 0.27))),
                1,
            )

        rows.append(
            {
                "订单编号": f"SH-2025-{index:04d}",
                "订单日期": order_date.isoformat(),
                "城市": city,
                "门店": CITIES[city]["store"],
                "品类": category,
                "商品": product,
                "渠道": channel,
                "数量": quantity,
                "单价": price,
                "销售额": amount,
                "会员": member,
                "评分": rating,
            }
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows):,} rows to {OUTPUT}")
    print("Category mix:", dict(Counter(row["品类"] for row in rows)))


if __name__ == "__main__":
    main()
