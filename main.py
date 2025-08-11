import streamlit as st
import pandas as pd
from pymongo import MongoClient
from datetime import datetime
import pytz

# ------------------------------
# MongoDB Connection
# ------------------------------

st.set_page_config(
    page_title="FDashboard",
    page_icon="💱",
    layout="wide"
)

MONGO_URI = "mongodb+srv://iemdpk:Imback2play@localserver.cwqbg.mongodb.net/"
DB_NAME = "forex_db"
COLLECTION_NAME = "exness_prices"

client = MongoClient(MONGO_URI, tls=True, tlsAllowInvalidCertificates=True)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# ------------------------------
# Load Data
# ------------------------------
df = pd.DataFrame(list(collection.find({}, {"_id": 0})))

if df.empty:
    st.error("No data found in MongoDB.")
    st.stop()

# ------------------------------
# Ensure numeric & round to 2 decimals
# ------------------------------
for col in ["close_price", "change_1h", "change_24h", "change_7d"]:
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    df[col] = df[col].round(2)

# ------------------------------
# Market sentiment calculation
# ------------------------------
total_up = (df["change_1h"] > 0).sum()
total_down = (df["change_1h"] <= 0).sum()
market_sentiment = "Bullish" if total_up > total_down else "Bearish"

# ------------------------------
# Sidebar Filters
# ------------------------------
st.sidebar.header("📊 Filters")

# Min/Max price
price_min = st.sidebar.number_input(
    "Min Price (INR)",
    value=float(df["close_price"].min()),
    step=0.1,
    format="%.2f"
)
price_max = st.sidebar.number_input(
    "Max Price (INR)",
    value=float(df["close_price"].max()),
    step=0.1,
    format="%.2f"
)

# Dropdown filters for price changes
change_options = ["All", "Positive", "Negative"]

change_1h_filter = st.sidebar.selectbox("1h Price Change (%)", change_options)
change_24h_filter = st.sidebar.selectbox("24h Price Change (%)", change_options)
change_7d_filter = st.sidebar.selectbox("7d Price Change (%)", change_options)

# Sorting controls
sort_col = st.sidebar.selectbox("Sort by", ["close_price", "change_1h", "change_24h", "change_7d"])
sort_order = st.sidebar.radio("Sort Order", ["Ascending", "Descending"])

# ------------------------------
# Apply Filters
# ------------------------------
df = df[(df["close_price"] >= price_min) & (df["close_price"] <= price_max)]

if change_1h_filter == "Positive":
    df = df[df["change_1h"] > 0]
elif change_1h_filter == "Negative":
    df = df[df["change_1h"] < 0]

if change_24h_filter == "Positive":
    df = df[df["change_24h"] > 0]
elif change_24h_filter == "Negative":
    df = df[df["change_24h"] < 0]

if change_7d_filter == "Positive":
    df = df[df["change_7d"] > 0]
elif change_7d_filter == "Negative":
    df = df[df["change_7d"] < 0]

df = df.sort_values(by=sort_col, ascending=(sort_order == "Ascending"))

# ------------------------------
# Dashboard Header
# ------------------------------
st.markdown("<h1 style='color:white;'>💹 Forex Dashboard</h1>", unsafe_allow_html=True)

# Indian time
ist_time = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%B %d, %Y - %I:%M:%S %p IST")

col1, col2, col3 = st.columns(3)
col1.metric("Market Sentiment", market_sentiment)
col2.metric("Total Pairs Up", total_up)
col3.metric("Total Pairs Down", total_down)

st.markdown(f"<p style='color:gray;'>Last Update: {ist_time}</p>", unsafe_allow_html=True)

# ------------------------------
# Color formatting
# ------------------------------
def color_percent(val):
    if val > 0:
        color = 'lightgreen'
    elif val < 0:
        color = 'salmon'
    else:
        color = 'white'
    return f'color: {color}'

# ------------------------------
# Data Table
# ------------------------------
st.dataframe(
    df.style.format({
        "close_price": "{:.2f}",
        "change_1h": "{:.2f}%",
        "change_24h": "{:.2f}%",
        "change_7d": "{:.2f}%"
    }).applymap(color_percent, subset=["change_1h", "change_24h", "change_7d"]),
    use_container_width=True
)
