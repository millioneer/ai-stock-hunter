import os
import sqlite3
import pandas as pd

DB_URL = os.getenv("DATABASE_URL", "sqlite:///stockhunter.db")
DB_PATH = DB_URL.replace("sqlite:///", "") if DB_URL.startswith("sqlite:///") else "stockhunter.db"

def connect():
    return sqlite3.connect(DB_PATH)

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS companies (
            symbol TEXT PRIMARY KEY, company_name TEXT, sector TEXT, market_cap REAL,
            price REAL, avg_volume REAL, cik TEXT, exchange_name TEXT, updated_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS fundamentals (
            symbol TEXT, report_date TEXT, revenue REAL, gross_profit REAL, cash REAL,
            total_debt REAL, operating_cash_flow REAL, source_mode TEXT,
            PRIMARY KEY(symbol, report_date))""")
        c.execute("""CREATE TABLE IF NOT EXISTS scores (
            symbol TEXT, scored_at TEXT, business_quality_score REAL,
            investment_opportunity_score REAL, revenue_growth_yoy REAL,
            gross_margin REAL, risk_flags TEXT, score_explanation TEXT,
            source_mode TEXT, PRIMARY KEY(symbol, scored_at))""")
        c.execute("""CREATE TABLE IF NOT EXISTS fx_rates (
            rate_date TEXT PRIMARY KEY, usd_eur REAL, source TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS portfolio_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, quantity REAL,
            avg_cost_usd REAL, trade_date TEXT, notes TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, alert_type TEXT,
            message TEXT, created_at TEXT, acknowledged INTEGER DEFAULT 0)""")

def save_companies(df):
    if df.empty: return
    cols = ["symbol","company_name","sector","market_cap","price","avg_volume","cik","exchange_name","updated_at"]
    x = df.copy()
    for col in cols:
        if col not in x: x[col] = None
    with connect() as c:
        x[cols].drop_duplicates("symbol").to_sql("companies", c, if_exists="replace", index=False)

def save_scores(df):
    if df.empty: return
    import datetime
    x = df.copy()
    x["scored_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    cols = ["symbol","scored_at","business_quality_score","investment_opportunity_score",
            "revenue_growth_yoy","gross_margin","risk_flags","score_explanation","source_mode"]
    with connect() as c:
        x[cols].to_sql("scores", c, if_exists="append", index=False)

def load_latest_scores():
    with connect() as c:
        try:
            return pd.read_sql_query("""
                SELECT s.*, c.company_name, c.sector, c.market_cap, c.price, c.avg_volume, c.cik, c.exchange_name
                FROM scores s JOIN companies c ON s.symbol=c.symbol
                WHERE s.scored_at=(SELECT MAX(s2.scored_at) FROM scores s2 WHERE s2.symbol=s.symbol)
            """, c)
        except Exception:
            return pd.DataFrame()
