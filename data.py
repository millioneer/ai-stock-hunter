
import streamlit as st
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(
    page_title="AI Stock Hunter",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 AI STOCK HUNTER")
st.caption("Интеллектуальный мониторинг перспективных компаний")

st.sidebar.header("Настройки")

default_tickers = (
    "NVDA, MSFT, AMZN, GOOGL, META, AVGO, "
    "TSM, ASML, MELI, SHOP, CRWD, PLTR"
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
    "Данные поступают из Yahoo Finance. "
    "Оценка является аналитическим ориентиром, "
    "а не рекомендацией покупать акции."
)


def calculate_score(info, history):
    score = 0
    details = {}

    revenue = info.get("revenueGrowth")
    margins = info.get("profitMargins")
    roe = info.get("returnOnEquity")
    debt = info.get("debtToEquity")
    pe = info.get("forwardPE")

    if revenue is not None:
        if revenue > 0.20:
            score += 25
        elif revenue > 0.10:
            score += 18
        elif revenue > 0:
            score += 10
        details["Рост выручки"] = f"{revenue:.1%}"

    if margins is not None:
        if margins > 0.20:
            score += 20
        elif margins > 0.10:
            score += 14
        elif margins > 0:
            score += 7
        details["Рентабельность"] = f"{margins:.1%}"

    if roe is not None:
        if roe > 0.20:
            score += 15
        elif roe > 0.10:
            score += 10
        elif roe > 0:
            score += 5
        details["ROE"] = f"{roe:.1%}"

    if debt is not None:
        if debt < 50:
            score += 15
        elif debt < 100:
            score += 10
        elif debt < 200:
            score += 5
        details["Долг / капитал"] = f"{debt:.1f}"

    if pe is not None:
        if 0 < pe < 25:
            score += 10
        elif 0 < pe < 40:
            score += 6
        details["Forward P/E"] = f"{pe:.1f}"

    if not history.empty and len(history) >= 2:
        price = history["Close"]
        current = price.iloc[-1]
        old = price.iloc[0]

        momentum = (current / old - 1) * 100

        if momentum > 20:
            score += 15
        elif momentum > 10:
            score += 10
        elif momentum > 0:
            score += 5

        details["Изменение цены"] = f"{momentum:.1f}%"

        if len(price) >= 200:
            average = price.tail(200).mean()
            details["Выше средней 200 дней"] = (
                "Да" if current > average else "Нет"
            )

    return min(score, 100), details


if st.button("🔍 НАЧАТЬ АНАЛИЗ", type="primary"):

    tickers = [
        t.strip().upper()
        for t in tickers_input.replace("\n", ",").split(",")
        if t.strip()
    ]

    if not tickers:
        st.error("Добавь хотя бы один тикер.")
    else:
        results = []
        progress = st.progress(0)
        status = st.empty()

        for i, symbol in enumerate(tickers):
            status.write(f"Анализируем {symbol}...")

            try:
                stock = yf.Ticker(symbol)
                info = stock.info or {}

                history = stock.history(
                    period=period,
                    auto_adjust=True
                )

                if history.empty:
                    continue

                score, details = calculate_score(
                    info, history
                )

                current_price = float(
                    history["Close"].iloc[-1]
                )

                results.append({
                    "Тикер": symbol,
                    "Компания": info.get(
                        "longName", symbol
                    ),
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

            except Exception as e:
                st.warning(
                    f"{symbol}: данные недоступны ({e})"
                )

            progress.progress((i + 1) / len(tickers))

        status.empty()

        if results:
            df = pd.DataFrame(results)
            df = df.sort_values(
                "Оценка", ascending=False
            )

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

            st.subheader("🔎 Детальный анализ")

            selected = st.selectbox(
                "Выбери компанию",
                df["Тикер"].tolist()
            )

            stock = yf.Ticker(selected)
            info = stock.info or {}

            history = stock.history(
                period=period,
                auto_adjust=True
            )

            score, details = calculate_score(
                info, history
            )

            st.metric(
                "Итоговая оценка",
                f"{score}/100"
            )

            st.write(
                "Компания:",
                info.get("longName", selected)
            )

            st.write(
                "Сектор:",
                info.get("sector", "Нет данных")
            )

            st.write(
                "Отрасль:",
                info.get("industry", "Нет данных")
            )

            st.write("Финансовые показатели:")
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
            st.error(
                "Не удалось получить данные. "
                "Попробуй позже или проверь тикеры."
            )

st.divider()
st.caption(
    "AI Stock Hunter | Аналитический инструмент. "
    "Рыночные данные могут быть задержаны или неполны."
)

