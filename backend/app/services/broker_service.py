"""
StockMarket AI - Abstract Broker Service
Provides a unified interface for interacting with any Indian stock broker API.
Supports Dhan, Angel One, and a paper trading simulator.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum
from loguru import logger

from app.core.config import settings


@dataclass
class BrokerOrder:
    """Standardized order object across all brokers."""
    symbol: str
    exchange: str = "NSE"
    segment: str = "FNO"
    option_type: Optional[str] = None  # CE / PE
    strike_price: Optional[float] = None
    expiry: Optional[str] = None
    side: str = "BUY"  # BUY / SELL
    order_type: str = "LIMIT"  # MARKET / LIMIT / SL / SL_M
    quantity: int = 1
    price: float = 0.0
    trigger_price: Optional[float] = None
    tag: Optional[str] = None


@dataclass
class BrokerOrderResponse:
    """Standardized response after placing an order."""
    order_id: str
    status: str  # PLACED, REJECTED, etc.
    message: str = ""
    filled_qty: int = 0
    avg_price: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class BrokerPosition:
    """Standardized position object."""
    symbol: str
    option_type: Optional[str] = None
    strike_price: Optional[float] = None
    quantity: int = 0
    avg_price: float = 0.0
    current_price: float = 0.0
    pnl: float = 0.0
    pnl_pct: float = 0.0


@dataclass
class OptionChainData:
    """Raw option chain data from broker."""
    symbol: str
    spot_price: float
    expiry: str
    strikes: list[dict] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)


class BaseBroker(ABC):
    """Abstract base class for all broker implementations."""

    @abstractmethod
    async def connect(self) -> bool:
        """Authenticate and connect to the broker API."""
        pass

    @abstractmethod
    async def disconnect(self):
        """Disconnect from the broker API."""
        pass

    @abstractmethod
    async def get_option_chain(self, symbol: str, expiry: Optional[str] = None) -> OptionChainData:
        """Fetch the full option chain for a symbol."""
        pass

    @abstractmethod
    async def get_ltp(self, symbol: str, exchange: str = "NSE") -> float:
        """Get the last traded price for a symbol."""
        pass

    @abstractmethod
    async def place_order(self, order: BrokerOrder) -> BrokerOrderResponse:
        """Place an order with the broker."""
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel a pending order."""
        pass

    @abstractmethod
    async def get_order_status(self, order_id: str) -> dict:
        """Get the current status of an order."""
        pass

    @abstractmethod
    async def get_positions(self) -> list[BrokerPosition]:
        """Get all open positions."""
        pass

    @abstractmethod
    async def get_order_book(self) -> list[dict]:
        """Get all orders placed today."""
        pass

    @abstractmethod
    async def get_available_expiries(self, symbol: str) -> list[str]:
        """Get all available expiry dates for F&O."""
        pass

    @abstractmethod
    async def get_historical_data(
        self, symbol: str, interval: str, from_date: str, to_date: str
    ) -> list[dict]:
        """Fetch historical OHLCV data."""
        pass


class DhanBroker(BaseBroker):
    """Dhan broker implementation using the dhanhq SDK."""

    def __init__(self):
        self.client = None
        self.connected = False

    async def connect(self) -> bool:
        try:
            from dhanhq import dhanhq
            self.client = dhanhq(
                settings.dhan_client_id,
                settings.dhan_access_token
            )
            self.connected = True
            logger.info("✅ Connected to Dhan broker API")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect to Dhan: {e}")
            return False

    async def disconnect(self):
        self.connected = False
        logger.info("Disconnected from Dhan")

    async def get_option_chain(self, symbol: str, expiry: Optional[str] = None) -> OptionChainData:
        if not self.client:
            raise ConnectionError("Broker not connected")

        try:
            # Dhan provides option chain via their API
            response = self.client.option_chain(
                under_security_id=self._get_security_id(symbol),
                expiry_date=expiry,
            )

            strikes = []
            if response and response.get("data"):
                for item in response["data"]:
                    strikes.append({
                        "strike_price": item.get("strikePrice", 0),
                        "ce_ltp": item.get("ceLastPrice", 0),
                        "ce_oi": item.get("ceOpenInterest", 0),
                        "ce_oi_change": item.get("ceChangeInOI", 0),
                        "ce_volume": item.get("ceVolume", 0),
                        "ce_iv": item.get("ceImpliedVolatility", 0),
                        "ce_bid": item.get("ceBidPrice", 0),
                        "ce_ask": item.get("ceAskPrice", 0),
                        "pe_ltp": item.get("peLastPrice", 0),
                        "pe_oi": item.get("peOpenInterest", 0),
                        "pe_oi_change": item.get("peChangeInOI", 0),
                        "pe_volume": item.get("peVolume", 0),
                        "pe_iv": item.get("peImpliedVolatility", 0),
                        "pe_bid": item.get("peBidPrice", 0),
                        "pe_ask": item.get("peAskPrice", 0),
                    })

            spot = response.get("data", {}).get("spotPrice", 0) if response else 0
            return OptionChainData(
                symbol=symbol,
                spot_price=spot,
                expiry=expiry or "",
                strikes=strikes,
            )
        except Exception as e:
            logger.error(f"Error fetching option chain from Dhan: {e}")
            raise

    async def get_ltp(self, symbol: str, exchange: str = "NSE") -> float:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.get_ltp(
                security_id=self._get_security_id(symbol),
                exchange_segment="NSE_FNO" if exchange == "NSE" else exchange
            )
            return float(response.get("data", {}).get("lastPrice", 0))
        except Exception as e:
            logger.error(f"Error fetching LTP from Dhan: {e}")
            raise

    async def place_order(self, order: BrokerOrder) -> BrokerOrderResponse:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            from dhanhq import dhanhq
            response = self.client.place_order(
                security_id=self._get_security_id(order.symbol),
                exchange_segment="NSE_FNO",
                transaction_type=order.side,
                quantity=order.quantity,
                order_type=order.order_type,
                product_type="INTRA",
                price=order.price,
                trigger_price=order.trigger_price or 0,
                tag=order.tag or "STOCKMARKET_AI",
            )
            return BrokerOrderResponse(
                order_id=str(response.get("data", {}).get("orderId", "")),
                status=response.get("data", {}).get("orderStatus", "UNKNOWN"),
                message=response.get("remarks", ""),
            )
        except Exception as e:
            logger.error(f"Error placing order on Dhan: {e}")
            return BrokerOrderResponse(
                order_id="",
                status="REJECTED",
                message=str(e),
            )

    async def cancel_order(self, order_id: str) -> bool:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.cancel_order(order_id=order_id)
            return response.get("status") == "success"
        except Exception as e:
            logger.error(f"Error cancelling order on Dhan: {e}")
            return False

    async def get_order_status(self, order_id: str) -> dict:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.get_order_by_id(order_id=order_id)
            return response.get("data", {})
        except Exception as e:
            logger.error(f"Error fetching order status from Dhan: {e}")
            return {}

    async def get_positions(self) -> list[BrokerPosition]:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.get_positions()
            positions = []
            for pos in response.get("data", []):
                pnl = float(pos.get("realizedProfit", 0)) + float(pos.get("unrealizedProfit", 0))
                avg = float(pos.get("buyAvg", 0))
                positions.append(BrokerPosition(
                    symbol=pos.get("tradingSymbol", ""),
                    quantity=int(pos.get("netQty", 0)),
                    avg_price=avg,
                    current_price=float(pos.get("lastPrice", avg)),
                    pnl=pnl,
                    pnl_pct=(pnl / (avg * abs(int(pos.get("netQty", 1))))) * 100 if avg > 0 else 0,
                ))
            return positions
        except Exception as e:
            logger.error(f"Error fetching positions from Dhan: {e}")
            return []

    async def get_order_book(self) -> list[dict]:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.get_order_list()
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Error fetching order book from Dhan: {e}")
            return []

    async def get_available_expiries(self, symbol: str) -> list[str]:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.expiry_list(
                under_security_id=self._get_security_id(symbol),
            )
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Error fetching expiries from Dhan: {e}")
            return []

    async def get_historical_data(
        self, symbol: str, interval: str, from_date: str, to_date: str
    ) -> list[dict]:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.historical_minute_charts(
                security_id=self._get_security_id(symbol),
                exchange_segment="NSE_FNO",
                instrument_type="OPTIDX",
                from_date=from_date,
                to_date=to_date,
            )
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Error fetching historical data from Dhan: {e}")
            return []

    def _get_security_id(self, symbol: str) -> str:
        """Map symbol name to Dhan security ID."""
        # Common security IDs for indices
        security_map = {
            "NIFTY": "13",
            "NIFTY 50": "13",
            "BANKNIFTY": "25",
            "NIFTY BANK": "25",
            "FINNIFTY": "27",
        }
        return security_map.get(symbol.upper(), symbol)


class PaperBroker(BaseBroker):
    """
    Paper trading broker for testing without real money.
    Simulates order fills and position management.
    """

    def __init__(self):
        self._orders: dict[str, dict] = {}
        self._positions: list[BrokerPosition] = []
        self._order_counter = 0
        self._capital = settings.default_capital
        self.connected = False

    async def connect(self) -> bool:
        self.connected = True
        logger.info("📝 Paper trading broker connected")
        return True

    async def disconnect(self):
        self.connected = False

    async def get_option_chain(self, symbol: str, expiry: Optional[str] = None) -> OptionChainData:
        """
        Fetch option chain from NSE website for paper trading.
        Falls back to simulated data if NSE is unavailable.
        """
        import httpx
        import json

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "application/json",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://www.nseindia.com/option-chain",
            }

            async with httpx.AsyncClient(timeout=15) as client:
                # First get cookies
                await client.get("https://www.nseindia.com", headers=headers)

                # Then fetch option chain
                url = f"https://www.nseindia.com/api/option-chain-indices?symbol={symbol}"
                response = await client.get(url, headers=headers)

                if response.status_code == 200:
                    data = response.json()
                    records = data.get("records", {})
                    spot = records.get("underlyingValue", 0)

                    strikes = []
                    for row in records.get("data", []):
                        strike = {"strike_price": row.get("strikePrice", 0)}
                        if "CE" in row:
                            ce = row["CE"]
                            strike.update({
                                "ce_ltp": ce.get("lastPrice", 0),
                                "ce_oi": ce.get("openInterest", 0),
                                "ce_oi_change": ce.get("changeinOpenInterest", 0),
                                "ce_volume": ce.get("totalTradedVolume", 0),
                                "ce_iv": ce.get("impliedVolatility", 0),
                                "ce_bid": ce.get("bidprice", 0),
                                "ce_ask": ce.get("askPrice", 0),
                            })
                        if "PE" in row:
                            pe = row["PE"]
                            strike.update({
                                "pe_ltp": pe.get("lastPrice", 0),
                                "pe_oi": pe.get("openInterest", 0),
                                "pe_oi_change": pe.get("changeinOpenInterest", 0),
                                "pe_volume": pe.get("totalTradedVolume", 0),
                                "pe_iv": pe.get("impliedVolatility", 0),
                                "pe_bid": pe.get("bidprice", 0),
                                "pe_ask": pe.get("askPrice", 0),
                            })
                        strikes.append(strike)

                    expiry_dates = records.get("expiryDates", [])
                    return OptionChainData(
                        symbol=symbol,
                        spot_price=spot,
                        expiry=expiry or (expiry_dates[0] if expiry_dates else ""),
                        strikes=strikes,
                    )

        except Exception as e:
            logger.warning(f"NSE fetch failed, using simulated data: {e}")

        # Fallback: generate simulated option chain
        return self._generate_simulated_chain(symbol)

    def _generate_simulated_chain(self, symbol: str) -> OptionChainData:
        """Generate realistic simulated option chain data for testing."""
        import random

        spot = 24500.0 if symbol.upper() == "NIFTY" else 52000.0
        step = 50 if symbol.upper() == "NIFTY" else 100
        strikes = []

        for i in range(-20, 21):
            strike = spot + (i * step)
            moneyness = abs(i) / 20.0

            ce_price = max(1, spot - strike + random.uniform(50, 200)) if i < 0 else max(1, random.uniform(5, 150) * (1 - moneyness))
            pe_price = max(1, strike - spot + random.uniform(50, 200)) if i > 0 else max(1, random.uniform(5, 150) * (1 - moneyness))

            strikes.append({
                "strike_price": strike,
                "ce_ltp": round(ce_price, 2),
                "ce_oi": random.randint(10000, 500000),
                "ce_oi_change": random.randint(-50000, 50000),
                "ce_volume": random.randint(1000, 100000),
                "ce_iv": round(random.uniform(10, 25), 2),
                "ce_bid": round(ce_price - random.uniform(0.5, 2), 2),
                "ce_ask": round(ce_price + random.uniform(0.5, 2), 2),
                "pe_ltp": round(pe_price, 2),
                "pe_oi": random.randint(10000, 500000),
                "pe_oi_change": random.randint(-50000, 50000),
                "pe_volume": random.randint(1000, 100000),
                "pe_iv": round(random.uniform(10, 25), 2),
                "pe_bid": round(pe_price - random.uniform(0.5, 2), 2),
                "pe_ask": round(pe_price + random.uniform(0.5, 2), 2),
            })

        return OptionChainData(
            symbol=symbol, spot_price=spot, expiry="2026-05-29", strikes=strikes,
        )

    async def get_ltp(self, symbol: str, exchange: str = "NSE") -> float:
        import random
        base = 24500.0 if "NIFTY" in symbol.upper() and "BANK" not in symbol.upper() else 52000.0
        return base + random.uniform(-100, 100)

    async def place_order(self, order: BrokerOrder) -> BrokerOrderResponse:
        self._order_counter += 1
        order_id = f"PAPER-{self._order_counter:06d}"

        self._orders[order_id] = {
            "order_id": order_id,
            "symbol": order.symbol,
            "side": order.side,
            "quantity": order.quantity,
            "price": order.price,
            "status": "EXECUTED",
            "filled_qty": order.quantity,
            "avg_price": order.price,
            "timestamp": datetime.now(),
        }

        # Update positions
        existing = next(
            (p for p in self._positions if p.symbol == order.symbol),
            None
        )
        if existing:
            if order.side == "BUY":
                total_cost = (existing.avg_price * existing.quantity) + (order.price * order.quantity)
                existing.quantity += order.quantity
                existing.avg_price = total_cost / existing.quantity if existing.quantity > 0 else 0
            else:
                existing.quantity -= order.quantity
                if existing.quantity <= 0:
                    self._positions.remove(existing)
        else:
            self._positions.append(BrokerPosition(
                symbol=order.symbol,
                option_type=order.option_type,
                strike_price=order.strike_price,
                quantity=order.quantity if order.side == "BUY" else -order.quantity,
                avg_price=order.price,
                current_price=order.price,
            ))

        logger.info(f"📝 Paper order executed: {order.side} {order.quantity}x {order.symbol} @ ₹{order.price}")

        return BrokerOrderResponse(
            order_id=order_id,
            status="EXECUTED",
            message="Paper trade executed successfully",
            filled_qty=order.quantity,
            avg_price=order.price,
        )

    async def cancel_order(self, order_id: str) -> bool:
        if order_id in self._orders:
            self._orders[order_id]["status"] = "CANCELLED"
            return True
        return False

    async def get_order_status(self, order_id: str) -> dict:
        return self._orders.get(order_id, {})

    async def get_positions(self) -> list[BrokerPosition]:
        return self._positions

    async def get_order_book(self) -> list[dict]:
        return list(self._orders.values())

    async def get_available_expiries(self, symbol: str) -> list[str]:
        from datetime import timedelta
        today = datetime.now()
        # Return next 4 weekly expiries (Thursdays)
        expiries = []
        d = today
        while len(expiries) < 4:
            d += timedelta(days=1)
            if d.weekday() == 3:  # Thursday
                expiries.append(d.strftime("%Y-%m-%d"))
        return expiries

    async def get_historical_data(
        self, symbol: str, interval: str, from_date: str, to_date: str
    ) -> list[dict]:
        # Return empty for paper trading (use yfinance for historical data)
        return []


class AngelOneBroker(BaseBroker):
    """
    Angel One broker implementation using the smartapi-python SDK.
    Requires pyotp for 2FA TOTP authentication.
    """

    def __init__(self):
        self.client = None
        self.connected = False

    async def connect(self) -> bool:
        try:
            from SmartApi import SmartConnect
            import pyotp
            
            self.client = SmartConnect(api_key=settings.angel_api_key)
            totp = pyotp.TOTP(settings.angel_totp_secret).now()
            
            response = self.client.generateSession(
                settings.angel_client_id,
                settings.angel_password,
                totp
            )
            
            if response and response.get("status"):
                self.connected = True
                logger.info("✅ Connected to Angel One SmartAPI")
                return True
            else:
                msg = response.get("message") if response else "No response"
                logger.error(f"❌ Angel One login failed: {msg}")
                return False
        except Exception as e:
            logger.error(f"❌ Failed to connect to Angel One: {e}")
            return False

    async def disconnect(self):
        if self.client and self.connected:
            try:
                self.client.terminateSession(settings.angel_client_id)
            except Exception:
                pass
        self.connected = False
        logger.info("Disconnected from Angel One")

    async def get_option_chain(self, symbol: str, expiry: Optional[str] = None) -> OptionChainData:
        """Fetch option chain. Falls back to simulated/NSE data."""
        paper = PaperBroker()
        await paper.connect()
        return await paper.get_option_chain(symbol, expiry)

    async def get_ltp(self, symbol: str, exchange: str = "NSE") -> float:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            sec_id = self._get_token(symbol, exchange)
            response = self.client.ltpData(exchange, symbol, sec_id)
            return float(response.get("data", {}).get("ltp", 0))
        except Exception as e:
            logger.error(f"Error fetching LTP from Angel One: {e}")
            return 0.0

    async def place_order(self, order: BrokerOrder) -> BrokerOrderResponse:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            token = self._get_token(order.symbol, order.exchange)
            response = self.client.placeOrder({
                "variety": "NORMAL",
                "tradingSymbol": order.symbol,
                "symboltoken": token,
                "transactiontype": order.side,
                "exchange": order.exchange,
                "ordertype": order.order_type,
                "producttype": "INTRADAY",
                "duration": "DAY",
                "price": str(order.price),
                "squareoff": "0",
                "stoploss": "0",
                "quantity": str(order.quantity),
                "triggerprice": str(order.trigger_price or 0),
            })
            
            order_id = response.get("data", {}).get("orderid", "")
            return BrokerOrderResponse(
                order_id=order_id,
                status="PLACED" if order_id else "REJECTED",
                message=response.get("message", ""),
            )
        except Exception as e:
            logger.error(f"Error placing order on Angel One: {e}")
            return BrokerOrderResponse(order_id="", status="REJECTED", message=str(e))

    async def cancel_order(self, order_id: str) -> bool:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.cancelOrder("NORMAL", order_id)
            return response.get("status") == True
        except Exception as e:
            logger.error(f"Error cancelling order on Angel One: {e}")
            return False

    async def get_order_status(self, order_id: str) -> dict:
        if not self.client:
            raise ConnectionError("Broker not connected")
        try:
            response = self.client.orderBook()
            for o in response.get("data", []):
                if o.get("orderid") == order_id:
                    return o
            return {}
        except Exception as e:
            logger.error(f"Error fetching order status from Angel One: {e}")
            return {}

    async def get_positions(self) -> list[BrokerPosition]:
        if not self.client:
            return []
        try:
            response = self.client.position()
            positions = []
            for pos in response.get("data", []):
                qty = int(pos.get("netqty", 0))
                avg = float(pos.get("buyavgprice", 0))
                ltp = float(pos.get("ltp", avg))
                pnl = (ltp - avg) * qty
                positions.append(BrokerPosition(
                    symbol=pos.get("tradingsymbol", ""),
                    quantity=qty,
                    avg_price=avg,
                    current_price=ltp,
                    pnl=round(pnl, 2),
                    pnl_pct=(pnl / (avg * abs(qty))) * 100 if avg > 0 and qty != 0 else 0,
                ))
            return positions
        except Exception as e:
            logger.error(f"Error fetching positions from Angel One: {e}")
            return []

    async def get_order_book(self) -> list[dict]:
        if not self.client:
            return []
        try:
            response = self.client.orderBook()
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Error fetching order book from Angel One: {e}")
            return []

    async def get_available_expiries(self, symbol: str) -> list[str]:
        paper = PaperBroker()
        return await paper.get_available_expiries(symbol)

    async def get_historical_data(self, symbol: str, interval: str, from_date: str, to_date: str) -> list[dict]:
        if not self.client:
            return []
        try:
            token = self._get_token(symbol)
            response = self.client.getCandleData({
                "exchange": "NSE",
                "symboltoken": token,
                "interval": "FIVE_MINUTE" if interval == "5m" else "ONE_DAY",
                "fromdate": from_date,
                "todate": to_date
            })
            return response.get("data", [])
        except Exception as e:
            logger.error(f"Error getting historical data from Angel One: {e}")
            return []

    def _get_token(self, symbol: str, exchange: str = "NSE") -> str:
        token_map = {
            "NIFTY": "99926000",
            "BANKNIFTY": "99926009",
            "NIFTY 50": "99926000",
        }
        return token_map.get(symbol.upper(), symbol)


def get_broker() -> BaseBroker:
    """Factory function to get the appropriate broker based on config."""
    if settings.is_paper_trading:
        logger.info("🔧 Using Paper Trading broker")
        return PaperBroker()

    if settings.angel_api_key and settings.angel_client_id:
        logger.info("🔧 Using Angel One broker")
        return AngelOneBroker()

    if settings.dhan_client_id and settings.dhan_access_token:
        logger.info("🔧 Using Dhan broker")
        return DhanBroker()

    logger.warning("⚠️ No broker configured, falling back to Paper Trading")
    return PaperBroker()
