from datetime import datetime, timedelta
from typing import List, Optional
from decimal import Decimal

from tinkoff.invest import AsyncClient, CandleInterval as TinkoffInterval
from tinkoff.invest.utils import quotation_to_decimal

from config import settings
from schemas import (
    Instrument, InstrumentType, Quote, Candle, 
    CandlesResponse, Portfolio, PortfolioPosition, SearchResult
)
from cache import cached


INTERVAL_MAP = {
    "1min": TinkoffInterval.CANDLE_INTERVAL_1_MIN,
    "5min": TinkoffInterval.CANDLE_INTERVAL_5_MIN,
    "15min": TinkoffInterval.CANDLE_INTERVAL_15_MIN,
    "hour": TinkoffInterval.CANDLE_INTERVAL_HOUR,
    "day": TinkoffInterval.CANDLE_INTERVAL_DAY,
    "week": TinkoffInterval.CANDLE_INTERVAL_WEEK,
    "month": TinkoffInterval.CANDLE_INTERVAL_MONTH,
}


def quotation_to_float(q) -> float:
    if q is None:
        return 0.0
    return float(quotation_to_decimal(q))


class TinkoffService:
    
    @staticmethod
    @cached("instruments:shares", settings.cache_ttl_instruments)
    async def get_shares() -> List[dict]:
        async with AsyncClient(settings.tinkoff_token) as client:
            response = await client.instruments.shares()
            return [
                Instrument(
                    figi=s.figi,
                    ticker=s.ticker,
                    name=s.name,
                    type=InstrumentType.SHARE,
                    currency=s.currency,
                    lot=s.lot,
                    country=s.country_of_risk,
                    sector=s.sector,
                    exchange=s.exchange
                ).model_dump()
                for s in response.instruments
                if s.api_trade_available_flag
            ]

    @staticmethod
    @cached("instruments:bonds", settings.cache_ttl_instruments)
    async def get_bonds() -> List[dict]:
        async with AsyncClient(settings.tinkoff_token) as client:
            response = await client.instruments.bonds()
            return [
                Instrument(
                    figi=b.figi,
                    ticker=b.ticker,
                    name=b.name,
                    type=InstrumentType.BOND,
                    currency=b.currency,
                    lot=b.lot,
                    country=b.country_of_risk,
                    exchange=b.exchange
                ).model_dump()
                for b in response.instruments
                if b.api_trade_available_flag
            ][:100]

    @staticmethod
    @cached("instruments:etfs", settings.cache_ttl_instruments)
    async def get_etfs() -> List[dict]:
        async with AsyncClient(settings.tinkoff_token) as client:
            response = await client.instruments.etfs()
            return [
                Instrument(
                    figi=e.figi,
                    ticker=e.ticker,
                    name=e.name,
                    type=InstrumentType.ETF,
                    currency=e.currency,
                    lot=e.lot,
                    country=e.country_of_risk,
                    exchange=e.exchange
                ).model_dump()
                for e in response.instruments
                if e.api_trade_available_flag
            ]

    @staticmethod
    async def get_instrument_by_ticker(ticker: str) -> Optional[Instrument]:
        async with AsyncClient(settings.tinkoff_token) as client:
            try:
                response = await client.instruments.find_instrument(query=ticker)
                for inst in response.instruments:
                    if inst.ticker.upper() == ticker.upper():
                        return Instrument(
                            figi=inst.figi,
                            ticker=inst.ticker,
                            name=inst.name,
                            type=InstrumentType.SHARE,
                            currency="rub",
                            lot=1
                        )
            except Exception:
                pass
        return None

    @staticmethod
    async def get_instrument_by_figi(figi: str) -> Optional[Instrument]:
        async with AsyncClient(settings.tinkoff_token) as client:
            try:
                response = await client.instruments.get_instrument_by(
                    id_type=1, id=figi
                )
                inst = response.instrument
                return Instrument(
                    figi=inst.figi,
                    ticker=inst.ticker,
                    name=inst.name,
                    type=InstrumentType.SHARE,
                    currency=inst.currency,
                    lot=inst.lot,
                    country=inst.country_of_risk,
                    exchange=inst.exchange
                )
            except Exception:
                pass
        return None

    @staticmethod
    @cached("quote", settings.cache_ttl_quotes)
    async def get_quote(figi: str) -> Optional[dict]:
        async with AsyncClient(settings.tinkoff_token) as client:
            try:
                response = await client.market_data.get_last_prices(figi=[figi])
                if not response.last_prices:
                    return None
                
                price_data = response.last_prices[0]
                price = quotation_to_float(price_data.price)
                
                instrument = await TinkoffService.get_instrument_by_figi(figi)
                ticker = instrument.ticker if instrument else figi
                currency = instrument.currency if instrument else "rub"
                
                close_response = await client.market_data.get_close_prices(
                    instruments=[{"instrument_id": figi}]
                )
                
                prev_close = price
                if close_response.close_prices:
                    prev_close = quotation_to_float(close_response.close_prices[0].price)
                
                change = ((price - prev_close) / prev_close * 100) if prev_close else 0
                
                return Quote(
                    figi=figi,
                    ticker=ticker,
                    price=price,
                    currency=currency,
                    change_percent=round(change, 2),
                    updated_at=datetime.utcnow()
                ).model_dump()
            except Exception:
                return None

    @staticmethod
    @cached("candles", settings.cache_ttl_candles)
    async def get_candles(figi: str, interval: str, days: int = 7) -> Optional[dict]:
        async with AsyncClient(settings.tinkoff_token) as client:
            try:
                ti = INTERVAL_MAP.get(interval, TinkoffInterval.CANDLE_INTERVAL_HOUR)
                now = datetime.utcnow()
                from_date = now - timedelta(days=days)
                
                response = await client.market_data.get_candles(
                    figi=figi,
                    from_=from_date,
                    to=now,
                    interval=ti
                )
                
                instrument = await TinkoffService.get_instrument_by_figi(figi)
                ticker = instrument.ticker if instrument else figi
                
                candles = [
                    Candle(
                        open=quotation_to_float(c.open),
                        high=quotation_to_float(c.high),
                        low=quotation_to_float(c.low),
                        close=quotation_to_float(c.close),
                        volume=c.volume,
                        time=c.time
                    ).model_dump()
                    for c in response.candles
                ]
                
                return CandlesResponse(
                    figi=figi,
                    ticker=ticker,
                    candles=candles
                ).model_dump()
            except Exception:
                return None

    @staticmethod
    async def search(query: str, limit: int = 20) -> SearchResult:
        async with AsyncClient(settings.tinkoff_token) as client:
            response = await client.instruments.find_instrument(query=query)
            instruments = [
                Instrument(
                    figi=i.figi,
                    ticker=i.ticker,
                    name=i.name,
                    type=InstrumentType.SHARE,
                    currency="rub",
                    lot=1
                )
                for i in response.instruments[:limit]
            ]
            return SearchResult(instruments=instruments, total=len(response.instruments))

    @staticmethod
    async def get_portfolio(account_id: str) -> Optional[Portfolio]:
        async with AsyncClient(settings.tinkoff_token) as client:
            try:
                response = await client.operations.get_portfolio(account_id=account_id)
                
                positions = []
                for p in response.positions:
                    current = quotation_to_float(p.current_price)
                    avg = quotation_to_float(p.average_position_price)
                    qty = quotation_to_float(p.quantity)
                    expected = quotation_to_float(p.expected_yield)
                    
                    instrument = await TinkoffService.get_instrument_by_figi(p.figi)
                    
                    positions.append(PortfolioPosition(
                        figi=p.figi,
                        ticker=instrument.ticker if instrument else p.figi,
                        name=instrument.name if instrument else "",
                        quantity=int(qty),
                        avg_price=avg,
                        current_price=current,
                        currency=instrument.currency if instrument else "rub",
                        expected_yield=expected,
                        expected_yield_percent=round(expected / (avg * qty) * 100, 2) if avg and qty else 0
                    ))
                
                total = quotation_to_float(response.total_amount_portfolio)
                
                return Portfolio(
                    total_amount=total,
                    currency="rub",
                    positions=positions
                )
            except Exception:
                return None

    @staticmethod
    async def get_accounts() -> List[dict]:
        async with AsyncClient(settings.tinkoff_token) as client:
            response = await client.users.get_accounts()
            return [
                {"id": a.id, "name": a.name, "type": a.type.name}
                for a in response.accounts
            ]
