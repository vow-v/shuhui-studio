from __future__ import annotations

import csv
import hashlib
import html
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEMO_SOURCE = "体验示例数据"
UPLOAD_SOURCE = "上传我的 CSV"
COUNT = "__shuhui_row_count__"
MISSING_GROUP = "__shuhui_missing_group__"
MAX_FILE_MB = 30
MAX_ROWS = 200_000

DEMO_PATH = Path(__file__).resolve().parent / "data" / "xingye_cafe_2025.csv"
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}

FONT = "Aptos, Segoe UI, Microsoft YaHei, PingFang SC, Noto Sans SC, sans-serif"
SERIF = "Georgia, Source Han Serif SC, Noto Serif SC, Songti SC, SimSun, serif"
INK = "#132A3A"
MUTED = "#6B7A83"
TEAL = "#0F766E"
ORANGE = "#E76F51"
PALETTE = [
    "#0F766E",
    "#E76F51",
    "#264653",
    "#E9C46A",
    "#2A9D8F",
    "#D65A7A",
    "#6D597A",
    "#8AB17D",
]

MEASURE_HINTS = [
    "销售额",
    "销售金额",
    "成交额",
    "营收",
    "收入",
    "gmv",
    "revenue",
    "sales",
    "amount",
    "总价",
    "金额",
    "利润",
    "profit",
    "单价",
    "价格",
    "price",
    "数量",
    "quantity",
    "评分",
    "score",
]
GROUP_HINTS = [
    "品类",
    "类别",
    "分类",
    "category",
    "类型",
    "segment",
    "行业",
    "渠道",
    "channel",
    "城市",
    "地区",
    "region",
    "部门",
    "department",
]
SECONDARY_HINTS = [
    "商品",
    "产品",
    "item",
    "product",
    "名称",
    "name",
    "门店",
    "store",
    "客户",
    "customer",
    "城市",
    "city",
    "渠道",
    "channel",
    "品类",
    "类别",
]
CURRENCY_HINTS = [
    "销售额",
    "销售金额",
    "成交额",
    "金额",
    "收入",
    "营收",
    "gmv",
    "revenue",
    "sales",
    "amount",
    "price",
    "价格",
    "单价",
    "成本",
    "cost",
    "利润",
    "profit",
    "费用",
]
DATE_VALUE_RE = re.compile(r"^\s*\d{4}\s*[-/.年]\s*\d{1,2}(?:\s*[-/.月]\s*\d{1,2})?")
YEAR_RE = re.compile(r"(?:19|20)\d{2}")
ID_RE = re.compile(r"(^id$|_id$|编号|序号|单号|订单号|流水号|工号|学号|zip|postal|phone|手机|电话)", re.I)
AGG_OPTIONS = {"求和": "sum", "平均值": "mean", "中位数": "median", "最大值": "max", "最小值": "min"}
GRANULARITY_OPTIONS = {
    "按日": ("D", "日", "%m-%d"),
    "按周": ("W-SUN", "周", "%m-%d"),
    "按月": ("ME", "月", "%Y-%m"),
    "按季度": ("QE", "季度", "%Y-%m"),
}


class DataError(Exception):
    """A user-facing error while reading or preparing a dataset."""


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------

CSS = r"""
:root {
  --ink: #132A3A;
  --muted: #6B7A83;
  --teal: #0F766E;
  --orange: #E76F51;
  --paper: #F6F1E7;
}
html, body, [class*="css"] {
  font-family: Aptos, "Segoe UI", "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
}
.stApp {
  background:
    radial-gradient(1100px 620px at 92% -12%, rgba(231, 111, 81, .16), transparent 58%),
    radial-gradient(900px 620px at -8% 32%, rgba(15, 118, 110, .08), transparent 55%),
    linear-gradient(180deg, #F8F3E9 0%, #F3EDDF 100%);
  color: var(--ink);
}
[data-testid="stHeader"] {
  background: transparent !important;
  backdrop-filter: none !important;
  box-shadow: none !important;
}
[data-testid="stToolbar"] { right: 1rem; }
footer { visibility: hidden; }
.block-container {
  max-width: 1320px;
  padding-top: 4.8rem;
  padding-bottom: 3.4rem;
}
h1, h2, h3, h4 { color: var(--ink); letter-spacing: -.015em; }
p { color: #3E505A; }

/* Sidebar -------------------------------------------------------------- */
section[data-testid="stSidebar"] {
  background:
    radial-gradient(420px 280px at 0% 0%, rgba(231, 111, 81, .13), transparent 70%),
    linear-gradient(180deg, #F2EADA 0%, #ECE2D0 100%);
  border-right: 1px solid rgba(19, 42, 58, .08);
}
section[data-testid="stSidebar"] .block-container {
  padding-top: 1.2rem;
  padding-bottom: 1.2rem;
  max-width: 100%;
}
[data-testid="stSidebar"] label {
  color: #4C5B64;
  font-size: .8rem;
  font-weight: 600;
}
[data-testid="stSidebar"] [data-baseweb="radio"] label {
  font-weight: 600;
  font-size: .86rem;
}
.side-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 2px 22px;
}
.side-mark {
  width: 42px;
  height: 42px;
  border-radius: 13px;
  background: var(--ink);
  color: #FFF8EC;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: Georgia, "Songti SC", SimSun, serif;
  font-size: 1.34rem;
  line-height: 1;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .12), 0 4px 14px rgba(19, 42, 58, .15);
}
.side-brand-copy strong {
  display: block;
  font-size: 1.1rem;
  color: var(--ink);
  line-height: 1.15;
  letter-spacing: .02em;
}
.side-brand-copy small {
  display: block;
  margin-top: 4px;
  font-family: Georgia, serif;
  font-size: .62rem;
  letter-spacing: .19em;
  color: #8A8D86;
}
.side-label {
  font-family: Georgia, "Times New Roman", serif;
  font-size: .64rem;
  letter-spacing: .17em;
  color: #9A8A75;
  font-weight: 700;
  margin: 8px 0 9px;
  text-transform: uppercase;
}
.side-divider {
  height: 1px;
  background: rgba(19, 42, 58, .1);
  margin: 24px 0 20px;
}
.side-note {
  margin-top: 26px;
  padding: 15px 16px;
  border: 1px solid rgba(19, 42, 58, .09);
  border-radius: 15px;
  background: rgba(255, 255, 255, .34);
}
.side-note strong {
  display: block;
  font-size: .78rem;
  color: #334650;
  margin-bottom: 5px;
}
.side-note p {
  margin: 0;
  font-size: .75rem;
  line-height: 1.55;
  color: #748189;
}
.side-footer {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px solid rgba(19, 42, 58, .1);
  font-family: Georgia, serif;
  font-size: .58rem;
  letter-spacing: .16em;
  color: #9C978C;
}
[data-testid="stFileUploaderDropzone"] {
  background: rgba(255, 255, 255, .42);
  border: 1px dashed rgba(19, 42, 58, .27);
  border-radius: 14px;
  padding: 12px;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div { color: #596973; }
[data-testid="stFileUploaderDropzone"] button {
  border-radius: 999px;
  border: 1px solid rgba(19, 42, 58, .15);
  background: rgba(255, 255, 255, .75);
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
  color: #839095;
  font-size: .7rem;
}

/* Buttons -------------------------------------------------------------- */
.stButton > button,
.stDownloadButton > button {
  border-radius: 999px;
  border: 1px solid rgba(19, 42, 58, .15);
  background: rgba(255, 255, 255, .62);
  color: var(--ink);
  font-weight: 600;
  font-size: .82rem;
  padding: .42rem 1.05rem;
  box-shadow: none;
  transition: background .18s ease, border-color .18s ease, transform .18s ease;
}
.stButton > button:hover,
.stDownloadButton > button:hover {
  background: #FFFFFF;
  border-color: rgba(19, 42, 58, .34);
  color: var(--ink);
  transform: translateY(-1px);
}
.stButton > button:focus:not(:active),
.stDownloadButton > button:focus:not(:active) {
  border-color: rgba(19, 42, 58, .34);
  color: var(--ink);
  box-shadow: 0 0 0 3px rgba(15, 118, 110, .1);
}

/* Hero ----------------------------------------------------------------- */
.hero {
  position: relative;
  overflow: hidden;
  border-radius: 28px;
  padding: 38px 42px 36px;
  margin-bottom: 18px;
  color: #F3F7F8;
  background:
    radial-gradient(420px 300px at 92% -12%, rgba(231, 111, 81, .66), transparent 68%),
    linear-gradient(118deg, #0A1E2A 0%, #113442 57%, #0F3C3B 100%);
  box-shadow: 0 26px 60px rgba(12, 34, 48, .18);
}
.hero::before {
  content: "";
  position: absolute;
  width: 340px;
  height: 340px;
  right: -130px;
  top: -210px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, .17);
  box-shadow: 0 0 0 46px rgba(255, 255, 255, .035), 0 0 0 92px rgba(255, 255, 255, .022);
  pointer-events: none;
}
.hero::after {
  content: "";
  position: absolute;
  left: 38%;
  bottom: -170px;
  width: 360px;
  height: 260px;
  border-radius: 50%;
  background: rgba(15, 118, 110, .2);
  filter: blur(28px);
  pointer-events: none;
}
.hero-grid {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 38px;
}
.hero-copy { max-width: 760px; }
.hero-kicker {
  font-family: Georgia, "Times New Roman", serif;
  font-size: .66rem;
  letter-spacing: .22em;
  color: #F6B58F;
  font-weight: 700;
}
.hero-title {
  font-family: Georgia, "Source Han Serif SC", "Noto Serif SC", "Songti SC", "SimSun", serif;
  font-size: clamp(2.35rem, 4.3vw, 4.15rem);
  line-height: 1.06;
  letter-spacing: -.025em;
  font-weight: 700;
  margin: 15px 0 17px;
  color: #FFFFFF;
}
.hero-title em {
  font-style: normal;
  color: #FFB48A;
}
.hero-text {
  max-width: 620px;
  margin: 0;
  font-size: .97rem;
  line-height: 1.72;
  color: rgba(222, 234, 239, .81);
}
.hero-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 22px;
}
.hero-tags span {
  display: inline-flex;
  align-items: center;
  padding: 6px 11px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, .15);
  background: rgba(255, 255, 255, .06);
  color: rgba(239, 246, 248, .86);
  font-size: .72rem;
  letter-spacing: .01em;
}
.hero-art {
  flex: 0 0 226px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, .14);
  background: rgba(255, 255, 255, .06);
  backdrop-filter: blur(9px);
}
.art-step {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 11px;
  border-radius: 12px;
  color: rgba(235, 243, 246, .69);
  font-size: .77rem;
  background: rgba(255, 255, 255, .035);
}
.art-step.active {
  color: #FFFFFF;
  background: rgba(255, 180, 138, .15);
  border: 1px solid rgba(255, 180, 138, .26);
}
.art-num {
  font-family: Georgia, serif;
  font-size: .63rem;
  letter-spacing: .1em;
  color: #F6B58F;
}

/* Source bar ----------------------------------------------------------- */
.source-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  width: fit-content;
  max-width: 100%;
  padding: 9px 15px;
  margin-bottom: 20px;
  border-radius: 999px;
  border: 1px solid rgba(19, 42, 58, .08);
  background: rgba(255, 255, 255, .45);
  color: #65747D;
  font-size: .79rem;
  line-height: 1.4;
}
.source-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--teal);
  box-shadow: 0 0 0 4px rgba(15, 118, 110, .1);
  margin-right: 2px;
}
.source-bar strong { color: #364A55; font-weight: 600; }
.source-sep { color: #B0B5B3; }
.source-pill {
  padding: 2px 7px;
  border-radius: 999px;
  background: rgba(19, 42, 58, .07);
  color: #5D6C75;
  font-size: .69rem;
  white-space: nowrap;
}
.source-pill.accent {
  background: rgba(231, 111, 81, .12);
  color: #A45135;
}

/* KPI cards ----------------------------------------------------------- */
.kpi-caption {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 14px;
  margin: 2px 3px 11px;
}
.kpi-caption .eyebrow {
  font-family: Georgia, serif;
  font-size: .63rem;
  letter-spacing: .18em;
  font-weight: 700;
  color: #A2684F;
}
.kpi-caption .hint { font-size: .71rem; color: #8A969C; }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 13px;
  margin-bottom: 23px;
}
.kpi-card {
  min-width: 0;
  padding: 17px 19px 16px;
  border-radius: 18px;
  border: 1px solid rgba(19, 42, 58, .08);
  background: rgba(255, 255, 255, .66);
  box-shadow: 0 8px 26px rgba(30, 50, 60, .04);
  transition: transform .18s ease, box-shadow .18s ease;
}
.kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 15px 34px rgba(30, 50, 60, .08);
}
.kpi-top { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.kpi-label {
  color: #5F6E77;
  font-size: .78rem;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.kpi-index {
  color: #A9A392;
  font-family: Georgia, "Times New Roman", serif;
  font-size: .63rem;
  letter-spacing: .14em;
  flex: 0 0 auto;
}
.kpi-value {
  margin: 10px 0 5px;
  color: var(--ink);
  font-size: clamp(1.55rem, 2vw, 2.1rem);
  font-weight: 700;
  line-height: 1.18;
  letter-spacing: -.035em;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.kpi-sub {
  color: #7A878E;
  font-size: .74rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Tabs ----------------------------------------------------------------- */
.stTabs [role="tablist"] {
  display: flex;
  gap: 5px;
  width: fit-content;
  max-width: 100%;
  padding: 5px;
  margin-bottom: 17px;
  border-radius: 14px;
  background: rgba(19, 42, 58, .065);
  overflow-x: auto;
  scrollbar-width: none;
}
.stTabs [role="tablist"]::-webkit-scrollbar { display: none; }
.stTabs [data-testid="stTab"] {
  height: 39px;
  min-width: 0;
  padding: 0 23px;
  border-radius: 10px;
  background: transparent;
  color: #586770;
  font-size: .86rem;
  font-weight: 600;
  align-items: center;
  justify-content: center;
}
.stTabs [data-testid="stTab"] p {
  margin: 0;
  color: inherit;
  font-size: .86rem;
  font-weight: 600;
  line-height: 1;
}
.stTabs [data-testid="stTab"]:hover { color: var(--ink); background: rgba(255, 255, 255, .4); }
.stTabs [data-testid="stTab"][aria-selected="true"] {
  background: var(--ink) !important;
  color: #FFFFFF !important;
}
.stTabs [data-testid="stTab"][aria-selected="true"] p { color: #FFFFFF !important; }
.stTabs .react-aria-SelectionIndicator,
.stTabs [role="tab"]::after { display: none !important; }

/* Panels & charts ------------------------------------------------------ */
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: rgba(255, 255, 255, .63) !important;
  border: 1px solid rgba(19, 42, 58, .08) !important;
  border-radius: 20px !important;
  box-shadow: 0 10px 30px rgba(30, 50, 60, .04);
  padding: 8px 10px 4px !important;
}
.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 8px 8px 2px;
}
.panel-kicker {
  color: #B56A47;
  font-family: Georgia, "Times New Roman", serif;
  font-size: .62rem;
  font-weight: 700;
  letter-spacing: .18em;
}
.panel-title {
  margin-top: 5px;
  color: var(--ink);
  font-family: Georgia, "Source Han Serif SC", "Noto Serif SC", "Songti SC", "SimSun", serif;
  font-size: 1.2rem;
  font-weight: 700;
  letter-spacing: -.012em;
  line-height: 1.25;
}
.panel-note {
  flex: 0 0 auto;
  padding-top: 5px;
  color: #8C979C;
  font-size: .69rem;
  text-align: right;
  white-space: nowrap;
}
.chart-note {
  margin: 5px 8px 6px;
  padding-top: 10px;
  border-top: 1px solid rgba(19, 42, 58, .07);
  color: #7B878D;
  font-size: .74rem;
  line-height: 1.55;
}
.chart-note strong { color: #4A5C66; font-weight: 600; }

/* Insight card --------------------------------------------------------- */
.insight-card {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 332px;
  padding: 23px 23px 19px;
  border-radius: 20px;
  color: #E9F0F3;
  background:
    radial-gradient(280px 230px at 108% -5%, rgba(231, 111, 81, .45), transparent 64%),
    linear-gradient(135deg, #0C2432 0%, #143C43 100%);
  box-shadow: 0 17px 42px rgba(12, 34, 48, .16);
}
.insight-card .panel-kicker { color: #FFB58E; }
.insight-card h3 {
  margin: 8px 0 17px;
  color: #FFFFFF;
  font-family: Georgia, "Noto Serif SC", "Songti SC", SimSun, serif;
  font-size: 1.36rem;
  line-height: 1.3;
}
.insight-list {
  display: grid;
  gap: 13px;
  margin: 0;
  padding: 0;
  list-style: none;
  counter-reset: insight;
}
.insight-list li {
  display: flex;
  gap: 11px;
  color: #DCE7EB;
  font-size: .85rem;
  line-height: 1.63;
  counter-increment: insight;
}
.insight-list li::before {
  content: counter(insight, decimal-leading-zero);
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 27px;
  height: 27px;
  margin-top: 1px;
  border: 1px solid rgba(255, 180, 138, .32);
  border-radius: 50%;
  color: #FFB58E;
  font-family: Georgia, serif;
  font-size: .61rem;
  letter-spacing: .05em;
}
.insight-foot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: auto;
  padding-top: 16px;
  border-top: 1px solid rgba(255, 255, 255, .12);
  color: rgba(222, 234, 239, .54);
  font-size: .66rem;
  line-height: 1.4;
}

/* Empty states --------------------------------------------------------- */
.empty-card {
  padding: 58px 28px 50px;
  border: 1px dashed rgba(19, 42, 58, .22);
  border-radius: 24px;
  background: rgba(255, 255, 255, .5);
  text-align: center;
}
.empty-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 68px;
  height: 68px;
  margin-bottom: 17px;
  border: 1px solid rgba(19, 42, 58, .14);
  border-radius: 50%;
  color: #A3674D;
  font-family: Georgia, serif;
  font-size: .78rem;
  letter-spacing: .12em;
  background: rgba(255, 255, 255, .55);
}
.empty-card h2 {
  margin: 0 0 9px;
  font-family: Georgia, "Noto Serif SC", "Songti SC", SimSun, serif;
  font-size: 1.6rem;
}
.empty-card p {
  max-width: 470px;
  margin: 0 auto;
  color: #78868E;
  font-size: .88rem;
  line-height: 1.7;
}
.empty-error {
  display: inline-block;
  max-width: 620px;
  margin: 16px auto 0;
  padding: 9px 14px;
  border: 1px solid rgba(190, 70, 45, .18);
  border-radius: 12px;
  background: rgba(231, 111, 81, .09);
  color: #A24E33;
  font-size: .79rem;
  line-height: 1.55;
}

/* Dataframe / misc ----------------------------------------------------- */
[data-testid="stDataFrame"] {
  border: 1px solid rgba(19, 42, 58, .08);
  border-radius: 14px;
  overflow: hidden;
  background: rgba(255, 255, 255, .55);
}
[data-testid="stPlotlyChart"] { border-radius: 12px; overflow: hidden; }
[data-testid="stAlert"] { border-radius: 14px; }
hr { border-color: rgba(19, 42, 58, .1); }

@media (max-width: 1100px) {
  .hero-art { display: none; }
  .hero-copy { max-width: none; }
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 700px) {
  .block-container { padding-left: 1rem; padding-right: 1rem; }
  .hero { padding: 28px 24px 26px; border-radius: 22px; }
  .hero-title { font-size: 2.25rem; }
  .kpi-grid { grid-template-columns: minmax(0, 1fr); }
  .panel-note { display: none; }
  .insight-card { min-height: 0; }
}
"""


def inject_css() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def truncate(value: object, limit: int) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def value_label(value: object) -> str:
    if value is MISSING_GROUP:
        return "未填写"
    try:
        if pd.isna(value):
            return "未填写"
    except (TypeError, ValueError):
        pass
    return str(value)


def metric_label(metric: str) -> str:
    return "记录数" if metric == COUNT else str(metric)


def is_currency(metric: str) -> bool:
    if metric == COUNT:
        return False
    name = str(metric).lower()
    return any(hint in name for hint in CURRENCY_HINTS)


def fmt_metric(value: float | int | None, metric: str, compact: bool = True) -> str:
    if value is None:
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    if not np.isfinite(number):
        return "—"
    if metric == COUNT:
        return f"{number:,.0f}"
    sign = "-" if number < 0 else ""
    prefix = sign + ("¥" if is_currency(metric) else "")
    number = abs(number)
    if compact:
        if number >= 100_000_000:
            return f"{prefix}{number / 100_000_000:,.2f}亿"
        if number >= 10_000:
            return f"{prefix}{number / 10_000:,.1f}万"
        if number >= 1_000:
            return f"{prefix}{number:,.0f}"
        if number >= 10:
            return f"{prefix}{number:,.1f}"
        return f"{prefix}{number:,.2f}"
    return f"{prefix}{number:,.2f}"


def fmt_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.0f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def metric_rank(name: str, hints: list[str]) -> int:
    lowered = str(name).lower()
    for index, hint in enumerate(hints):
        if hint in lowered:
            return index
    return len(hints)


def clean_filename(name: str) -> str:
    safe = re.sub(r'[\\/:*?"<>|]', "_", Path(name).name)
    return safe[:80] or "dataset.csv"


# ---------------------------------------------------------------------------
# Reading and preparing data
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False)
def parse_csv(raw: bytes) -> pd.DataFrame:
    if len(raw) > MAX_FILE_MB * 1024 * 1024:
        raise DataError(f"文件超过 {MAX_FILE_MB} MB，请先拆分或抽样后再上传。")
    if not raw or not raw.strip():
        raise DataError("这个文件是空的。")

    text: str | None = None
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "big5", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise DataError("无法识别文件编码，请另存为 UTF-8 或 GBK 编码的 CSV。")

    sample_lines = text.splitlines()[:40]
    sample = "\n".join(sample_lines)
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        separator = dialect.delimiter
    except csv.Error:
        separator = ","

    try:
        df = pd.read_csv(io.StringIO(text), sep=separator)
    except pd.errors.ParserError:
        try:
            df = pd.read_csv(io.StringIO(text), sep=None, engine="python")
        except Exception as exc:  # pragma: no cover - defensive, shown to user
            raise DataError("CSV 格式无法解析，请检查分隔符与行结构。") from exc
    except pd.errors.EmptyDataError as exc:
        raise DataError("文件中没有可读取的数据表。") from exc
    except Exception as exc:
        raise DataError(f"读取 CSV 时出错：{exc}") from exc

    if len(df) > MAX_ROWS:
        raise DataError(f"数据超过 {MAX_ROWS:,} 行，请先聚合或抽样后再上传。")
    return df


def _looks_datetime(series: pd.Series) -> pd.Series | None:
    valid = series.dropna().astype(str).str.strip()
    if valid.empty:
        return None
    has_year = valid.str.contains(YEAR_RE, regex=True).mean() >= 0.6
    looks_like = valid.str.match(DATE_VALUE_RE).mean() >= 0.8
    if not (has_year or looks_like):
        return None
    try:
        parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        try:
            parsed = pd.to_datetime(series, errors="coerce")
        except Exception:
            return None
    if not pd.api.types.is_datetime64_any_dtype(parsed):
        return None
    if getattr(parsed.dt, "tz", None) is not None:
        parsed = parsed.dt.tz_localize(None)
    ratio = parsed.notna().sum() / max(1, series.notna().sum())
    return parsed if ratio >= 0.85 else None


@st.cache_data(show_spinner=False)
def prepare_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        raise DataError("文件中没有数据行。")

    df = raw_df.copy()
    df = df.dropna(axis=0, how="all").dropna(axis=1, how="all")
    if df.empty or len(df.columns) == 0:
        raise DataError("清洗空白行列后，没有剩下可分析的数据。")

    used: dict[str, int] = {}
    clean_columns: list[str] = []
    for index, column in enumerate(df.columns):
        base = str(column).strip()
        if not base or base.lower() == "nan":
            base = f"字段 {index + 1}"
        count = used.get(base, 0) + 1
        used[base] = count
        clean_columns.append(base if count == 1 else f"{base}_{count}")
    df.columns = clean_columns

    missing_tokens = {"", "N/A", "NA", "null", "None", "nan", "-", "—"}
    for column in df.columns:
        series = df[column]
        if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            cleaned = series.map(lambda value: value.strip() if isinstance(value, str) else value)
            cleaned = cleaned.replace({token: np.nan for token in missing_tokens})
            df[column] = cleaned

    # Parse date-like text columns first so that e.g. 2025-03-01 never gets
    # mistaken for a number.
    for column in list(df.columns):
        series = df[column]
        if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
            parsed = _looks_datetime(series)
            if parsed is not None:
                df[column] = parsed

    # Convert numeric-looking text columns (including thousands separators and
    # currency symbols) to numbers when the fit is very strong.
    for column in list(df.columns):
        series = df[column]
        if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
            continue
        if ID_RE.search(str(column)):
            continue
        valid = series.dropna()
        if valid.empty:
            continue
        sample = valid.astype(str).head(4000)
        sample_clean = sample.str.replace(r"[,\s¥￥$€£]", "", regex=True)
        sample_numeric = pd.to_numeric(sample_clean, errors="coerce")
        if sample_numeric.notna().mean() < 0.95:
            continue
        full_clean = series.astype(str).str.replace(r"[,\s¥￥$€£]", "", regex=True)
        full_numeric = pd.to_numeric(full_clean, errors="coerce")
        if full_numeric.notna().sum() >= 0.95 * series.notna().sum():
            df[column] = full_numeric

    df = df.dropna(axis=1, how="all").reset_index(drop=True)
    if df.empty or len(df.columns) == 0:
        raise DataError("清洗空白行列后，没有剩下可分析的数据。")
    return df


def pick_default_measure(df: pd.DataFrame, numeric_columns: list[str]) -> str:
    if not numeric_columns:
        return COUNT
    ranked = sorted(
        numeric_columns,
        key=lambda column: (
            metric_rank(column, MEASURE_HINTS),
            -float(pd.to_numeric(df[column], errors="coerce").abs().sum()),
        ),
    )
    return ranked[0]


def pick_group_candidates(df: pd.DataFrame, category_columns: list[str]) -> list[str]:
    candidates = [
        column
        for column in category_columns
        if not ID_RE.search(str(column))
        and 2 <= df[column].nunique(dropna=True) <= 30
        and df[column].isna().mean() < 0.9
    ]
    return sorted(
        candidates,
        key=lambda column: (
            metric_rank(column, GROUP_HINTS),
            abs(df[column].nunique(dropna=True) - 6),
            -df[column].nunique(dropna=True),
            str(column),
        ),
    )


def pick_dimension_candidates(df: pd.DataFrame, category_columns: list[str]) -> list[str]:
    candidates = [
        column
        for column in category_columns
        if not ID_RE.search(str(column))
        and 2 <= df[column].nunique(dropna=True) <= 80
        and df[column].isna().mean() < 0.9
    ]
    return sorted(
        candidates,
        key=lambda column: (
            metric_rank(column, GROUP_HINTS),
            abs(df[column].nunique(dropna=True) - 8),
            -df[column].nunique(dropna=True),
            str(column),
        ),
    )


def pick_secondary(df: pd.DataFrame, category_dimensions: list[str], group_column: str | None) -> str | None:
    candidates = [
        column
        for column in category_dimensions
        if column != group_column
        and not ID_RE.search(str(column))
        and 2 <= df[column].nunique(dropna=True) <= 60
    ]
    if not candidates:
        return None
    return sorted(
        candidates,
        key=lambda column: (
            metric_rank(column, SECONDARY_HINTS),
            abs(df[column].nunique(dropna=True) - 8),
            -df[column].nunique(dropna=True),
            str(column),
        ),
    )[0]


def build_metadata(df: pd.DataFrame, data_id: str, name: str, size: int, tag: str) -> dict:
    numeric_columns = [
        column
        for column in df.columns
        if pd.api.types.is_numeric_dtype(df[column]) and not pd.api.types.is_bool_dtype(df[column])
    ]
    date_columns = [column for column in df.columns if pd.api.types.is_datetime64_any_dtype(df[column])]
    category_columns = [
        column
        for column in df.columns
        if column not in numeric_columns and column not in date_columns
    ]
    measure_candidates = [
        column
        for column in numeric_columns
        if not ID_RE.search(str(column)) and df[column].notna().any()
    ]
    if not measure_candidates:
        measure_candidates = [column for column in numeric_columns if df[column].notna().any()]
    if not measure_candidates:
        measure_candidates = numeric_columns
    group_candidates = pick_group_candidates(df, category_columns)
    category_dimensions = pick_dimension_candidates(df, category_columns)
    default_measure = pick_default_measure(df, measure_candidates)
    default_group = group_candidates[0] if group_candidates else None
    date_columns = sorted(
        date_columns,
        key=lambda column: (metric_rank(column, ["订单日期", "日期", "date", "时间", "time"]), str(column)),
    )
    return {
        "data_id": data_id,
        "name": name,
        "size": size,
        "tag": tag,
        "rows": len(df),
        "cols": len(df.columns),
        "numeric_columns": numeric_columns,
        "measure_candidates": measure_candidates,
        "date_columns": date_columns,
        "category_columns": category_columns,
        "group_candidates": group_candidates,
        "category_dimensions": category_dimensions,
        "default_measure": default_measure,
        "default_group": default_group,
        "date_column": date_columns[0] if date_columns else None,
    }


def load_dataset(source: str, uploaded) -> tuple[pd.DataFrame | None, dict | None, str | None]:
    if source == DEMO_SOURCE:
        try:
            raw = DEMO_PATH.read_bytes()
        except OSError:
            return None, None, "找不到内置示例数据文件，请重新部署应用。"
        tag = "示例数据"
        name = "星野咖啡 · 2025 年销售样例"
        data_id = "demo-xingye-2025"
    else:
        if uploaded is None:
            return None, None, None
        raw = uploaded.getvalue()
        name = clean_filename(getattr(uploaded, "name", "dataset.csv"))
        tag = "本地文件"
        data_id = "upload-" + hashlib.sha1(raw).hexdigest()[:12]

    try:
        prepared = prepare_dataframe(parse_csv(raw))
    except DataError as exc:
        return None, None, str(exc)
    except Exception as exc:
        return None, None, f"读取失败：{exc}"

    return prepared, build_metadata(prepared, data_id, name, len(raw), tag), None


# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------


def group_metric(df: pd.DataFrame, dimension: str, metric: str, agg: str = "sum") -> pd.Series:
    grouped = df.groupby(dimension, dropna=False, observed=True)
    if metric == COUNT:
        series = grouped.size()
    else:
        series = grouped[metric].agg(agg)
    return series.sort_values(ascending=False)


def trend_series(
    df: pd.DataFrame,
    date_column: str,
    metric: str,
    agg: str = "sum",
    granularity: str | None = None,
) -> tuple[pd.Series, str, str]:
    data = df.dropna(subset=[date_column])
    if metric != COUNT:
        data = data.dropna(subset=[metric])
    if data.empty:
        return pd.Series(dtype=float), "日", "%m-%d"

    if granularity and granularity in GRANULARITY_OPTIONS:
        freq, unit, tickformat = GRANULARITY_OPTIONS[granularity]
    else:
        dates = data[date_column]
        span = (dates.max() - dates.min()).days if len(dates) else 0
        if span <= 62:
            freq, unit, tickformat = "D", "日", "%m-%d"
        elif span <= 760:
            freq, unit, tickformat = "ME", "月", "%Y-%m"
        else:
            freq, unit, tickformat = "QE", "季度", "%Y-%m"

    indexed = data.set_index(date_column).sort_index()
    if metric == COUNT:
        series = indexed.resample(freq).size().astype(float)
    else:
        series = indexed[metric].resample(freq).agg(agg)
        if agg == "sum":
            series = series.fillna(0.0)
        else:
            series = series.dropna()
    return series, unit, tickformat


# ---------------------------------------------------------------------------
# Figure builders
# ---------------------------------------------------------------------------


def style_figure(
    fig: go.Figure,
    *,
    height: int = 330,
    metric: str = COUNT,
    margin: dict | None = None,
    showlegend: bool = False,
    legend: dict | None = None,
) -> go.Figure:
    layout = {
        "height": height,
        "margin": margin or {"l": 8, "r": 12, "t": 8, "b": 8},
        "paper_bgcolor": "rgba(255,255,255,0)",
        "plot_bgcolor": "rgba(255,255,255,0)",
        "font": {"family": FONT, "color": "#4C5B64", "size": 12},
        "hovermode": "closest",
        "showlegend": showlegend,
        "dragmode": False,
        "hoverlabel": {
            "bgcolor": INK,
            "bordercolor": "rgba(0,0,0,0)",
            "font": {"family": FONT, "color": "#FFFFFF", "size": 12},
        },
    }
    if legend is not None:
        layout["legend"] = legend
    fig.update_layout(**layout)
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor="rgba(19,42,58,.14)",
        tickfont={"size": 11, "color": "#6A7780"},
        title=None,
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor="rgba(19,42,58,.075)",
        zeroline=False,
        tickfont={"size": 11, "color": "#6A7780"},
        title=None,
        automargin=True,
        tickprefix="¥" if is_currency(metric) else "",
        tickformat=",d" if metric == COUNT else ",.2~f",
    )
    return fig


def trend_figure(
    df: pd.DataFrame,
    date_column: str,
    metric: str,
    agg: str = "sum",
    granularity: str | None = None,
) -> tuple[go.Figure | None, str, pd.Series | None]:
    series, unit, tickformat = trend_series(df, date_column, metric, agg=agg, granularity=granularity)
    if series.empty:
        return None, unit, series
    mode = "lines+markers" if len(series) <= 24 else "lines"
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=series.index,
            y=series.values,
            mode=mode,
            line={"color": TEAL, "width": 3, "shape": "linear"},
            marker={"color": "#FFFFFF", "size": 7, "line": {"color": TEAL, "width": 2}},
            fill="tozeroy",
            fillcolor="rgba(15,118,110,.13)",
            name=metric_label(metric),
            hovertemplate=(
                "%{x|" + tickformat + "}<br>"
                + escape(metric_label(metric))
                + ": " + ("¥" if is_currency(metric) else "")
                + "%{y:,.2f}<extra></extra>"
            ),
        )
    )
    peak_index = series.idxmax()
    figure.add_trace(
        go.Scatter(
            x=[peak_index],
            y=[series.max()],
            mode="markers",
            marker={"color": ORANGE, "size": 9, "line": {"color": "#FFF7ED", "width": 2}},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    style_figure(figure, height=330, metric=metric, margin={"l": 6, "r": 12, "t": 12, "b": 8})
    figure.update_xaxes(tickformat=tickformat)
    figure.update_yaxes(rangemode="tozero")
    return figure, unit, series


def donut_figure(df: pd.DataFrame, dimension: str, metric: str, agg: str = "sum") -> go.Figure | None:
    series = group_metric(df, dimension, metric, agg=agg)
    if series.empty:
        return None
    top = series.head(5)
    names = [value_label(value) for value in top.index]
    values = [float(value) for value in top.values]
    colors = PALETTE[: len(names)]
    if len(series) > 5:
        rest = series.iloc[5:].sum()
        if rest > 0:
            names.append("其他")
            values.append(float(rest))
            colors.append("#AEB9BC")
    labels = [truncate(name, 9) for name in names]
    total = float(series.sum())
    figure = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            customdata=names,
            hole=0.64,
            sort=False,
            direction="clockwise",
            marker={"colors": colors, "line": {"color": "#FBF8F2", "width": 2}},
            textinfo="none",
            hovertemplate=(
                "<b>%{customdata}</b><br>"
                + escape(metric_label(metric))
                + ": " + ("¥" if is_currency(metric) else "")
                + "%{value:,.2f}<br>占比 %{percent}<extra></extra>"
            ),
        )
    )
    figure.add_annotation(
        text=f"<b>{escape(fmt_metric(total, metric))}</b><br><span style='font-size:11px'>合计</span>",
        x=0.5,
        y=0.5,
        showarrow=False,
        font={"family": FONT, "size": 21, "color": INK},
    )
    style_figure(
        figure,
        height=330,
        metric=metric,
        margin={"l": 4, "r": 4, "t": 8, "b": 50},
        showlegend=True,
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.05,
            "xanchor": "center",
            "x": 0.5,
            "font": {"size": 10.5, "color": "#65747C"},
            "bgcolor": "rgba(0,0,0,0)",
            "itemsizing": "constant",
            "title": None,
        },
    )
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    return figure


def bar_rank_figure(
    df: pd.DataFrame,
    dimension: str,
    metric: str,
    agg: str = "sum",
    top_n: int = 8,
) -> go.Figure | None:
    series = group_metric(df, dimension, metric, agg=agg).head(top_n)
    if series.empty:
        return None
    series = series.sort_values(ascending=True)
    full_labels = [value_label(value) for value in series.index]
    labels = [truncate(label, 15) for label in full_labels]
    values = [float(value) for value in series.values]
    bar_colors = [ORANGE if index == len(values) - 1 else TEAL for index in range(len(values))]
    figure = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            customdata=full_labels,
            orientation="h",
            marker={"color": bar_colors, "cornerradius": 6},
            text=[fmt_metric(value, metric) for value in values],
            textposition="outside",
            cliponaxis=False,
            textfont={"size": 10.5, "color": "#4F6069"},
            hovertemplate=(
                "<b>%{customdata}</b><br>"
                + escape(metric_label(metric))
                + ": " + ("¥" if is_currency(metric) else "")
                + "%{x:,.2f}<extra></extra>"
            ),
        )
    )
    style_figure(figure, height=330, metric=metric, margin={"l": 2, "r": 74, "t": 6, "b": 4})
    figure.update_xaxes(visible=False)
    figure.update_yaxes(
        gridcolor="rgba(0,0,0,0)",
        tickfont={"size": 11, "color": "#52626B"},
        tickprefix="",
    )
    return figure


def histogram_figure(
    df: pd.DataFrame,
    metric: str,
    bins: int = 28,
    show_mean: bool = True,
) -> go.Figure | None:
    if metric == COUNT:
        return None
    values = pd.to_numeric(df[metric], errors="coerce").dropna()
    if values.empty:
        return None
    figure = go.Figure(
        go.Histogram(
            x=values,
            nbinsx=bins,
            marker={"color": TEAL, "line": {"color": "#FBF8F1", "width": 1}, "opacity": 0.86},
            hovertemplate="%{x}<br>频数 %{y}<extra></extra>",
            name=metric,
        )
    )
    if show_mean:
        mean = float(values.mean())
        figure.add_vline(
            x=mean,
            line_color=ORANGE,
            line_width=2,
            line_dash="dot",
            annotation_text=f"均值 {fmt_metric(mean, metric)}",
            annotation_position="top right",
            annotation_font={"size": 10.5, "color": "#9A4A31"},
        )
    style_figure(figure, height=330, metric=COUNT, margin={"l": 6, "r": 12, "t": 10, "b": 8})
    figure.update_xaxes(
        tickprefix="¥" if is_currency(metric) else "",
        tickformat=",d" if metric == COUNT else ",.2~f",
    )
    figure.update_yaxes(tickformat=",d")
    return figure


def completeness_figure(df: pd.DataFrame) -> go.Figure | None:
    rates = df.notna().mean().sort_values()
    if rates.empty:
        return None
    labels = [truncate(column, 18) for column in rates.index]
    values = [float(value * 100) for value in rates.values]
    colors = [ORANGE if value < 95 else TEAL for value in values]
    figure = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            customdata=[str(column) for column in rates.index],
            orientation="h",
            marker={"color": colors, "cornerradius": 6},
            text=[f"{value:.1f}%" for value in values],
            textposition="outside",
            cliponaxis=False,
            textfont={"size": 10.5, "color": "#4F6069"},
            hovertemplate="<b>%{customdata}</b><br>完整度 %{x:.1f}%<extra></extra>",
        )
    )
    style_figure(figure, height=330, metric=COUNT, margin={"l": 2, "r": 52, "t": 6, "b": 4})
    figure.update_xaxes(visible=False, range=[0, 110])
    figure.update_yaxes(gridcolor="rgba(0,0,0,0)", tickfont={"size": 11, "color": "#52626B"})
    return figure


def relationship_figure(
    df: pd.DataFrame,
    x_column: str,
    y_column: str,
    color_column: str | None = None,
) -> tuple[go.Figure | None, float | None, int]:
    columns = [x_column, y_column] + ([color_column] if color_column else [])
    data = df[columns].copy()
    data[x_column] = pd.to_numeric(data[x_column], errors="coerce")
    data[y_column] = pd.to_numeric(data[y_column], errors="coerce")
    data = data.dropna(subset=[x_column, y_column])
    if data.empty:
        return None, None, 0

    figure = go.Figure()
    if color_column:
        groups = data.groupby(color_column, dropna=False, observed=True)
        for index, (name, group) in enumerate(groups):
            label = value_label(name)
            figure.add_trace(
                go.Scatter(
                    x=group[x_column],
                    y=group[y_column],
                    mode="markers",
                    name=truncate(label, 12),
                    marker={
                        "size": 8,
                        "color": PALETTE[index % len(PALETTE)],
                        "opacity": 0.72,
                        "line": {"width": 0},
                    },
                    customdata=[[label]] * len(group),
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        + escape(x_column) + ": %{x:,.2f}<br>"
                        + escape(y_column) + ": %{y:,.2f}<extra></extra>"
                    ),
                )
            )
    else:
        figure.add_trace(
            go.Scatter(
                x=data[x_column],
                y=data[y_column],
                mode="markers",
                name="记录",
                marker={"size": 8, "color": TEAL, "opacity": 0.62, "line": {"width": 0}},
                hovertemplate=(
                    escape(x_column) + ": %{x:,.2f}<br>"
                    + escape(y_column) + ": %{y:,.2f}<extra></extra>"
                ),
            )
        )

    valid = data[[x_column, y_column]].dropna()
    correlation: float | None = None
    if len(valid) >= 2:
        correlation = float(valid[x_column].corr(valid[y_column]))
        if np.isfinite(correlation):
            coefficient = np.polyfit(valid[x_column].to_numpy(), valid[y_column].to_numpy(), 1)
            x_line = np.linspace(float(valid[x_column].min()), float(valid[x_column].max()), 60)
            y_line = coefficient[0] * x_line + coefficient[1]
            figure.add_trace(
                go.Scatter(
                    x=x_line,
                    y=y_line,
                    mode="lines",
                    name="趋势线",
                    line={"color": ORANGE, "width": 2.2, "dash": "dash"},
                    hoverinfo="skip",
                )
            )
        else:
            correlation = None

    style_figure(
        figure,
        height=395,
        metric=COUNT,
        margin={"l": 6, "r": 12, "t": 10, "b": 8},
        showlegend=bool(color_column),
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
            "font": {"size": 10.5, "color": "#65747C"},
            "bgcolor": "rgba(0,0,0,0)",
            "itemsizing": "constant",
            "title": None,
        },
    )
    figure.update_xaxes(
        title={"text": truncate(x_column, 30), "font": {"size": 11, "color": "#7A878E"}},
        tickprefix="¥" if is_currency(x_column) else "",
    )
    figure.update_yaxes(
        title={"text": truncate(y_column, 30), "font": {"size": 11, "color": "#7A878E"}},
        tickprefix="¥" if is_currency(y_column) else "",
    )
    return figure, correlation, len(data)


# ---------------------------------------------------------------------------
# Insight helpers
# ---------------------------------------------------------------------------


def period_name(timestamp: pd.Timestamp, unit: str) -> str:
    stamp = pd.Timestamp(timestamp)
    if unit == "季度":
        quarter = (stamp.month - 1) // 3 + 1
        return f"{stamp.year} 年 Q{quarter}"
    if unit == "月":
        return f"{stamp.year} 年 {stamp.month} 月"
    if unit == "周":
        return f"{stamp.year} 年 {stamp.month} 月 {stamp.day} 日当周"
    return f"{stamp.year} 年 {stamp.month} 月 {stamp.day} 日"


def build_insights(
    df: pd.DataFrame,
    meta: dict,
    date_column: str | None,
    group_column: str | None,
    metric: str,
    secondary: str | None,
) -> list[str]:
    insights: list[str] = []
    label = metric_label(metric)
    prefix = "¥" if is_currency(metric) else ""

    if group_column:
        grouped = group_metric(df, group_column, metric, agg="sum")
        total = float(len(df)) if metric == COUNT else float(df[metric].sum())
        if not grouped.empty and total > 0:
            top_label = value_label(grouped.index[0])
            share = float(grouped.iloc[0]) / total
            if metric == COUNT:
                insights.append(
                    f"「{top_label}」的记录最多，占当前筛选的 {share:.0%}。"
                )
            else:
                insights.append(
                    f"「{top_label}」贡献了 {share:.0%} 的{label}，是当前第一{group_column}。"
                )

    if date_column:
        series, unit, _ = trend_series(df, date_column, metric, agg="sum")
        if not series.empty:
            peak_index = series.idxmax()
            peak_value = float(series.max())
            first_value = float(series.iloc[0])
            last_value = float(series.iloc[-1])
            trend_text = (
                f"{period_name(peak_index, unit)}达到区间峰值"
                f"（{fmt_metric(peak_value, metric)}）。"
            )
            if (
                len(series) >= 3
                and first_value > 0
                and last_value > 0
                and unit in ("月", "季度")
            ):
                growth = (last_value - first_value) / abs(first_value)
                if abs(growth) >= 0.03:
                    direction = "增长" if growth > 0 else "下降"
                    trend_text = (
                        f"{period_name(peak_index, unit)}达到区间峰值"
                        f"（{fmt_metric(peak_value, metric)}），"
                        f"期末较期初{direction} {abs(growth):.0%}。"
                    )
            insights.append(trend_text)

    if secondary:
        ranked = group_metric(df, secondary, metric, agg="sum")
        if not ranked.empty:
            insights.append(
                f"在{secondary}维度中，「{value_label(ranked.index[0])}」最高，"
                f"为 {fmt_metric(float(ranked.iloc[0]), metric)}。"
            )

    missing_rate = float(df.isna().to_numpy().mean() * 100) if df.size else 0.0
    if missing_rate <= 0.05:
        insights.append("当前筛选范围内没有缺失值，数据完整度 100%。")
    else:
        worst = df.isna().mean().sort_values(ascending=False)
        insights.append(
            f"数据完整度 {100 - missing_rate:.1f}%，"
            f"其中「{truncate(worst.index[0], 18)}」缺失最多（{worst.iloc[0] * 100:.1f}%）。"
        )

    return insights[:3] if insights else []


def insight_card_html(insights: list[str], df: pd.DataFrame) -> str:
    missing_rate = float(df.isna().to_numpy().mean() * 100) if df.size else 0.0
    if not insights:
        insights = ["当前筛选范围内没有足够的字段来生成结构性洞察，试试更换分组字段或指标。"]
    items = "".join(f"<li>{escape(item)}</li>" for item in insights)
    return f"""
    <div class="insight-card">
      <div class="panel-kicker">AUTO INSIGHTS</div>
      <h3>三条值得先看的线索</h3>
      <ol class="insight-list">{items}</ol>
      <div class="insight-foot">
        <span>自动计算 · 未调用外部模型</span>
        <span>数据完整度 {100 - missing_rate:.1f}%</span>
      </div>
    </div>
    """


# ---------------------------------------------------------------------------
# Presentation helpers
# ---------------------------------------------------------------------------


def hero_html() -> str:
    return """
    <div class="hero">
      <div class="hero-grid">
        <div class="hero-copy">
          <div class="hero-kicker">SHUHUI · DATA STUDIO</div>
          <h1 class="hero-title">一份表格，<br><em>一页洞察。</em></h1>
          <p class="hero-text">
            数绘会自动识别日期、类别与数值字段，用关键指标、趋势图和结构化洞察，
            帮你更快读懂一份数据。
          </p>
          <div class="hero-tags">
            <span>自动字段识别</span>
            <span>筛选即时联动</span>
            <span>结果一键导出</span>
          </div>
        </div>
        <div class="hero-art">
          <div class="art-step"><span class="art-num">01</span><span>上传 CSV</span></div>
          <div class="art-step"><span class="art-num">02</span><span>识别字段与指标</span></div>
          <div class="art-step active"><span class="art-num">03</span><span>看到一页洞察</span></div>
        </div>
      </div>
    </div>
    """


def panel_head_html(kicker: str, title: str, note: str = "") -> str:
    note_html = f'<div class="panel-note">{escape(note)}</div>' if note else ""
    return (
        '<div class="panel-head">'
        "<div>"
        f'<div class="panel-kicker">{escape(kicker)}</div>'
        f'<div class="panel-title">{escape(title)}</div>'
        "</div>"
        f"{note_html}"
        "</div>"
    )


def show_chart(
    figure: go.Figure | None,
    *,
    empty_text: str = "当前没有可绘制的数据。",
    key: str | None = None,
) -> None:
    if figure is None:
        st.info(empty_text)
    else:
        st.plotly_chart(figure, width="stretch", config=PLOT_CONFIG, key=key)


def plot_panel(
    figure: go.Figure | None,
    kicker: str,
    title: str,
    note: str = "",
    empty_text: str = "当前没有可绘制的数据。",
    key: str | None = None,
) -> None:
    with st.container(border=True):
        st.markdown(panel_head_html(kicker, title, note), unsafe_allow_html=True)
        show_chart(figure, empty_text=empty_text, key=key)


def render_hero() -> None:
    st.markdown(hero_html(), unsafe_allow_html=True)


def render_source_bar(meta: dict, df_view: pd.DataFrame) -> None:
    filtered = len(df_view) != meta["rows"]
    pieces = [
        '<span class="source-dot"></span>',
        "<span>当前数据集</span>",
        f"<strong>{escape(meta['name'])}</strong>",
        '<span class="source-sep">/</span>',
        f"<span>{meta['rows']:,} 行 × {meta['cols']} 列</span>",
        f'<span class="source-pill">{escape(meta["tag"])}</span>',
    ]
    if filtered:
        pieces.append(f'<span class="source-pill accent">已筛选 {len(df_view):,} 行</span>')
    pieces.append(f'<span class="source-pill">{fmt_bytes(meta["size"])}</span>')
    st.markdown(f'<div class="source-bar">{"".join(pieces)}</div>', unsafe_allow_html=True)


def kpi_cards(df: pd.DataFrame, metric: str, group_column: str | None) -> list[dict[str, str]]:
    cards: list[dict[str, str]] = []
    total_cells = df.size
    missing_rate = float(df.isna().to_numpy().mean() * 100) if total_cells else 0.0
    label = metric_label(metric)

    if metric == COUNT:
        cards.append({"label": "记录数", "value": f"{len(df):,}", "sub": "当前筛选内"})
        cards.append({"label": "字段数", "value": f"{len(df.columns):,}", "sub": "可用列"})
        cards.append({"label": "缺失率", "value": f"{missing_rate:.1f}%", "sub": "全部单元格"})
        if group_column:
            counts = df[group_column].value_counts(dropna=False, normalize=True)
            top_share = float(counts.iloc[0]) if len(counts) else 0.0
            cards.append(
                {
                    "label": "分组数",
                    "value": f"{df[group_column].nunique(dropna=False):,}",
                    "sub": f"最高占比 {top_share:.0%}",
                }
            )
        else:
            complete_rows = int(df.notna().all(axis=1).sum()) if len(df) else 0
            cards.append(
                {
                    "label": "完整行",
                    "value": f"{complete_rows:,}",
                    "sub": f"占 {complete_rows / max(1, len(df)):.0%}",
                }
            )
        return cards

    values = pd.to_numeric(df[metric], errors="coerce").dropna()
    cards.append({"label": "记录数", "value": f"{len(df):,}", "sub": "当前筛选内"})
    cards.append(
        {
            "label": f"{truncate(label, 12)} 合计",
            "value": fmt_metric(float(values.sum()) if len(values) else None, metric),
            "sub": "求和",
        }
    )
    cards.append(
        {
            "label": f"{truncate(label, 12)} 均值",
            "value": fmt_metric(float(values.mean()) if len(values) else None, metric),
            "sub": "平均值",
        }
    )
    if group_column:
        counts = df[group_column].value_counts(dropna=False, normalize=True)
        top_share = float(counts.iloc[0]) if len(counts) else 0.0
        cards.append(
            {
                "label": "分组数",
                "value": f"{df[group_column].nunique(dropna=False):,}",
                "sub": f"最高占比 {top_share:.0%}",
            }
        )
    else:
        cards.append({"label": "字段数", "value": f"{len(df.columns):,}", "sub": f"缺失率 {missing_rate:.1f}%"})
    return cards


def render_kpi_cards(df: pd.DataFrame, metric: str, group_column: str | None) -> None:
    cards = kpi_cards(df, metric, group_column)
    card_html = []
    for index, card in enumerate(cards, start=1):
        card_html.append(
            '<div class="kpi-card">'
            '<div class="kpi-top">'
            f'<span class="kpi-label" title="{escape(card["label"])}">{escape(card["label"])}</span>'
            f'<span class="kpi-index">{index:02d}</span>'
            "</div>"
            f'<div class="kpi-value">{escape(card["value"])}</div>'
            f'<div class="kpi-sub">{escape(card["sub"])}</div>'
            "</div>"
        )
    st.markdown(
        '<div class="kpi-caption">'
        '<span class="eyebrow">AT A GLANCE</span>'
        '<span class="hint">基于当前筛选 · 实时计算</span>'
        "</div>"
        f'<div class="kpi-grid">{"".join(card_html)}</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------


def sidebar_header() -> None:
    st.markdown(
        """
        <div class="side-brand">
          <div class="side-mark">数</div>
          <div class="side-brand-copy">
            <strong>数绘</strong>
            <small>SHUHUI · DATA STUDIO</small>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_source() -> tuple[str, object]:
    st.markdown('<div class="side-label">数据来源</div>', unsafe_allow_html=True)
    source = st.radio(
        "数据来源",
        [DEMO_SOURCE, UPLOAD_SOURCE],
        label_visibility="collapsed",
        key="data_source",
    )
    uploaded = None
    if source == UPLOAD_SOURCE:
        uploaded = st.file_uploader(
            "上传 CSV / TSV",
            type=["csv", "tsv", "txt"],
            help=f"支持 UTF-8、GBK 编码；单个文件不超过 {MAX_FILE_MB} MB。",
            key="uploaded_file",
        )
        st.caption("上传后会自动识别日期、类别与数值字段。")
    return source, uploaded


def sidebar_filters(df: pd.DataFrame, meta: dict) -> dict:
    data_id = meta["data_id"]
    date_column = None
    date_range = None
    group_column = meta["default_group"]
    selected_groups = None
    reset_keys: list[str] = []

    st.markdown('<div class="side-divider"></div>', unsafe_allow_html=True)
    st.markdown('<div class="side-label">筛选与指标</div>', unsafe_allow_html=True)

    if meta["date_columns"]:
        date_column = st.selectbox(
            "时间字段",
            meta["date_columns"],
            key=f"date_column_{data_id}",
        )
        valid_dates = df[date_column].dropna()
        if not valid_dates.empty:
            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()
            if min_date == max_date:
                st.caption(f"日期：{min_date:%Y-%m-%d}")
                date_range = (min_date, max_date)
            else:
                range_key = f"date_range_{data_id}_{date_column}"
                reset_keys.append(range_key)
                date_range = st.date_input(
                    "日期范围",
                    value=(min_date, max_date),
                    min_value=min_date,
                    max_value=max_date,
                    key=range_key,
                )

    if meta["group_candidates"]:
        group_column = st.selectbox(
            "分组字段",
            meta["group_candidates"],
            index=meta["group_candidates"].index(meta["default_group"])
            if meta["default_group"] in meta["group_candidates"]
            else 0,
            key=f"group_column_{data_id}",
        )
        values = sorted(pd.unique(df[group_column].dropna()).tolist(), key=lambda value: value_label(value))
        has_missing = bool(df[group_column].isna().any())
        options = values + ([MISSING_GROUP] if has_missing else [])
        group_key = f"group_values_{data_id}_{group_column}"
        reset_keys.append(group_key)
        selected_groups = st.multiselect(
            "包含哪些值",
            options=options,
            default=options,
            format_func=value_label,
            key=group_key,
        )

    metric_options = [COUNT] + meta["measure_candidates"]
    default_metric = meta["default_measure"]
    metric = st.selectbox(
        "核心指标",
        options=metric_options,
        format_func=metric_label,
        index=metric_options.index(default_metric) if default_metric in metric_options else 0,
        key=f"metric_{data_id}",
    )

    if reset_keys:
        st.button(
            "重置筛选",
            key=f"reset_filters_{data_id}",
            width="stretch",
            on_click=lambda keys=tuple(reset_keys): [
                st.session_state.pop(key, None) for key in keys
            ],
        )

    return {
        "date_column": date_column,
        "date_range": date_range,
        "group_column": group_column,
        "selected_groups": selected_groups,
        "metric": metric,
    }


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    view = df
    date_column = filters.get("date_column")
    date_range = filters.get("date_range")
    if date_column and date_range:
        if isinstance(date_range, (tuple, list)):
            if len(date_range) >= 2:
                start, end = date_range[0], date_range[-1]
            elif len(date_range) == 1:
                start = end = date_range[0]
            else:
                start = end = None
        else:
            start = end = date_range
        if start is not None and end is not None:
            if start > end:
                start, end = end, start
            dates = view[date_column].dt.date
            mask = dates.notna() & (dates >= start) & (dates <= end)
            view = view[mask]

    group_column = filters.get("group_column")
    selected = filters.get("selected_groups")
    if group_column and selected is not None:
        if len(selected) == 0:
            return view.iloc[0:0].copy()
        include_missing = MISSING_GROUP in selected
        selected_values = [value for value in selected if value is not MISSING_GROUP]
        mask = view[group_column].isin(selected_values)
        if include_missing:
            mask = mask | view[group_column].isna()
        view = view[mask]
    return view.copy()


def sidebar_note() -> None:
    st.markdown(
        """
        <div class="side-note">
          <strong>关于你的数据</strong>
          <p>上传文件只在应用运行时的内存中处理，不会写入代码仓库或数据库。</p>
        </div>
        <div class="side-footer">SHUHUI · BUILT WITH STREAMLIT</div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Main sections
# ---------------------------------------------------------------------------


def render_overview(
    tab,
    df: pd.DataFrame,
    meta: dict,
    date_column: str | None,
    group_column: str | None,
    metric: str,
) -> None:
    secondary = pick_secondary(df, meta["category_dimensions"], group_column)
    with tab:
        left, right = st.columns([1.62, 1], gap="large")

        with left:
            if date_column:
                trend, unit, _ = trend_figure(df, date_column, metric)
                if trend is not None:
                    plot_panel(
                        trend,
                        "TREND",
                        "时间走势",
                        f"按{unit}汇总 · {metric_label(metric)}",
                        key="chart_overview_left",
                    )
                else:
                    plot_panel(
                        completeness_figure(df),
                        "QUALITY",
                        "字段完整度",
                        "非空值占比",
                        key="chart_overview_left",
                    )
            elif metric != COUNT:
                plot_panel(
                    histogram_figure(df, metric),
                    "DISTRIBUTION",
                    "数值分布",
                    metric_label(metric),
                    key="chart_overview_left",
                )
            else:
                plot_panel(
                    bar_rank_figure(df, group_column, metric, top_n=8) if group_column else None,
                    "RANKING",
                    "分组规模",
                    f"{group_column} · 记录数" if group_column else "记录数",
                    key="chart_overview_left",
                )

        with right:
            if group_column:
                plot_panel(
                    donut_figure(df, group_column, metric),
                    "COMPOSITION",
                    "结构占比",
                    f"按{group_column} · Top 5 + 其他",
                    key="chart_overview_right",
                )
            elif metric != COUNT:
                plot_panel(
                    histogram_figure(df, metric),
                    "DISTRIBUTION",
                    "数值分布",
                    metric_label(metric),
                    key="chart_overview_right",
                )
            else:
                plot_panel(
                    completeness_figure(df),
                    "QUALITY",
                    "字段完整度",
                    "非空值占比",
                    key="chart_overview_right",
                )

        row_left, row_right = st.columns([1.62, 1], gap="large")
        with row_left:
            if secondary:
                plot_panel(
                    bar_rank_figure(df, secondary, metric, top_n=8),
                    "LEADERS",
                    "领跑者",
                    f"{secondary} · Top 8 · {metric_label(metric)}",
                    key="chart_overview_row_left",
                )
            elif metric != COUNT:
                plot_panel(
                    histogram_figure(df, metric),
                    "DISTRIBUTION",
                    "数值分布",
                    metric_label(metric),
                    key="chart_overview_row_left",
                )
            else:
                plot_panel(
                    completeness_figure(df),
                    "QUALITY",
                    "字段完整度",
                    "非空值占比",
                    key="chart_overview_row_left",
                )
        with row_right:
            insights = build_insights(df, meta, date_column, group_column, metric, secondary)
            st.markdown(insight_card_html(insights, df), unsafe_allow_html=True)


def render_explore(tab, df: pd.DataFrame, meta: dict) -> None:
    data_id = meta["data_id"]
    numeric_columns = meta["measure_candidates"]
    date_columns = meta["date_columns"]
    category_dimensions = meta["category_dimensions"]
    color_options = [column for column in category_dimensions if df[column].nunique(dropna=True) <= 12]

    chart_types: list[str] = []
    if category_dimensions:
        chart_types.append("类别对比")
    if date_columns:
        chart_types.append("时间趋势")
    if numeric_columns:
        chart_types.append("数值分布")
    if len(numeric_columns) >= 2:
        chart_types.append("变量关系")

    with tab:
        if not chart_types:
            with st.container(border=True):
                st.markdown(
                    panel_head_html("EXPLORE", "自由探索", "暂无可用图表类型"),
                    unsafe_allow_html=True,
                )
                st.info("当前数据没有可自动绘制的分组、日期或数值字段，但可以在「数据明细」查看完整表格。")
            return

        with st.container(border=True):
            st.markdown(
                panel_head_html("EXPLORE", "换一个视角看数据", "图表随选择实时更新"),
                unsafe_allow_html=True,
            )
            c1, c2, c3, c4 = st.columns([1.1, 1, 1.1, 1])
            with c1:
                chart_type = st.selectbox(
                    "图表类型",
                    chart_types,
                    key=f"explore_type_{data_id}",
                )

            if chart_type == "类别对比":
                with c2:
                    compare_metrics = [COUNT] + numeric_columns
                    metric = st.selectbox(
                        "指标",
                        compare_metrics,
                        format_func=metric_label,
                        index=compare_metrics.index(meta["default_measure"])
                        if meta["default_measure"] in compare_metrics
                        else 0,
                        key=f"explore_metric_compare_{data_id}",
                    )
                with c3:
                    dimension = st.selectbox(
                        "分组字段",
                        category_dimensions,
                        index=category_dimensions.index(meta["default_group"])
                        if meta["default_group"] in category_dimensions
                        else 0,
                        key=f"explore_dimension_{data_id}",
                    )
                with c4:
                    if metric != COUNT:
                        agg_label = st.selectbox(
                            "汇总方式",
                            list(AGG_OPTIONS.keys()),
                            key=f"explore_agg_{data_id}",
                        )
                    else:
                        agg_label = "求和"
                        st.caption("按记录数统计")
                top_n = st.slider(
                    "显示前 N 组",
                    min_value=2,
                    max_value=20,
                    value=10,
                    key=f"explore_top_n_{data_id}",
                )
                figure = bar_rank_figure(df, dimension, metric, AGG_OPTIONS.get(agg_label, "sum"), top_n)
                title = "类别对比"
                note = f"{dimension} · {agg_label if metric != COUNT else '记录数'} · Top {top_n}"
                ranked = group_metric(df, dimension, metric, AGG_OPTIONS.get(agg_label, "sum"))
                if not ranked.empty:
                    note_text = (
                        f"「{value_label(ranked.index[0])}」最高，"
                        f"为 {fmt_metric(float(ranked.iloc[0]), metric)}。"
                    )
                else:
                    note_text = "当前筛选内没有可比较的分组。"
            elif chart_type == "时间趋势":
                with c2:
                    trend_metrics = [COUNT] + numeric_columns
                    metric = st.selectbox(
                        "指标",
                        trend_metrics,
                        format_func=metric_label,
                        index=trend_metrics.index(meta["default_measure"])
                        if meta["default_measure"] in trend_metrics
                        else 0,
                        key=f"explore_metric_trend_{data_id}",
                    )
                with c3:
                    date_column = st.selectbox(
                        "时间字段",
                        date_columns,
                        key=f"explore_date_{data_id}",
                    )
                with c4:
                    if metric != COUNT:
                        agg_label = st.selectbox(
                            "汇总方式",
                            list(AGG_OPTIONS.keys()),
                            key=f"explore_agg_{data_id}",
                        )
                    else:
                        agg_label = "求和"
                        st.caption("按记录数统计")
                granularity = st.radio(
                    "时间粒度",
                    ["自动", *GRANULARITY_OPTIONS.keys()],
                    horizontal=True,
                    key=f"explore_granularity_{data_id}",
                )
                figure, unit, series = trend_figure(
                    df,
                    date_column,
                    metric,
                    agg=AGG_OPTIONS.get(agg_label, "sum"),
                    granularity=None if granularity == "自动" else granularity,
                )
                title = "时间趋势"
                note = f"{date_column} · 按{unit} · {metric_label(metric)}"
                if series is not None and not series.empty:
                    peak_index = series.idxmax()
                    note_text = (
                        f"{period_name(peak_index, unit)}达到峰值，"
                        f"为 {fmt_metric(float(series.max()), metric)}。"
                    )
                else:
                    note_text = "当前筛选内没有可汇总的日期记录。"
            elif chart_type == "数值分布":
                with c2:
                    metric = st.selectbox(
                        "指标",
                        numeric_columns,
                        index=numeric_columns.index(meta["default_measure"])
                        if meta["default_measure"] in numeric_columns
                        else 0,
                        key=f"explore_metric_dist_{data_id}",
                    )
                with c3:
                    bins = st.slider(
                        "分箱数量",
                        min_value=10,
                        max_value=60,
                        value=28,
                        key=f"explore_bins_{data_id}",
                    )
                with c4:
                    show_mean = st.toggle("显示均值线", value=True, key=f"explore_mean_{data_id}")
                values = pd.to_numeric(df[metric], errors="coerce").dropna()
                figure = histogram_figure(df, metric, bins=bins, show_mean=show_mean)
                title = "数值分布"
                note = f"{metric} · {bins} 个分箱"
                if len(values):
                    note_text = (
                        f"均值 {fmt_metric(float(values.mean()), metric)}，"
                        f"中位数 {fmt_metric(float(values.median()), metric)}，"
                        f"有效记录 {len(values):,} 条。"
                    )
                else:
                    note_text = "当前筛选内没有有效的数值记录。"
            else:
                with c2:
                    x_column = st.selectbox(
                        "X 轴数值",
                        numeric_columns,
                        key=f"explore_x_{data_id}",
                    )
                default_y_index = 1 if len(numeric_columns) > 1 else 0
                with c3:
                    y_column = st.selectbox(
                        "Y 轴数值",
                        numeric_columns,
                        index=default_y_index,
                        key=f"explore_y_{data_id}",
                    )
                with c4:
                    color_label = st.selectbox(
                        "着色字段",
                        ["不分组"] + color_options,
                        key=f"explore_color_{data_id}",
                    )
                color_column = None if color_label == "不分组" else color_label
                figure, correlation, sample_size = relationship_figure(df, x_column, y_column, color_column)
                title = "变量关系"
                note = f"{x_column} × {y_column} · {sample_size:,} 条记录"
                if correlation is not None:
                    direction = "正相关" if correlation > 0 else "负相关" if correlation < 0 else "无明显相关"
                    note_text = (
                        f"Pearson 相关系数 r = {correlation:.2f}，呈{direction}；"
                        f"有效样本 {sample_size:,} 条。"
                    )
                else:
                    note_text = "当前筛选内的有效样本不足，暂时无法计算相关性。"

        with st.container(border=True):
            st.markdown(panel_head_html("RESULT", title, note), unsafe_allow_html=True)
            if figure is None:
                st.info("当前选择下没有足够的记录来绘制图表。")
            else:
                st.plotly_chart(
                    figure,
                    width="stretch",
                    config=PLOT_CONFIG,
                    key=f"chart_explore_{data_id}",
                )
            if note_text:
                st.markdown(f'<div class="chart-note">{escape(note_text)}</div>', unsafe_allow_html=True)


def render_data(tab, df: pd.DataFrame, meta: dict) -> None:
    with tab:
        with st.container(border=True):
            action, download = st.columns([3.2, 1.1])
            with action:
                st.markdown(
                    panel_head_html(
                        "DATA",
                        "数据明细",
                        f"{len(df):,} 行 × {len(df.columns)} 列",
                    ),
                    unsafe_allow_html=True,
                )
            with download:
                stem = re.sub(r'[\\/:*?"<>|]', "_", Path(meta["name"]).stem)[:48] or "shuhui"
                export = df.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "下载当前结果",
                    data=export,
                    file_name=f"{stem}_filtered.csv",
                    mime="text/csv",
                    key=f"download_{meta['data_id']}",
                    width="stretch",
                )

            preview = df.head(5000).copy()
            for column in meta["date_columns"]:
                if column in preview:
                    preview[column] = preview[column].dt.date
            st.dataframe(
                preview,
                width="stretch",
                height=500,
                hide_index=True,
                key=f"dataframe_preview_{meta['data_id']}",
            )
            if len(df) > 5000:
                st.caption(f"仅预览前 5,000 行；下载按钮会导出当前筛选后的全部 {len(df):,} 行。")


def build_schema(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for column in df.columns:
        series = df[column]
        if pd.api.types.is_datetime64_any_dtype(series):
            type_label = "日期"
        elif pd.api.types.is_bool_dtype(series):
            type_label = "布尔"
        elif pd.api.types.is_numeric_dtype(series):
            type_label = "数值"
        else:
            type_label = "文本"

        non_null = series.dropna()
        if non_null.empty:
            example = "—"
        else:
            value = non_null.iloc[0]
            if pd.api.types.is_datetime64_any_dtype(series):
                example = pd.Timestamp(value).strftime("%Y-%m-%d %H:%M")[:16]
                if example.endswith(" 00:00"):
                    example = example[:10]
            elif isinstance(value, float) and value.is_integer():
                example = f"{int(value):,}"
            else:
                example = truncate(value, 40)
        rows.append(
            {
                "字段": column,
                "类型": type_label,
                "非空": int(series.notna().sum()),
                "缺失率": float(series.isna().mean() * 100),
                "唯一值": int(series.nunique(dropna=True)),
                "示例": example,
            }
        )
    return pd.DataFrame(rows)


def render_profile(tab, df: pd.DataFrame, meta: dict) -> None:
    with tab:
        with st.container(border=True):
            st.markdown(
                panel_head_html("PROFILE", "字段体检", "类型 · 非空 · 缺失率 · 唯一值"),
                unsafe_allow_html=True,
            )
            schema = build_schema(df)
            st.dataframe(
                schema,
                width="stretch",
                hide_index=True,
                height=min(500, 42 + 35 * len(schema)),
                key=f"dataframe_schema_{meta['data_id']}",
                column_config={
                    "缺失率": st.column_config.ProgressColumn(
                        "缺失率",
                        min_value=0,
                        max_value=100,
                        format="%.1f%%",
                    ),
                    "非空": st.column_config.NumberColumn("非空", format="%d"),
                    "唯一值": st.column_config.NumberColumn("唯一值", format="%d"),
                },
            )

        numeric = [column for column in meta["numeric_columns"] if column in df.columns]
        if numeric:
            left, right = st.columns([1, 1.08], gap="large")
            with left:
                plot_panel(
                    completeness_figure(df),
                    "QUALITY",
                    "字段完整度",
                    "非空值占比",
                    key="chart_profile_quality",
                )
            with right:
                with st.container(border=True):
                    st.markdown(
                        panel_head_html("NUMERIC", "数值概览", "最小值到最大值"),
                        unsafe_allow_html=True,
                    )
                    description = df[numeric].describe().T[
                        ["count", "mean", "std", "min", "25%", "50%", "75%", "max"]
                    ]
                    description.columns = ["有效值", "均值", "标准差", "最小值", "25%", "中位数", "75%", "最大值"]
                    description.index.name = "字段"
                    description = description.reset_index()
                    description["有效值"] = description["有效值"].round(0).astype(int)
                    for column in ["均值", "标准差", "最小值", "25%", "中位数", "75%", "最大值"]:
                        description[column] = description[column].round(2)
                    st.dataframe(
                        description,
                        width="stretch",
                        hide_index=True,
                        key=f"dataframe_numeric_{meta['data_id']}",
                    )


# ---------------------------------------------------------------------------
# Empty state and app entry
# ---------------------------------------------------------------------------


def render_empty_state(error: str | None) -> None:
    render_hero()
    if error:
        detail = f'<div class="empty-error">{escape(error)}</div>'
        title = "这份数据没能读进来"
        body = "请检查文件是否完整，或在左侧换一个 CSV / TSV 文件再试。"
    else:
        detail = ""
        title = "等你的 CSV 入场"
        body = "在左侧选择「上传我的 CSV」，把文件拖进来即可。支持 UTF-8、GBK 编码，逗号、分号或 Tab 分隔。"
    st.markdown(
        f"""
        <div class="empty-card">
          <div class="empty-icon">CSV</div>
          <h2>{escape(title)}</h2>
          <p>{escape(body)}</p>
          {detail}
        </div>
        """,
        unsafe_allow_html=True,
    )
    if DEMO_PATH.exists() and not error:
        st.caption("也可以先下载内置示例数据，看看它能做什么。")
        st.download_button(
            "下载示例 CSV",
            data=DEMO_PATH.read_bytes(),
            file_name="xingye_cafe_2025.csv",
            mime="text/csv",
            key="download_demo_empty",
        )


def main() -> None:
    st.set_page_config(
        page_title="数绘 ShuHui · 数据探索工作台",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="auto",
    )
    inject_css()

    with st.sidebar:
        sidebar_header()
        source, uploaded = sidebar_source()

    df, meta, error = load_dataset(source, uploaded)

    if df is None or meta is None:
        with st.sidebar:
            sidebar_note()
        render_empty_state(error)
        return

    with st.sidebar:
        filters = sidebar_filters(df, meta)
        sidebar_note()

    df_view = apply_filters(df, filters)
    render_hero()
    render_source_bar(meta, df_view)

    if df_view.empty:
        st.markdown(
            """
            <div class="empty-card">
              <div class="empty-icon">0</div>
              <h2>当前筛选下没有记录</h2>
              <p>回到左侧调整日期范围或分组值，也可以点击「重置筛选」恢复全部数据。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    render_kpi_cards(df_view, filters["metric"], filters["group_column"])

    tab_overview, tab_explore, tab_data, tab_profile = st.tabs(
        ["总览", "交互探索", "数据明细", "字段体检"]
    )
    render_overview(
        tab_overview,
        df_view,
        meta,
        filters["date_column"],
        filters["group_column"],
        filters["metric"],
    )
    render_explore(tab_explore, df_view, meta)
    render_data(tab_data, df_view, meta)
    render_profile(tab_profile, df_view, meta)


if __name__ == "__main__":
    main()
