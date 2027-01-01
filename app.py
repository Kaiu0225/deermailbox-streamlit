import pandas as pd
import streamlit as st

import ui
from data import filter_by_buyer, load_orders, load_summary

# 排序群組：數字小的排前面
STATUS_ORDER = {"已寄出": 0, "已到貨": 0, "運回中": 1, "待運回": 2}


def sort_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """已寄出／已到貨依運回日期排序，其後的運回中、待運回依購買日期排序。"""
    group = orders["包裹狀態"].astype(str).str.strip().map(STATUS_ORDER).fillna(3)

    def to_date(column: str) -> pd.Series:
        return pd.to_datetime(orders[column], format="%Y/%m/%d", errors="coerce")

    sort_date = to_date("運回日期").where(group == 0, to_date("購買日期"))
    return (
        orders.assign(_group=group, _date=sort_date)
        .sort_values(["_group", "_date"])
    )


st.set_page_config(page_title="《小鹿信箱》物流查詢", page_icon="📦", layout="centered")
ui.load_css()

try:
    next_date, summary = load_summary()
    summary_error = None
except Exception as e:
    next_date, summary, summary_error = "讀取失敗", None, e

ui.header(next_date)

name = st.text_input(
    "購買人姓名",
    placeholder="請輸入您的姓名…",
    label_visibility="collapsed",
    key="name_input_field",
).strip()
# 按鈕或 Enter 都會讓頁面重新執行，有姓名就查詢
st.button("🔍 查詢", use_container_width=True)

if not name:
    st.stop()

try:
    orders = filter_by_buyer(load_orders(), name)
except Exception as e:
    st.error(f"❌ 無法讀取資料：{e}")
    st.stop()

if orders.empty:
    st.warning(f"找不到「{name}」的相關紀錄，請確認姓名是否正確。")
    st.stop()

if summary is None:
    st.warning(f"暫時無法讀取統計資料：{summary_error}")
else:
    ui.stat_cards(filter_by_buyer(summary, name))

st.markdown(
    f'<div class="result-header">共找到 {len(orders)} 筆商品</div>',
    unsafe_allow_html=True,
)
for _, row in sort_orders(orders).iterrows():
    ui.order_card(row)
