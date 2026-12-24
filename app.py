import os
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from stockhunter.data import load_demo_data, refresh_from_fmp, get_fx_usd_eur
from stockhunter.db import init_db, save_companies, save_scores, load_latest_scores
from stockhunter.scoring import score_universe

load_dotenv()
st.set_page_config(page_title="AI Stock Hunter", page_icon="🛰️", layout="wide")
init_db()
st.title("🛰️ AI Stock Hunter")
st.caption("US Small Cap Growth · NASDAQ / NYSE · Base currency: EUR · Research only")

api_key = os.getenv("FMP_API_KEY", "").strip()
with st.sidebar:
    st.header("Параметры скринера")
    min_cap = st.number_input("Мин. капитализация, $", value=300_000_000, step=50_000_000)
    max_cap = st.number_input("Макс. капитализация, $", value=2_000_000_000, step=100_000_000)
    st.write("Режим:", "**FMP API**" if api_key else "**Демо — синтетические данные**")
    refresh = st.button("Обновить данные FMP", disabled=not bool(api_key), use_container_width=True)
    demo = st.button("Загрузить демо-данные", use_container_width=True)

if refresh:
    with st.spinner("Загружаю компании и отчётность из FMP..."):
        try:
            df = refresh_from_fmp(api_key, int(min_cap), int(max_cap), limit=100)
            df = score_universe(df)
            save_companies(df)
            save_scores(df)
            st.success(f"Обновлено компаний: {len(df)}")
        except Exception as e:
            st.error(f"Ошибка FMP: {e}")

if demo or not api_key:
    df = score_universe(load_demo_data())
    save_companies(df)
    save_scores(df)
else:
    df = load_latest_scores()
    if df.empty:
        st.info("Нажмите «Обновить данные FMP», чтобы загрузить реальные данные.")
        df = score_universe(load_demo_data())

fx = get_fx_usd_eur()
c1, c2, c3, c4 = st.columns(4)
c1.metric("Компаний", f"{len(df):,}")
c2.metric("Средний Business Quality", f"{df.business_quality_score.mean():.0f}/100" if len(df) else "—")
c3.metric("Кандидаты ≥ 70", int((df.business_quality_score >= 70).sum()) if len(df) else 0)
c4.metric("USD → EUR", f"{fx:.4f}" if fx else "н/д")

st.subheader("Кандидаты")
if len(df):
    view = df.copy()
    view["Market Cap (€bn)"] = view.market_cap * fx / 1e9 if fx else None
    view["Revenue Growth (%)"] = view.revenue_growth_yoy * 100
    view["Gross Margin (%)"] = view.gross_margin * 100
    view = view.sort_values("business_quality_score", ascending=False)
    sectors = ["Все"] + sorted([s for s in view.sector.dropna().unique() if s])
    sector = st.selectbox("Сектор", sectors)
    if sector != "Все":
        view = view[view.sector == sector]
    st.dataframe(view[["symbol", "company_name", "sector", "Market Cap (€bn)",
                       "Revenue Growth (%)", "Gross Margin (%)", "business_quality_score",
                       "risk_flags", "source_mode"]], use_container_width=True, hide_index=True,
                 column_config={"business_quality_score": st.column_config.ProgressColumn(
                     "Business Quality", min_value=0, max_value=100)})
    symbol = st.selectbox("Карточка компании", view.symbol.tolist())
    row = view[view.symbol == symbol].iloc[0]
    st.markdown(f"### {row.company_name} ({symbol})")
    a, b, c = st.columns(3)
    a.metric("Business Quality", f"{row.business_quality_score:.0f}/100")
    b.metric("Рост выручки YoY", f"{row.revenue_growth_yoy*100:.1f}%" if pd.notna(row.revenue_growth_yoy) else "н/д")
    c.metric("Gross margin", f"{row.gross_margin*100:.1f}%" if pd.notna(row.gross_margin) else "н/д")
    st.write("**Объяснение:**", row.score_explanation)
    st.write("**Проверки риска:**", row.risk_flags)
    cik = row.get("cik")
    if pd.notna(cik) and str(cik) not in ("", "None"):
        st.link_button("Проверить раскрытия SEC", f"https://www.sec.gov/edgar/browse/?CIK={str(cik).split('.')[0]}")
    st.caption("Investment Opportunity Score пока намеренно не рассчитывается: необходима полноценная оценка fair value.")
else:
    st.warning("Нет данных.")
st.divider()
st.caption("Баллы — фильтр для дальнейшего исследования, не прогноз доходности и не команда купить.")
