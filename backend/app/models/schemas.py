"""
StockMarket AI - Pydantic Schemas
Request/response models for API endpoints.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.database import (
    OrderSide, OrderType, OrderStatus, OptionType,
    SignalAction, SignalStatus, SentimentLevel, ImpactLevel, AgentName,
)


# ============================================
# Option Chain Schemas
# ============================================

class OptionGreeks(BaseModel):
    delta: Optional[float] = None
    gamma: Optional[float] = None
    theta: Optional[float] = None
    vega: Optional[float] = None
    rho: Optional[float] = None


class OptionStrikeData(BaseModel):
    strike_price: float
    option_type: OptionType
    ltp: float  # Last traded price
    change: float = 0.0
    change_pct: float = 0.0
    volume: int = 0
    oi: int = 0
    oi_change: int = 0
    iv: Optional[float] = None
    bid_price: Optional[float] = None
    ask_price: Optional[float] = None
    bid_qty: Optional[int] = None
    ask_qty: Optional[int] = None
    greeks: Optional[OptionGreeks] = None


class OptionChainRow(BaseModel):
    """A single row of the option chain (CE + PE for a strike)."""
    strike_price: float
    ce: Optional[OptionStrikeData] = None
    pe: Optional[OptionStrikeData] = None
    is_atm: bool = False


class OptionChainResponse(BaseModel):
    symbol: str
    spot_price: float
    expiry_date: str
    available_expiries: list[str] = []
    atm_strike: float
    max_pain: float
    pcr: float  # Put-Call Ratio
    total_ce_oi: int = 0
    total_pe_oi: int = 0
    chain: list[OptionChainRow]
    updated_at: datetime
    iv_percentile: Optional[float] = None  # IV percentile ranking


# ============================================
# Signal Schemas
# ============================================

class SignalCreate(BaseModel):
    symbol: str
    option_type: Optional[OptionType] = None
    strike_price: Optional[float] = None
    expiry_date: Optional[str] = None
    action: SignalAction
    entry_price_min: float
    entry_price_max: float
    target_price: float
    stop_loss: float
    entry_time_start: Optional[str] = None
    entry_time_end: Optional[str] = None
    exit_time: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    risk_reward_ratio: float
    strategy_name: str
    rationale: str
    agent_inputs: Optional[dict] = None


class SignalResponse(SignalCreate):
    id: int
    status: SignalStatus
    generated_at: datetime

    model_config = {"from_attributes": True}


# ============================================
# Trade / Order Schemas
# ============================================

class OrderCreate(BaseModel):
    symbol: str
    option_type: Optional[OptionType] = None
    strike_price: Optional[float] = None
    expiry_date: Optional[str] = None
    side: OrderSide
    order_type: OrderType = OrderType.LIMIT
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    stop_loss: Optional[float] = None
    target_price: Optional[float] = None
    strategy_name: Optional[str] = None
    signal_id: Optional[int] = None


class TradeResponse(BaseModel):
    id: int
    symbol: str
    option_type: Optional[OptionType]
    strike_price: Optional[float]
    side: OrderSide
    quantity: int
    entry_price: float
    exit_price: Optional[float]
    stop_loss: Optional[float]
    target_price: Optional[float]
    status: OrderStatus
    pnl: Optional[float]
    pnl_percentage: Optional[float]
    strategy_name: Optional[str]
    is_paper_trade: bool
    entry_time: datetime
    exit_time: Optional[datetime]

    model_config = {"from_attributes": True}


# ============================================
# News Schemas
# ============================================

class NewsItemResponse(BaseModel):
    id: int
    title: str
    summary: Optional[str]
    source: str
    url: str
    sentiment_score: Optional[float]
    sentiment_level: Optional[SentimentLevel]
    impact_level: Optional[ImpactLevel]
    affected_symbols: Optional[list]
    ai_summary: Optional[str]
    market_impact_analysis: Optional[str]
    published_at: Optional[datetime]

    model_config = {"from_attributes": True}


class NewsFeedResponse(BaseModel):
    items: list[NewsItemResponse]
    aggregate_sentiment: float  # -1.0 to 1.0
    aggregate_sentiment_level: SentimentLevel
    total_count: int


# ============================================
# Agent Schemas
# ============================================

class AgentStatus(BaseModel):
    name: AgentName
    status: str  # "idle", "running", "error"
    last_run: Optional[datetime] = None
    last_task: Optional[str] = None
    tasks_completed: int = 0
    avg_execution_time_ms: Optional[float] = None


class AgentLogResponse(BaseModel):
    id: int
    agent_name: AgentName
    action: str
    reasoning: Optional[str]
    success: bool
    execution_time_ms: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentChatMessage(BaseModel):
    message: str
    agent: Optional[AgentName] = None  # None = broadcast to all


class AgentChatResponse(BaseModel):
    agent: AgentName
    response: str
    confidence: Optional[float] = None
    timestamp: datetime


# ============================================
# Portfolio Schemas
# ============================================

class PositionResponse(BaseModel):
    symbol: str
    option_type: Optional[OptionType]
    strike_price: Optional[float]
    quantity: int
    avg_price: float
    current_price: float
    pnl: float
    pnl_percentage: float
    greeks: Optional[OptionGreeks] = None


class PortfolioSummary(BaseModel):
    total_capital: float
    invested: float
    available: float
    realized_pnl: float
    unrealized_pnl: float
    total_pnl: float
    total_pnl_pct: float
    positions: list[PositionResponse]
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float


# ============================================
# Analytics Schemas
# ============================================

class PerformanceMetrics(BaseModel):
    total_pnl: float
    total_pnl_pct: float
    win_rate: float
    avg_win: float
    avg_loss: float
    max_win: float
    max_loss: float
    sharpe_ratio: Optional[float] = None
    sortino_ratio: Optional[float] = None
    max_drawdown: float
    max_drawdown_pct: float
    profit_factor: Optional[float] = None
    total_trades: int
    avg_trade_duration_minutes: Optional[float] = None


class DailyPnL(BaseModel):
    date: str
    pnl: float
    pnl_pct: float
    trades: int
    winning: int
    losing: int


class AnalyticsResponse(BaseModel):
    metrics: PerformanceMetrics
    daily_pnl: list[DailyPnL]
    equity_curve: list[dict]  # [{date, value}]
    strategy_breakdown: list[dict]  # [{strategy, pnl, trades, win_rate}]


# ============================================
# WebSocket Schemas
# ============================================

class WSMessage(BaseModel):
    channel: str  # "market_data", "agent_signals", "order_updates", "news_feed"
    event: str    # "update", "new_signal", "order_filled", etc.
    data: dict
    timestamp: datetime = Field(default_factory=datetime.utcnow)
