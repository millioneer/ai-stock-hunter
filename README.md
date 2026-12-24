# AI Stock Hunter — MVP 0.1

Локальный аналитический прототип для поиска growth-компаний США (NASDAQ/NYSE).
Не является торговым роботом и не отправляет ордера.

## Что работает
- Streamlit dashboard, таблица кандидатов и карточка компании.
- Демо-режим на синтетических данных и подключение реального FMP API.
- FMP Stable API: company screener, годовая отчётность.
- Базовые метрики: рост выручки YoY, gross margin, приближённый cash runway.
- Business Quality Score, первичные risk flags.
- SQLite-хранилище рейтингов/компаний.
- Справочный пересчёт USD/EUR через Frankfurter (ECB reference rates).

## Запуск
Python 3.11+ (рекомендуется 3.12).

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Без `FMP_API_KEY` откроется демо-режим. Для реальных данных:
1. Создайте аккаунт/API key в FMP: https://site.financialmodelingprep.com/
2. Внесите ключ в `.env`. Не отправляйте его в чат и не коммитьте в Git.
3. Перезапустите приложение и нажмите «Обновить данные FMP».

## Ограничения MVP
- Скринер ограничен первыми 100 результатами. Production-версия должна обходить все страницы и сохранять security master.
- SEC пока используется как ссылка для проверки, а не как полностью автоматизированный XBRL ingestion.
- Cash runway — грубая оценка по годовому operating cash flow; положительный OCF помечается как условно неограниченный, а не как точное значение.
- Opportunity score пока не рассчитывается: для него нужна полноценная модель fair value и риск/доходность.
- Нет исторического point-in-time backtest; нельзя использовать результаты MVP как доказательство доходности.
- Демо-компании полностью синтетические и не являются реальными ценными бумагами.

## Production-архитектура
FMP + SEC -> ingestion -> нормализация -> PostgreSQL -> scoring/risk engine -> Streamlit.
Таблицы следующего этапа: companies, securities, filings, fundamentals, prices, fx_rates,
scores, score_history, risk_events, portfolio_positions, transactions, alerts, data_lineage.

## Следующие итерации
1. PostgreSQL + SQLAlchemy + Alembic.
2. Полный NASDAQ/NYSE universe, пагинация, корпоративные действия и история тикеров.
3. SEC submissions/XBRL ingestion с корректным User-Agent и ограничением частоты.
4. Исторические FX и total-return цены.
5. Risk engine: dilution, ATM/shelf, reverse split, going concern, аудитор и руководство.
6. Point-in-time backtesting с delisted companies и защитой от survivorship/look-ahead bias.
7. Ежедневный запуск после закрытия рынка США и тихие уведомления по новым событиям.
