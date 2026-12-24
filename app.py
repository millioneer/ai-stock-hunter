
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(
    page_title="AI Stock Hunter",
    page_icon="📈",
    layout="wide"
)

st.title("🌍 AI Stock Hunter")
st.caption("Global Growth Scanner | Investment horizon: 3–5 years")

# --------------------------------------------------
# COMPANY LIST
# --------------------------------------------------

default_tickers = (
    # USA
    "NVDA, MSFT, AMZN, GOOGL, META, AVGO, "
    "AMD, ARM, PLTR, CRWD, NOW, SNOW, "

    # Europe
    "SAP.DE, SIE.DE, MC.PA, OR.PA, "
    "ASML.AS, AZN.L, RHM.DE, NESN.SW, "
    "NOVO-B.CO, "

    # China and Hong Kong
    "0700.HK, 9988.HK, 1810.HK, 3690.HK, "

    # Japan
    "7203.T, 6758.T, 8035.T, "

    # South Korea and Taiwan
    "005930.KS, 000660.KS, 2330.TW, "

    # India
    "RELIANCE.NS, TCS.NS, INFY.NS, "

    # Australia and Canada
    "CSL.AX, WTC.AX, CSU.TO, CNR.TO, "

    # Other international growth companies
    "MELI, SHOP, NU"
)

# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.header("⚙️ Scanner settings")

ticker_text = st.sidebar.text_area(
    "Companies to analyse",
    value=default_tickers,
    height=180
)

period = st.sidebar.selectbox(
    "Analysis period",
    ["6mo", "1y", "2y", "5y"],
    index=2
)

max_companies = st.sidebar.slider(
    "Maximum companies",
    min_value=5,
    max_value=100,
    value=40
)

st.sidebar.caption(
    "Data source: Yahoo Finance. "
    "Coverage and availability vary by market."
)

# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def safe_number(value):
    try:
        if value is None:
            return None
        value = float(value)
        if pd.isna(value):
            return None
        return value
    except (TypeError, ValueError):
        return None


def calculate_score(info, history):
    scores = {
        "Growth": 0,
        "Quality": 0,
        "Financial strength": 0,
        "Valuation": 0,
        "Momentum": 0
    }

    coverage = 0

    revenue_growth = safe_number(
        info.get("revenueGrowth")
    )
    earnings_growth = safe_number(
        info.get("earningsGrowth")
    )
    profit_margin = safe_number(
        info.get("profitMargins")
    )
    roe = safe_number(
        info.get("returnOnEquity")
    )
    debt = safe_number(
        info.get("debtToEquity")
    )
    current_ratio = safe_number(
        info.get("currentRatio")
    )
    pe = safe_number(
        info.get("forwardPE")
    )
    peg = safe_number(
        info.get("pegRatio")
    )
    fcf = safe_number(
        info.get("freeCashflow")
    )

    # GROWTH: 25 points
    if revenue_growth is not None:
        coverage += 1
        if revenue_growth >= 0.30:
            scores["Growth"] += 15
        elif revenue_growth >= 0.20:
            scores["Growth"] += 12
        elif revenue_growth >= 0.10:
            scores["Growth"] += 8
        elif revenue_growth > 0:
            scores["Growth"] += 4

    if earnings_growth is not None:
        coverage += 1
        if earnings_growth >= 0.30:
            scores["Growth"] += 10
        elif earnings_growth >= 0.15:
            scores["Growth"] += 7
        elif earnings_growth > 0:
            scores["Growth"] += 4

    # QUALITY: 25 points
    if profit_margin is not None:
        coverage += 1
        if profit_margin >= 0.25:
            scores["Quality"] += 12
        elif profit_margin >= 0.15:
            scores["Quality"] += 9
        elif profit_margin >= 0.08:
            scores["Quality"] += 6
        elif profit_margin > 0:
            scores["Quality"] += 3

    if roe is not None:
        coverage += 1
        if roe >= 0.25:
            scores["Quality"] += 8
        elif roe >= 0.15:
            scores["Quality"] += 6
        elif roe >= 0.08:
            scores["Quality"] += 3

    if fcf is not None:
        coverage += 1
        if fcf > 0:
            scores["Quality"] += 5

    # FINANCIAL STRENGTH: 20 points
    if debt is not None:
        coverage += 1
        if debt <= 30:
            scores["Financial strength"] += 12
        elif debt <= 60:
            scores["Financial strength"] += 9
        elif debt <= 100:
            scores["Financial strength"] += 6
        elif debt <= 150:
            scores["Financial strength"] += 3

    if current_ratio is not None:
        coverage += 1
        if current_ratio >= 2:
            scores["Financial strength"] += 8
        elif current_ratio >= 1.5:
            scores["Financial strength"] += 6
        elif current_ratio >= 1:
            scores["Financial strength"] += 3

    # VALUATION: 20 points
    if peg is not None and peg > 0:
        coverage += 1
        if peg <= 1:
            scores["Valuation"] += 12
        elif peg <= 1.5:
            scores["Valuation"] += 9
        elif peg <= 2:
            scores["Valuation"] += 6
        elif peg <= 3:
            scores["Valuation"] += 3

    if pe is not None and pe > 0:
        coverage += 1
        if pe <= 15:
            scores["Valuation"] += 8
        elif pe <= 22:
            scores["Valuation"] += 6
        elif pe <= 30:
            scores["Valuation"] += 4
        elif pe <= 40:
            scores["Valuation"] += 2

    # MOMENTUM: 10 points
    if history is not None and not history.empty:
        close = history["Close"].dropna()

        if len(close) >= 2:
            coverage += 1
            change = (
                close.iloc[-1] / close.iloc[0] - 1
            )

            if change >= 0.30:
                scores["Momentum"] += 10
            elif change >= 0.15:
                scores["Momentum"] += 8
            elif change > 0:
                scores["Momentum"] += 5
            elif change > -0.15:
                scores["Momentum"] += 2

    total = sum(scores.values())

    return total, scores, coverage


def analyse_company(symbol, period):
    try:
        stock = yf.Ticker(symbol)
        info = stock.info
        history = stock.history(period=period)

        if history is None or history.empty:
            return None

        total, scores, coverage = calculate_score(
            info, history
        )

        close = history["Close"].dropna()

        if close.empty:
            return None

        current_price = safe_number(close.iloc[-1])

        previous_price = safe_number(close.iloc[0])

        change = None
        if previous_price and current_price:
            change = (
                current_price / previous_price - 1
            ) * 100

        return {
            "Ticker": symbol,
            "Company": info.get("longName")
                       or info.get("shortName")
                       or symbol,
            "Score": total,
            "Coverage": coverage,
            "Price": current_price,
            "Change %": change,
            "Currency": info.get("currency", ""),
            "Sector": info.get("sector", "Unknown"),
            "Revenue growth": safe_number(
                info.get("revenueGrowth")
            ),
            "Profit margin": safe_number(
                info.get("profitMargins")
            ),
            "ROE": safe_number(
                info.get("returnOnEquity")
            ),
            "Debt/equity": safe_number(
                info.get("debtToEquity")
            ),
            "Forward P/E": safe_number(
                info.get("forwardPE")
            ),
            "PEG": safe_number(
                info.get("pegRatio")
            ),
            "Free cash flow": safe_number(
                info.get("freeCashflow")
            ),
            "History": history,
            "Scores": scores,
            "Info": info
        }

    except Exception:
        return None


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = []

if "analysis_data" not in st.session_state:
    st.session_state.analysis_data = {}


# --------------------------------------------------
# RUN SCANNER
# --------------------------------------------------

if st.button("🔍 НАЧАТЬ АНАЛИЗ", type="primary"):

    tickers = [
        x.strip().upper()
        for x in ticker_text.replace("\n", ",").split(",")
        if x.strip()
    ]

    tickers = list(dict.fromkeys(tickers))
    tickers = tickers[:max_companies]

    if not tickers:
        st.warning("Добавь хотя бы один тикер.")
    else:
        results = []
        details = {}

        progress = st.progress(0)
        status = st.empty()

        for index, symbol in enumerate(tickers):
            status.write(
                f"Проверяю {symbol} "
                f"({index + 1}/{len(tickers)})..."
            )

            data = analyse_company(symbol, period)

            if data is not None:
                results.append({
                    "Ticker": data["Ticker"],
                    "Company": data["Company"],
                    "Score": data["Score"],
                    "Coverage": data["Coverage"],
                    "Price": data["Price"],
                    "Change %": data["Change %"],
                    "Currency": data["Currency"],
                    "Sector": data["Sector"]
                })

                details[symbol] = data

            progress.progress(
                (index + 1) / len(tickers)
            )

        results = sorted(
            results,
            key=lambda x: x["Score"],
            reverse=True
        )

        st.session_state.analysis_results = results
        st.session_state.analysis_data = details

        status.success(
            f"Готово! Успешно проверено: {len(results)} компаний."
        )


# --------------------------------------------------
# RESULTS
# --------------------------------------------------

results = st.session_state.analysis_results
details = st.session_state.analysis_data

if results:

    st.divider()
    st.subheader("🏆 Рейтинг компаний")

    df = pd.DataFrame(results)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    # TOP 10 CHART
    st.subheader("📊 ТОП-10 компаний")

    top10 = df.head(10)

    fig = px.bar(
        top10,
        x="Ticker",
        y="Score",
        color="Score",
        text="Score",
        title="AI Stock Hunter — Company Ranking"
    )

    fig.update_layout(
        yaxis_range=[0, 100]
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # CSV DOWNLOAD
    csv = df.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
        "⬇️ Скачать рейтинг CSV",
        data=csv,
        file_name="ai_stock_hunter_results.csv",
        mime="text/csv"
    )

    # COMPANY DETAILS
    st.divider()
    st.subheader("🔬 Подробный анализ компании")

    selected_ticker = st.selectbox(
        "Выбери компанию",
        options=[x["Ticker"] for x in results],
        key="selected_ticker"
    )

    if selected_ticker in details:

        item = details[selected_ticker]

        st.subheader(item["Company"])

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Общий балл",
            f'{item["Score"]}/100'
        )

        col2.metric(
            "Цена",
            f'{item["Price"]:.2f} {item["Currency"]}'
            if item["Price"] is not None
            else "Нет данных"
        )

        col3.metric(
            "Изменение за период",
            f'{item["Change %"]:.2f}%'
            if item["Change %"] is not None
            else "Нет данных"
        )

        st.markdown("### Оценка по категориям")

        score_df = pd.DataFrame({
            "Категория": list(item["Scores"].keys()),
            "Баллы": list(item["Scores"].values())
        })

        score_fig = px.bar(
            score_df,
            x="Категория",
            y="Баллы",
            text="Баллы",
            title="Структура оценки"
        )

        st.plotly_chart(
            score_fig,
            use_container_width=True
        )

        st.markdown("### Основные показатели")

        def percent(value):
            return (
                f"{value * 100:.1f}%"
                if value is not None
                else "Нет данных"
            )

        metrics = {
            "Рост выручки": percent(item["Revenue growth"]),
            "Рентабельность": percent(item["Profit margin"]),
            "ROE": percent(item["ROE"]),
            "Долг / капитал": (
                f'{item["Debt/equity"]:.1f}'
                if item["Debt/equity"] is not None
                else "Нет данных"
            ),
            "Forward P/E": (
                f'{item["Forward P/E"]:.1f}'
                if item["Forward P/E"] is not None
                else "Нет данных"
            ),
            "PEG": (
                f'{item["PEG"]:.2f}'
                if item["PEG"] is not None
                else "Нет данных"
            ),
            "Free cash flow": (
                f'{item["Free cash flow"]:,.0f} '
                f'{item["Currency"]}'
                if item["Free cash flow"] is not None
                else "Нет данных"
            )
        }

        st.table(
            pd.DataFrame(
                metrics.items(),
                columns=["Показатель", "Значение"]
            )
        )

        st.markdown("### 📈 Динамика цены")

        history = item["History"].reset_index()

        date_column = (
            "Date"
            if "Date" in history.columns
            else "Datetime"
        )

        if date_column in history.columns:
            chart = px.line(
                history,
                x=date_column,
                y="Close",
                title=f'{item["Ticker"]} — Price history'
            )

            st.plotly_chart(
                chart,
                use_container_width=True
            )

        st.caption(
            f'Доступность показателей: '
            f'{item["Coverage"]}/9. '
            "Недостающие данные не считаются положительными."
        )

    st.divider()

    st.caption(
        "Важно: это количественный скрининг, а не персональная "
        "инвестиционная рекомендация. Данные Yahoo Finance могут "
        "быть неполными или задержанными. Проверяй отчётность "
        "компаний перед принятием решений."
    )

else:
    st.info(
        "Нажми «НАЧАТЬ АНАЛИЗ», чтобы проверить компании."
    )

st.caption(
    "AI Stock Hunter | Updated: "
    + datetime.now().strftime("%d.%m.%Y %H:%M")
)
