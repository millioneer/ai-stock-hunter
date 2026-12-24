import requests
import pandas as pd
import datetime as dt

BASE = "https://financialmodelingprep.com/stable"

def get(path, params, api_key):
    p = dict(params)
    p["apikey"] = api_key
    response = requests.get(f"{BASE}/{path}", params=p, timeout=30)
    response.raise_for_status()
    data = response.json()
    if isinstance(data, dict) and data.get("Error Message"):
        raise RuntimeError(data["Error Message"])
    return data if isinstance(data, list) else []

def refresh_from_fmp(api_key, min_cap, max_cap, limit=100):
    raw = get("company-screener", {
        "marketCapMoreThan": min_cap, "marketCapLowerThan": max_cap,
        "priceMoreThan": 3, "isActivelyTrading": "true",
        "exchange": "NASDAQ,NYSE", "limit": limit, "page": 0
    }, api_key)
    rows = []
    for item in raw:
        symbol = item.get("symbol")
        if symbol:
            rows.append({
                "symbol": symbol, "company_name": item.get("companyName") or item.get("company"),
                "sector": item.get("sector"), "market_cap": item.get("marketCap"),
                "price": item.get("price"), "avg_volume": item.get("avgVolume"),
                "cik": item.get("cik"), "exchange_name": item.get("exchangeShortName") or item.get("exchange"),
                "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "source_mode": "FMP"
            })
    df = pd.DataFrame(rows)
    if df.empty: return df
    fundamentals = []
    for _, row in df.iterrows():
        symbol = row["symbol"]
        try:
            inc = get("income-statement", {"symbol":symbol,"period":"annual","limit":2}, api_key)
            bal = get("balance-sheet-statement", {"symbol":symbol,"period":"annual","limit":1}, api_key)
            cf = get("cash-flow-statement", {"symbol":symbol,"period":"annual","limit":1}, api_key)
            inc = sorted(inc, key=lambda z: z.get("date",""), reverse=True)
            newest = inc[0] if inc else {}
            prior = inc[1] if len(inc) > 1 else {}
            revenue, prev = newest.get("revenue"), prior.get("revenue")
            growth = revenue / prev - 1 if revenue and prev else None
            gp = newest.get("grossProfit")
            gm = gp / revenue if gp is not None and revenue else None
            cash = (bal[0].get("cashAndCashEquivalents") or bal[0].get("cashAndShortTermInvestments")) if bal else None
            debt = bal[0].get("totalDebt") if bal else None
            ocf = cf[0].get("operatingCashFlow") if cf else None
            runway = cash / (-ocf) * 12 if cash and ocf and ocf < 0 else (999 if cash and ocf and ocf >= 0 else None)
            fundamentals.append({"symbol":symbol,"revenue_growth_yoy":growth,"gross_margin":gm,
                                 "cash_runway_months":runway,"cash":cash,"total_debt":debt,"source_mode":"FMP"})
        except Exception:
            fundamentals.append({"symbol":symbol,"revenue_growth_yoy":None,"gross_margin":None,
                                 "cash_runway_months":None,"source_mode":"FMP"})
    return df.merge(pd.DataFrame(fundamentals), on="symbol", how="left")

def get_fx_usd_eur():
    try:
        r = requests.get("https://api.frankfurter.app/latest", params={"from":"USD","to":"EUR"}, timeout=10)
        r.raise_for_status()
        return float(r.json()["rates"]["EUR"])
    except Exception:
        return None

def load_demo_data():
    # Synthetic demo securities: never confuse these with real tickers.
    rows = [
        ["DEMO1","Northstar Robotics (DEMO)","Industrials",850e6,18.4,1800000,.34,.48,28,180e6,90e6],
        ["DEMO2","Vertex BioSystems (DEMO)","Healthcare",1.2e9,12.1,2100000,.62,.31,17,120e6,210e6],
        ["DEMO3","CloudForge Software (DEMO)","Technology",1.7e9,26.8,1300000,.22,.79,40,250e6,50e6],
        ["DEMO4","GreenGrid Storage (DEMO)","Energy",420e6,7.2,900000,.12,.24,9,25e6,140e6],
        ["DEMO5","AeroSense Analytics (DEMO)","Technology",610e6,9.5,1100000,.41,.57,22,85e6,20e6],
        ["DEMO6","MedNova Devices (DEMO)","Healthcare",1.9e9,31,1500000,.16,.63,30,220e6,70e6],
        ["DEMO7","QuantumFleet Systems (DEMO)","Industrials",780e6,14.6,1250000,.28,.39,15,75e6,95e6],
        ["DEMO8","RetailLoop Commerce (DEMO)","Consumer Cyclical",350e6,4.2,700000,-.04,.26,6,15e6,85e6],
    ]
    return pd.DataFrame(rows, columns=["symbol","company_name","sector","market_cap","price","avg_volume",
                                      "revenue_growth_yoy","gross_margin","cash_runway_months","cash","total_debt"]).assign(
        source_mode="SYNTHETIC DEMO", cik=None, exchange_name="DEMO",
        updated_at=dt.datetime.now(dt.timezone.utc).isoformat())
