# Tinkoff Invest API

Агрегатор данных Тинькофф Инвестиции с кешированием.

## Setup

```bash
pip install -r requirements.txt
docker run -d -p 6379:6379 redis:alpine
```

`.env`:
```
TINKOFF_TOKEN=xxx
REDIS_URL=redis://localhost:6379
```

```bash
uvicorn main:app --reload
```

Токен: https://www.tinkoff.ru/invest/settings/api/

## Cache TTL

- instruments: 1h
- quotes: 10s
- candles: 60s

## Endpoints

Instruments:
- GET /instruments/shares
- GET /instruments/bonds
- GET /instruments/etfs
- GET /instruments/search?q=sber
- GET /instruments/{figi}

Quotes:
- GET /quotes/{figi}
- GET /quotes/ticker/{ticker}

Candles:
- GET /candles/{figi}?interval=hour&days=7

Portfolio:
- GET /accounts
- GET /portfolio/{account_id}

Cache:
- POST /cache/clear?pattern=*
- GET /health
