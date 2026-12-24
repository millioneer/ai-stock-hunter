
import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(
    page_title="AI Stock Hunter",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 AI STOCK HUNTER")
st.caption("Интеллектуальный мониторинг перспективных компаний")

st.sidebar.header("Настройки")

default_tickers = (
    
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
    "TSM, MELI, SHOP, NU"
)


tickers_input = st.sidebar.text_area(
    "Компании для анализа (тикеры)",
    default_tickers,
    height=130
)

period = st.sidebar.selectbox(
    "Период анализа",
    ["6mo", "1y", "2y", "5y"],
    index=1
)

st.info(
    "Данные Yahoo Finance. Аналитическая оценка "
    "не является рекомендацией покупать акции."
)


def valid(value):
    try:
        return pd.notna(value) and value is not None
    except (TypeError, ValueError):
        return False


def calculate_score(info, history):
    score = 0
    details = {}

    revenue = info.get("revenueGrowth")
    margins = info.get("profitMargins")
    roe = info.get("returnOnEquity")
    debt = info.get("debtToEquity")
    pe = info.get("forwardPE")

    if valid(revenue):
        if revenue > 0.20:
            score += 25
        elif revenue > 0.10:
            score += 18
        elif revenue > 0:
            score += 10
        details["Рост выручки"] = f"{revenue:.1%}"

    if valid(margins):
        if margins > 0.20:
            score += 20
        elif margins > 0.10:
            score += 14
        elif margins > 0:
            score += 7
        details["Рентабельность"] = f"{margins:.1%}"

    if valid(roe):
        if roe > 0.20:
            score += 15
        elif roe > 0.10:
            score += 10
        elif roe > 0:
            score += 5
        details["ROE"] = f"{roe:.1%}"

    if valid(debt):
        if debt < 50:
            score += 15
        elif debt < 100:
            score += 10
        elif debt < 200:
            score += 5
        details["Долг / капитал"] = f"{debt:.1f}"

    if valid(pe):
        if 0 < pe < 25:
            score += 10
        elif 0 < pe < 40:
            score += 6
        details["Forward P/E"] = f"{pe:.1f}"

    if not history.empty:
        prices = history["Close"].dropna()

        if len(prices) >= 2:
            current = prices.iloc[-1]
            old = prices.iloc[0]
            momentum = (current / old - 1) * 100

            if momentum > 20:
                score += 15
            elif momentum > 10:
                score += 10
            elif momentum > 0:
                score += 5

            details["Изменение цены"] = f"{momentum:.1f}%"

            if len(prices) >= 200:
                average = prices.tail(200).mean()
                details["Выше средней 200 дней"] = (
                    "Да" if current > average else "Нет"
                )

    return min(score, 100), details


# Храним результаты между перезапусками Streamlit
if "analysis_results" not in st.session_state:
    st.session_state.analysis_results = pd.DataFrame()

if "analysis_data" not in st.session_state:
    st.session_state.analysis_data = {}


# Запуск анализа
if st.button("🔍 НАЧАТЬ АНАЛИЗ", type="primary"):

    tickers = list(dict.fromkeys(
        t.strip().upper()
        for t in tickers_input.replace("\n", ",").split(",")
        if t.strip()
    ))

    if not tickers:
        st.error("Добавь хотя бы один тикер.")

    else:
        results = []
        analysis_data = {}

        progress = st.progress(0)
        status = st.empty()

        for i, symbol in enumerate(tickers):

            status.write(f"Анализируем {symbol}...")

            try:
                stock = yf.Ticker(symbol)

                try:
                    info = stock.info or {}
                except Exception:
                    info = {}

                history = stock.history(
                    period=period,
                    auto_adjust=True
                )

                if history.empty:
                    st.warning(f"{symbol}: нет данных.")
                    progress.progress((i + 1) / len(tickers))
                    continue

                score, details = calculate_score(
                    info, history
                )

                current_price = float(
                    history["Close"].dropna().iloc[-1]
                )

                company_name = info.get(
                    "longName", symbol
                )

                results.append({
                    "Тикер": symbol,
                    "Компания": company_name,
                    "Цена": round(current_price, 2),
                    "Валюта": info.get("currency", ""),
                    "Оценка": score,
                    "Рост выручки": details.get(
                        "Рост выручки", "Нет данных"
                    ),
                    "Рентабельность": details.get(
                        "Рентабельность", "Нет данных"
                    ),
                    "Изменение цены": details.get(
                        "Изменение цены", "Нет данных"
                    )
                })

                # Сохраняем данные каждой компании
                analysis_data[symbol] = {
                    "info": info,
                    "history": history,
                    "score": score,
                    "details": details
                }

            except Exception as e:
                st.warning(f"{symbol}: ошибка данных ({e})")

            progress.progress((i + 1) / len(tickers))

        status.empty()
        progress.empty()

        if results:
            df = pd.DataFrame(results)
            df = df.sort_values(
                "Оценка", ascending=False
            ).reset_index(drop=True)

            st.session_state.analysis_results = df
            st.session_state.analysis_data = analysis_data

            if (
                st.session_state.get("selected_ticker")
                not in df["Тикер"].tolist()
            ):
                st.session_state.pop("selected_ticker", None)

        else:
            st.session_state.analysis_results = pd.DataFrame()
            st.session_state.analysis_data = {}
            st.error("Не удалось получить данные компаний.")


# Отображение сохранённых результатов
df = st.session_state.analysis_results

if not df.empty:

    st.subheader("🏆 Рейтинг компаний")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("📊 Рейтинг по баллам")

    st.bar_chart(
        df.set_index("Тикер")["Оценка"]
    )

    st.divider()

    st.subheader("🔎 Детальный анализ")

    selected = st.selectbox(
        "Выбери компанию",
        df["Тикер"].tolist(),
        key="selected_ticker"
    )

    # Берём данные из памяти, а не загружаем заново
    data = st.session_state.analysis_data[selected]

    info = data["info"]
    history = data["history"]
    score = data["score"]
    details = data["details"]

    st.metric(
        "Итоговая оценка",
        f"{score}/100"
    )

    st.write(
        "**Компания:**",
        info.get("longName", selected)
    )

    st.write(
        "**Сектор:**",
        info.get("sector", "Нет данных")
    )

    st.write(
        "**Отрасль:**",
        info.get("industry", "Нет данных")
    )

    st.write(
        "**Страна:**",
        info.get("country", "Нет данных")
    )

    st.subheader("📋 Финансовые показатели")
    st.json(details)

    st.subheader("📈 График акций")
    st.line_chart(history["Close"])

    csv = df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        "📥 Скачать результаты CSV",
        csv,
        "ai_stock_hunter.csv",
        "text/csv"
    )

else:
    st.write(
        "Нажми «НАЧАТЬ АНАЛИЗ», чтобы загрузить рейтинг компаний."
    )

st.divider()

st.caption(
    "AI Stock Hunter | Аналитический инструмент. "
    "Данные могут быть задержаны или неполны."
)
