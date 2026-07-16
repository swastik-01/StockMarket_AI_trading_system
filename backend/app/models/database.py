"""
StockMarket AI - Database Models
All SQLAlchemy models for trades, signals, market data, news, and agent logs.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, Text, JSON,
    ForeignKey, Index, Enum, Numeric
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base


# ============================================
# Enums
# ============================================

class OrderSide(str, PyEnum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, PyEnum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"
    SL_M = "SL_M"


class OrderStatus(str, PyEnum):
    PENDING = "PENDING"
    PLACED = "PLACED"
    EXECUTED = "EXECUTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class OptionType(str, PyEnum):
    CE = "CE"
    PE = "PE"


class SignalAction(str, PyEnum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    EXIT = "EXIT"


class SignalStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    EXECUTED = "EXECUTED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class SentimentLevel(str, PyEnum):
    EXTREME_BEARISH = "EXTREME_BEARISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"
    BULLISH = "BULLISH"
    EXTREME_BULLISH = "EXTREME_BULLISH"


class ImpactLevel(str, PyEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AgentName(str, PyEnum):
    ORCHESTRATOR = "ORCHESTRATOR"
    NEWS_ANALYST = "NEWS_ANALYST"
    SENTIMENT = "SENTIMENT"
    MACRO_ANALYST = "MACRO_ANALYST"
    TECHNICAL_ANALYST = "TECHNICAL_ANALYST"
    OPTIONS_STRATEGIST = "OPTIONS_STRATEGIST"
    GREEKS_CALCULATOR = "GREEKS_CALCULATOR"
    STRATEGY = "STRATEGY"
    RISK_MANAGER = "RISK_MANAGER"
    EXECUTION = "EXECUTION"


# ============================================
# Models
# ============================================

class Trade(Base):
    """Records every trade executed by the system."""
    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Instrument details
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(10), default="NSE")
    instrument_type: Mapped[str] = mapped_column(String(20), default="OPTIDX")
    option_type: Mapped[Optional[str]] = mapped_column(Enum(OptionType), nullable=True)
    strike_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expiry_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Order details
    side: Mapped[str] = mapped_column(Enum(OrderSide), nullable=False)
    order_type: Mapped[str] = mapped_column(Enum(OrderType), default=OrderType.LIMIT)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    exit_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    stop_loss: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    target_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Status
    status: Mapped[str] = mapped_column(Enum(OrderStatus), default=OrderStatus.PENDING)
    broker_order_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # P&L
    pnl: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pnl_percentage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    brokerage: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Strategy info
    strategy_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    signal_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("signals.id"), nullable=True)
    
    # Trading mode
    is_paper_trade: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Timestamps
    entry_time: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    exit_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    signal: Mapped[Optional["Signal"]] = relationship("Signal", back_populates="trades")
    
    __table_args__ = (
        Index("idx_trades_symbol_date", "symbol", "entry_time"),
        Index("idx_trades_status", "status"),
    )


class Signal(Base):
    """AI-generated trade signals with recommendations."""
    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Signal details
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    option_type: Mapped[Optional[str]] = mapped_column(Enum(OptionType), nullable=True)
    strike_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expiry_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Recommendation
    action: Mapped[str] = mapped_column(Enum(SignalAction), nullable=False)
    entry_price_min: Mapped[float] = mapped_column(Float, nullable=False)
    entry_price_max: Mapped[float] = mapped_column(Float, nullable=False)
    target_price: Mapped[float] = mapped_column(Float, nullable=False)
    stop_loss: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Timing
    entry_time_start: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # e.g., "09:30"
    entry_time_end: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)    # e.g., "09:45"
    exit_time: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)          # e.g., "14:30"
    
    # Analysis
    confidence: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 to 1.0
    risk_reward_ratio: Mapped[float] = mapped_column(Float, nullable=False)
    strategy_name: Mapped[str] = mapped_column(String(100), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Agent contributions (JSON with each agent's input)
    agent_inputs: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # Status
    status: Mapped[str] = mapped_column(Enum(SignalStatus), default=SignalStatus.ACTIVE)
    
    # Timestamps
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    # Relationships
    trades: Mapped[list["Trade"]] = relationship("Trade", back_populates="signal")
    
    __table_args__ = (
        Index("idx_signals_symbol_date", "symbol", "generated_at"),
        Index("idx_signals_status", "status"),
    )


class MarketData(Base):
    """OHLCV + OI time-series data for indices and options."""
    __tablename__ = "market_data"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    exchange: Mapped[str] = mapped_column(String(10), default="NSE")
    instrument_type: Mapped[str] = mapped_column(String(20), default="INDEX")
    option_type: Mapped[Optional[str]] = mapped_column(Enum(OptionType), nullable=True)
    strike_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expiry_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # OHLCV
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[int] = mapped_column(Integer, default=0)
    
    # Options specific
    oi: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    oi_change: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    iv: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Greeks
    delta: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    gamma: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    theta: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    vega: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rho: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Timeframe
    timeframe: Mapped[str] = mapped_column(String(10), default="1m")  # 1m, 5m, 15m, 1h, 1d
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    
    __table_args__ = (
        Index("idx_market_data_symbol_ts", "symbol", "timestamp"),
        Index("idx_market_data_option", "symbol", "strike_price", "option_type", "expiry_date"),
    )


class NewsItem(Base):
    """News articles with sentiment analysis."""
    __tablename__ = "news_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Article details
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    url: Mapped[str] = mapped_column(String(1000), nullable=False, unique=True)
    
    # Sentiment analysis
    sentiment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # -1.0 to 1.0
    sentiment_level: Mapped[Optional[str]] = mapped_column(Enum(SentimentLevel), nullable=True)
    impact_level: Mapped[Optional[str]] = mapped_column(Enum(ImpactLevel), nullable=True)
    
    # Affected instruments
    affected_symbols: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    affected_sectors: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    
    # AI analysis
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    market_impact_analysis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_news_published", "published_at"),
        Index("idx_news_sentiment", "sentiment_level"),
    )


class AgentLog(Base):
    """Full audit trail of agent decisions and actions."""
    __tablename__ = "agent_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Agent info
    agent_name: Mapped[str] = mapped_column(Enum(AgentName), nullable=False, index=True)
    task_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Action details
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    input_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    output_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Performance
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Status
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    
    __table_args__ = (
        Index("idx_agent_logs_name_date", "agent_name", "created_at"),
    )


class PortfolioSnapshot(Base):
    """Daily portfolio snapshots for equity curve tracking."""
    __tablename__ = "portfolio_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, unique=True)
    capital: Mapped[float] = mapped_column(Float, nullable=False)
    invested: Mapped[float] = mapped_column(Float, default=0.0)
    realized_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    unrealized_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    total_pnl: Mapped[float] = mapped_column(Float, default=0.0)
    total_pnl_pct: Mapped[float] = mapped_column(Float, default=0.0)
    total_trades: Mapped[int] = mapped_column(Integer, default=0)
    winning_trades: Mapped[int] = mapped_column(Integer, default=0)
    losing_trades: Mapped[int] = mapped_column(Integer, default=0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
