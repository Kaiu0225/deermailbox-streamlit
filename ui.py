"""畫面元件：把資料轉成 HTML。"""
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

MISSING = '<span class="missing">—</span>'

# 狀態 → 徽章與小標題的 CSS 類別
STATUS_CLASS = {
    "待運回": "pending",
    "運回中": "transit",
    "已到貨": "arrived",
    "已寄出": "shipped",
}

# 三張統計卡：(狀態, 包裹數欄位, 金額欄位, 重量欄位)
STAT_CARDS = [
    ("待運回", "待運回包裹", "待運回金額", None),
    ("運回中", "運回中包裹", "運回中金額", "運回中重量"),
    ("已到貨", "已到貨包裹", "已到貨金額", "已到貨重量"),
]


def _html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def _is_blank(value) -> bool:
    return pd.isna(value) or str(value).strip() == ""


def _text(value, suffix: str = "") -> str:
    if _is_blank(value):
        return MISSING
    return f"<span>{escape(str(value))}{suffix}</span>"


def _number(value, template: str) -> str:
    """套用顯示格式；空白顯示「—」，非數字（例如 #REF!）原樣顯示。"""
    if _is_blank(value):
        return MISSING
    try:
        return template.format(float(value))
    except ValueError:
        return escape(str(value))


def _money(value) -> str:
    # 用 &#36; 避免兩個 $ 被 Markdown 當成數學公式
    return _number(value, "&#36;{:,.0f}")


def load_css() -> None:
    css = Path(__file__).with_name("style.css").read_text(encoding="utf-8")
    _html(f"<style>{css}</style>")


def header(next_date: str) -> None:
    _html(
        '<div class="main-title">'
        "<h1>📦《小鹿信箱》</h1>"
        "<h3>物流狀態查詢</h3>"
        "<p>輸入購買人姓名，查詢您的商品狀態</p>"
        "</div>"
        '<div class="meta-strip"><div class="meta-chip">'
        "<span>🗓️</span>"
        '<span class="chip-label">下次運回</span>'
        f'<span class="chip-value">{escape(next_date)}</span>'
        "</div></div>"
    )


def stat_cards(summary: pd.DataFrame) -> None:
    """summary 是「運費計算」中屬於該購買人的列。"""

    def total(column: str):
        # 通常只有一列；若姓名僅大小寫或空白不同而分成多列，則合併
        values = pd.to_numeric(summary[column], errors="coerce")
        return values.sum(min_count=1)

    columns = []
    for status, count_col, amount_col, weight_col in STAT_CARDS:
        metrics = [
            ("包裹總數", _number(total(count_col), "{:.0f}")),
            ("總金額", _money(total(amount_col))),
        ]
        if weight_col:
            metrics.append(("總重量", _number(total(weight_col), "{:.2f} kg")))

        rows = "".join(
            f'<div class="metric"><div class="lbl">{label}</div>'
            f'<div class="num">{value}</div></div>'
            for label, value in metrics
        )
        columns.append(
            '<div class="stat-column">'
            f'<div class="stat-title {STATUS_CLASS[status]}">{status}</div>'
            f'<div class="stat-card">{rows}</div>'
            "</div>"
        )
    _html(f'<div class="stat-row">{"".join(columns)}</div>')


def order_card(row: pd.Series) -> None:
    status = "" if _is_blank(row["包裹狀態"]) else str(row["包裹狀態"]).strip()
    badge = ""
    if status in STATUS_CLASS:
        badge = f'<span class="badge {STATUS_CLASS[status]}">{status}</span>'

    items = [
        ("購買日期", _text(row["購買日期"]), ""),
        ("運回日期", _text(row["運回日期"]), ""),
        ("包裹重量", _text(row["包裹重量"], " kg"), ""),
        ("物流單號", _text(row["物流單號"]), " wide"),
        ("金額", f'<span>{_money(row["收費金額"])}</span>', ""),
    ]
    grid = "".join(
        f'<div class="info-item{extra}"><label>{label}</label>{value}</div>'
        for label, value, extra in items
    )
    name = "—" if _is_blank(row["商品名稱"]) else escape(str(row["商品名稱"]))
    _html(
        '<div class="order-card">'
        f'<div class="product-name">{name} &nbsp; {badge}</div>'
        f'<div class="info-grid">{grid}</div>'
        "</div>"
    )
