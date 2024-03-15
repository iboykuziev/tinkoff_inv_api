from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from schemas import (
    Instrument, Quote, CandlesResponse, CandleInterval,
    Portfolio, SearchResult
)
from tinkoff_client import TinkoffService
from cache import get_redis, delete_cached

app = FastAPI(title="Tinkoff API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"status": "ok"}


@app.get("/health")
async def health():
    try:
        r = await get_redis()
        await r.ping()
        return {"status": "ok", "redis": "connected"}
    except Exception as e:
        return {"status": "degraded", "redis": str(e)}


@app.get("/instruments/shares", response_model=List[Instrument])
async def get_shares(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    shares = await TinkoffService.get_shares()
    return shares[offset:offset + limit]


@app.get("/instruments/bonds", response_model=List[Instrument])
async def get_bonds(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    bonds = await TinkoffService.get_bonds()
    return bonds[offset:offset + limit]


@app.get("/instruments/etfs", response_model=List[Instrument])
async def get_etfs(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    etfs = await TinkoffService.get_etfs()
    return etfs[offset:offset + limit]


@app.get("/instruments/search", response_model=SearchResult)
async def search_instruments(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100)
):
    return await TinkoffService.search(q, limit)


@app.get("/instruments/{figi}", response_model=Instrument)
async def get_instrument(figi: str):
    instrument = await TinkoffService.get_instrument_by_figi(figi)
    if not instrument:
        raise HTTPException(status_code=404, detail="Instrument not found")
    return instrument


@app.get("/quotes/{figi}", response_model=Quote)
async def get_quote(figi: str):
    quote = await TinkoffService.get_quote(figi)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    return quote


@app.get("/quotes/ticker/{ticker}", response_model=Quote)
async def get_quote_by_ticker(ticker: str):
    instrument = await TinkoffService.get_instrument_by_ticker(ticker)
    if not instrument:
        raise HTTPException(status_code=404, detail="Ticker not found")
    
    quote = await TinkoffService.get_quote(instrument.figi)
    if not quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    return quote


@app.get("/candles/{figi}", response_model=CandlesResponse)
async def get_candles(
    figi: str,
    interval: CandleInterval = Query(CandleInterval.HOUR),
    days: int = Query(7, ge=1, le=365)
):
    candles = await TinkoffService.get_candles(figi, interval.value, days)
    if not candles:
        raise HTTPException(status_code=404, detail="Candles not found")
    return candles


@app.get("/accounts")
async def get_accounts():
    accounts = await TinkoffService.get_accounts()
    return {"accounts": accounts}


@app.get("/portfolio/{account_id}", response_model=Portfolio)
async def get_portfolio(account_id: str):
    portfolio = await TinkoffService.get_portfolio(account_id)
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio


@app.post("/cache/clear")
async def clear_cache(pattern: str = Query("*")):
    await delete_cached(pattern)
    return {"status": "ok", "pattern": pattern}
