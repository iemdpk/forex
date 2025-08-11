import yfinance as yf
import pandas as pd
from pymongo import MongoClient
from datetime import datetime
import pytz
import logging
import certifi

# ----------------------------
# CONFIGURE LOGGING
# ----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

# ----------------------------
# CONFIG
# ----------------------------
MONGO_URI = "mongodb+srv://iemdpk:Imback2play@localserver.cwqbg.mongodb.net/"
DB_NAME = "forex_db"
COLLECTION_NAME = "exness_prices"

IST = pytz.timezone("Asia/Kolkata")

exness_pairs = [
    "EUR/USD", "GBP/USD", "USD/JPY", "USD/CHF", "AUD/USD", "USD/CAD", "NZD/USD",
    "EUR/GBP", "EUR/JPY", "EUR/CHF", "AUD/JPY", "GBP/JPY", "EUR/AUD", "GBP/AUD",
    "GBP/CHF", "EUR/CAD", "AUD/CAD", "AUD/CHF", "EUR/NZD", "NZD/JPY", "CAD/JPY",
    "NZD/CAD", "GBP/NZD", "AUD/NZD", "NZD/CHF", "CAD/CHF", "USD/TRY", "EUR/TRY",
    "USD/ZAR", "EUR/ZAR", "USD/SGD", "USD/THB", "USD/MXN", "EUR/SEK", "GBP/SEK",
    "USD/NOK", "EUR/NOK", "USD/PLN", "EUR/HUF", "USD/HUF", "USD/CNH", "EUR/CNH",
    "USD/DKK", "EUR/DKK", "USD/CZK", "EUR/CZK", "USD/HKD", "EUR/HKD", "USD/KRW",
    "EUR/KRW", "USD/TWD", "USD/IDR", "USD/INR", "EUR/INR", "USD/PHP", "USD/MYR",
    "USD/VND", "USD/PKR", "USD/AED", "USD/SAR", "USD/KWD", "USD/BHD", "USD/OMR",
    "USD/QAR", "USD/EGP", "USD/ILS", "USD/CLP", "USD/COP", "USD/ARS", "USD/BRL",
    "EUR/BRL", "USD/RUB", "EUR/RUB", "USD/UAH", "EUR/UAH", "USD/KZT", "EUR/KZT",
    "USD/NGN", "USD/GHS", "USD/KES", "USD/TZS", "USD/UGX", "USD/MAD", "USD/DZD",
    "USD/TND", "USD/LYD", "USD/MUR", "USD/MZN", "USD/ETB", "USD/ZMW", "USD/SDG",
    "USD/XAF", "USD/XOF", "USD/XPF", "USD/WST", "USD/FJD", "USD/PGK", "USD/SBD",
    "USD/LAK", "USD/MMK", "USD/LKR", "USD/MVR", "USD/NPR", "USD/BND", "USD/BGN",
    "USD/RON", "USD/HRK", "USD/ISK", "USD/MKD", "USD/ALL", "USD/MDL"
]

# ----------------------------
# PREPARE SYMBOLS
# ----------------------------
logging.info("Preparing Yahoo Finance symbols...")
yahoo_pairs = [p.replace("/", "") + "=X" for p in exness_pairs]

prices_data = []

# ----------------------------
# FETCH DATA FROM YFINANCE
# ----------------------------
logging.info(f"Fetching data for {len(exness_pairs)} forex pairs...")

for pair, yahoo_symbol in zip(exness_pairs, yahoo_pairs):
    try:
        logging.info(f"Processing {pair} ({yahoo_symbol})...")

        ticker = yf.Ticker(yahoo_symbol)
        hist = ticker.history(period="7d", interval="1h")

        if not hist.empty:
            latest_close = hist['Close'].iloc[-1]

            # 1 hour change
            if len(hist) >= 2:
                price_1h_ago = hist['Close'].iloc[-2]
                change_1h = ((latest_close - price_1h_ago) / price_1h_ago) * 100
            else:
                change_1h = None

            # 24 hour change
            price_24h_ago = hist['Close'].iloc[-24] if len(hist) >= 24 else None
            change_24h = ((latest_close - price_24h_ago) / price_24h_ago) * 100 if price_24h_ago else None

            # 7 day change
            price_7d_ago = hist['Close'].iloc[0]
            change_7d = ((latest_close - price_7d_ago) / price_7d_ago) * 100

            logging.info(f"Fetched {pair} → Close: {latest_close:.5f}, 1h: {change_1h}, 24h: {change_24h}, 7d: {change_7d}")

        else:
            latest_close, change_1h, change_24h, change_7d = None, None, None, None
            logging.warning(f"No historical data for {pair}")

        prices_data.append({
            "pair": pair,
            "yahoo_symbol": yahoo_symbol,
            "close_price": latest_close,
            "change_1h": change_1h,
            "change_24h": change_24h,
            "change_7d": change_7d,
            "timestamp_ist": datetime.now(IST)
        })

    except Exception as e:
        logging.error(f"Error fetching {pair}: {e}")
        prices_data.append({
            "pair": pair,
            "yahoo_symbol": yahoo_symbol,
            "close_price": None,
            "change_1h": None,
            "change_24h": None,
            "change_7d": None,
            "error": str(e),
            "timestamp_ist": datetime.now(IST)
        })

# ----------------------------
# STORE IN MONGODB
# ----------------------------
try:
    logging.info("Connecting to MongoDB...")
    client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    logging.info("Dropping old collection...")
    collection.drop()

    logging.info("Inserting updated data into MongoDB...")
    result = collection.insert_many(prices_data)
    logging.info(f"Inserted {len(result.inserted_ids)} documents into MongoDB.")
except Exception as e:
    logging.error(f"Error inserting into MongoDB: {e}")

# ----------------------------
# PRINT FINAL DATAFRAME
# ----------------------------
df = pd.DataFrame(prices_data)
logging.info("Final DataFrame created. Displaying sample rows...")
print(df.head(10))
