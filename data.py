"""Google Sheets 資料讀取。統計數值皆由試算表公式算好，這裡只負責讀取。"""
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

# 「總表」A～K 欄
ORDER_COLUMNS = [
    "購買日期", "購買人", "商品名稱", "物流單號", "包裹重量", "運回日期",
    "是否寄出", "實付金額", "收費金額", "備註", "包裹狀態",
]
# 「運費計算」A～L 欄
SUMMARY_COLUMNS = [
    "購買人", "待運回重量", "運回中重量", "已到貨重量", "運費", "待運回金額", "運回中金額",
    "已到貨金額", "賣貨便金額", "待運回包裹", "運回中包裹", "已到貨包裹",
]
NEXT_DATE_COLUMN = 14  # O 欄（O1）


def _read(worksheet: str, **options) -> pd.DataFrame:
    conn = st.connection("gsheets", type=GSheetsConnection)
    return conn.read(worksheet=worksheet, ttl=0, **options)


@st.cache_data(ttl=60)
def load_orders() -> pd.DataFrame:
    df = _read("總表", usecols=list(range(len(ORDER_COLUMNS))))
    df.columns = ORDER_COLUMNS
    return df


@st.cache_data(ttl=60)
def load_summary() -> tuple[str, pd.DataFrame]:
    """回傳（下次運回時間, 各購買人的統計表）。"""
    # 第 1 列是標題，O1 直接放日期；不指定標題列，才能用位置讀取 O1
    raw = _read("運費計算", header=None).reindex(columns=range(NEXT_DATE_COLUMN + 1))

    next_date = raw.iat[0, NEXT_DATE_COLUMN]
    next_date = "—" if pd.isna(next_date) else str(next_date).strip()

    table = raw.iloc[1:, :len(SUMMARY_COLUMNS)].copy()
    table.columns = SUMMARY_COLUMNS
    return next_date, table


def filter_by_buyer(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """依購買人姓名篩選，忽略大小寫與前後空白。"""
    buyers = df["購買人"].astype(str).str.strip().str.lower()
    return df[buyers == name.strip().lower()]