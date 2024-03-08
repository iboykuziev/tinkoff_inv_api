from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class InstrumentType(str, Enum):
    SHARE = "share"
    BOND = "bond"
    ETF = "etf"
    CURRENCY = "currency"


class CandleInterval(str, Enum):
    MIN_1 = "1min"
    MIN_5 = "5min"
    MIN_15 = "15min"
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class Price(BaseModel):
    value: float
    currency: str


class Instrument(BaseModel):
    figi: str
    ticker: str
    name: str
    type: InstrumentType
    currency: str
    lot: int
    country: Optional[str] = None
    sector: Optional[str] = None
    exchange: Optional[str] = None


class Quote(BaseModel):
    figi: str
    ticker: str
    price: float
    currency: str
    change_percent: float
    updated_at: datetime


class Candle(BaseModel):
    open: float
    high: float
    low: float
    close: float
    volume: int
    time: datetime


class CandlesResponse(BaseModel):
    figi: str
    ticker: str
    candles: List[Candle]


class PortfolioPosition(BaseModel):
    figi: str
    ticker: str
    name: str
    quantity: int
    avg_price: float
    current_price: float
    currency: str
    expected_yield: float
    expected_yield_percent: float


class Portfolio(BaseModel):
    total_amount: float
    currency: str
    positions: List[PortfolioPosition]


class SearchResult(BaseModel):
    instruments: List[Instrument]
    total: int
