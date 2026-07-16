"""
StockMarket AI - Execution Agent
Handles order placement, monitoring, and position management via broker API.
Supports both paper and live trading with human-in-the-loop confirmation.
"""

from datetime import datetime
from typing import Optional
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput
from app.services.broker_service import BaseBroker, BrokerOrder, BrokerOrderResponse
from app.core.config import settings


class ExecutionAgent(BaseAgent):
    """
    Handles all order execution logic:
    - Places orders via broker API
    - Monitors fill status
    - Places stop-loss and target orders after entry
    - Manages exit orders
    - Supports human-in-the-loop confirmation for large trades
    """

    def __init__(self, broker: BaseBroker):
        super().__init__(
            name="EXECUTION",
            description="Executes trades via broker API with smart order management"
        )
        self.broker = broker
        self.pending_confirmations: list[dict] = []

    async def execute(self, context: dict) -> AgentOutput:
        action = context.get("action", "place_order")

        if action == "place_order":
            return await self._place_trade(context)
        elif action == "exit_position":
            return await self._exit_position(context)
        elif action == "modify_order":
            return await self._modify_order(context)
        elif action == "cancel_order":
            return await self._cancel_order(context)
        elif action == "check_status":
            return await self._check_positions(context)
        else:
            return AgentOutput(
                agent_name=self.name,
                action="error",
                data={"error": f"Unknown action: {action}"},
                reasoning=f"Unknown execution action: {action}",
                confidence=0,
                success=False,
            )

    async def _place_trade(self, context: dict) -> AgentOutput:
        """Place a trade order."""
        signal = context.get("signal", {})
        risk_approval = context.get("risk_approval", {})
        user_confirmed = context.get("user_confirmed", False)

        if not signal:
            return AgentOutput(
                agent_name=self.name,
                action="place_order",
                data={"error": "No signal provided"},
                reasoning="Cannot place order without a valid signal.",
                confidence=0,
                success=False,
            )

        # Check if risk manager approved
        if not risk_approval.get("approved", False):
            return AgentOutput(
                agent_name=self.name,
                action="place_order",
                data={
                    "status": "BLOCKED",
                    "reason": "Risk manager did not approve this trade",
                },
                reasoning="Trade blocked by risk manager.",
                confidence=1.0,
                success=False,
            )

        # Calculate quantity
        quantity = risk_approval.get("recommended_quantity", 1)
        lot_size = 25  # NIFTY lot size
        total_qty = quantity * lot_size

        # Build order
        entry_price = (signal.get("entry_price_min", 0) + signal.get("entry_price_max", 0)) / 2

        order = BrokerOrder(
            symbol=signal.get("symbol", "NIFTY"),
            exchange="NSE",
            segment="FNO",
            option_type=signal.get("option_type"),
            strike_price=signal.get("strike_price"),
            expiry=signal.get("expiry_date"),
            side=signal.get("action", "BUY"),
            order_type="LIMIT",
            quantity=total_qty,
            price=entry_price,
            tag=f"AI_{signal.get('strategy_name', 'SIGNAL')}",
        )

        # Check if human confirmation is needed
        order_value = entry_price * total_qty
        confirmation_threshold = settings.default_capital * 0.05  # 5% of capital

        if order_value > confirmation_threshold and not user_confirmed:
            self.pending_confirmations.append({
                "order": order.__dict__,
                "signal": signal,
                "order_value": order_value,
                "timestamp": datetime.now().isoformat(),
            })

            return AgentOutput(
                agent_name=self.name,
                action="place_order",
                data={
                    "status": "AWAITING_CONFIRMATION",
                    "order": order.__dict__,
                    "order_value": round(order_value, 2),
                    "message": f"Order value ₹{order_value:,.0f} exceeds confirmation threshold. Awaiting user approval.",
                },
                reasoning=f"Large order requires human confirmation (₹{order_value:,.0f}).",
                confidence=0.9,
            )

        # Execute order
        try:
            response = await self.broker.place_order(order)

            result = {
                "status": response.status,
                "order_id": response.order_id,
                "symbol": order.symbol,
                "option_type": order.option_type,
                "strike_price": order.strike_price,
                "side": order.side,
                "quantity": total_qty,
                "price": entry_price,
                "filled_qty": response.filled_qty,
                "avg_price": response.avg_price,
                "message": response.message,
                "is_paper": settings.is_paper_trading,
                "timestamp": datetime.now().isoformat(),
            }

            # If order filled, place SL and target orders
            if response.status in ["EXECUTED", "FILLED"]:
                sl_target_result = await self._place_sl_target(signal, total_qty)
                result["sl_order"] = sl_target_result.get("sl_order")
                result["target_order"] = sl_target_result.get("target_order")

            return AgentOutput(
                agent_name=self.name,
                action="place_order",
                data=result,
                reasoning=f"Order {response.status}: {order.side} {total_qty}x {order.symbol} {order.option_type} {order.strike_price} @ ₹{entry_price}",
                confidence=0.95 if response.status == "EXECUTED" else 0.5,
                success=response.status in ["EXECUTED", "PLACED", "FILLED"],
            )

        except Exception as e:
            logger.error(f"Order execution failed: {e}")
            return AgentOutput(
                agent_name=self.name,
                action="place_order",
                data={"status": "ERROR", "error": str(e)},
                reasoning=f"Order execution failed: {e}",
                confidence=0,
                success=False,
                error=str(e),
            )

    async def _place_sl_target(self, signal: dict, quantity: int) -> dict:
        """Place stop-loss and target orders after entry fill."""
        result = {}

        # Stop Loss order
        sl = signal.get("stop_loss", 0)
        if sl > 0:
            sl_order = BrokerOrder(
                symbol=signal.get("symbol", "NIFTY"),
                exchange="NSE",
                segment="FNO",
                option_type=signal.get("option_type"),
                strike_price=signal.get("strike_price"),
                expiry=signal.get("expiry_date"),
                side="SELL",
                order_type="SL",
                quantity=quantity,
                price=sl,
                trigger_price=sl * 1.01,  # Trigger slightly above SL
                tag="AI_SL",
            )
            try:
                sl_response = await self.broker.place_order(sl_order)
                result["sl_order"] = {
                    "order_id": sl_response.order_id,
                    "status": sl_response.status,
                    "price": sl,
                }
            except Exception as e:
                logger.error(f"SL order failed: {e}")
                result["sl_order"] = {"status": "FAILED", "error": str(e)}

        # Target order
        target = signal.get("target_price", 0)
        if target > 0:
            target_order = BrokerOrder(
                symbol=signal.get("symbol", "NIFTY"),
                exchange="NSE",
                segment="FNO",
                option_type=signal.get("option_type"),
                strike_price=signal.get("strike_price"),
                expiry=signal.get("expiry_date"),
                side="SELL",
                order_type="LIMIT",
                quantity=quantity,
                price=target,
                tag="AI_TARGET",
            )
            try:
                target_response = await self.broker.place_order(target_order)
                result["target_order"] = {
                    "order_id": target_response.order_id,
                    "status": target_response.status,
                    "price": target,
                }
            except Exception as e:
                logger.error(f"Target order failed: {e}")
                result["target_order"] = {"status": "FAILED", "error": str(e)}

        return result

    async def _exit_position(self, context: dict) -> AgentOutput:
        """Exit an existing position."""
        symbol = context.get("symbol", "")
        reason = context.get("reason", "Manual exit")

        positions = await self.broker.get_positions()
        target_pos = next((p for p in positions if p.symbol == symbol), None)

        if not target_pos:
            return AgentOutput(
                agent_name=self.name,
                action="exit_position",
                data={"status": "NO_POSITION", "symbol": symbol},
                reasoning=f"No open position found for {symbol}",
                confidence=1.0,
                success=False,
            )

        exit_order = BrokerOrder(
            symbol=symbol,
            side="SELL" if target_pos.quantity > 0 else "BUY",
            order_type="MARKET",
            quantity=abs(target_pos.quantity),
            price=target_pos.current_price,
            tag="AI_EXIT",
        )

        response = await self.broker.place_order(exit_order)

        pnl = (target_pos.current_price - target_pos.avg_price) * target_pos.quantity

        return AgentOutput(
            agent_name=self.name,
            action="exit_position",
            data={
                "status": response.status,
                "order_id": response.order_id,
                "symbol": symbol,
                "exit_price": target_pos.current_price,
                "pnl": round(pnl, 2),
                "reason": reason,
            },
            reasoning=f"Exited {symbol} at ₹{target_pos.current_price}. P&L: ₹{pnl:.2f}. Reason: {reason}",
            confidence=0.95,
        )

    async def _modify_order(self, context: dict) -> AgentOutput:
        """Modify an existing order."""
        return AgentOutput(
            agent_name=self.name,
            action="modify_order",
            data={"status": "NOT_IMPLEMENTED"},
            reasoning="Order modification not yet implemented.",
            confidence=0,
        )

    async def _cancel_order(self, context: dict) -> AgentOutput:
        """Cancel a pending order."""
        order_id = context.get("order_id", "")
        
        success = await self.broker.cancel_order(order_id)
        
        return AgentOutput(
            agent_name=self.name,
            action="cancel_order",
            data={
                "status": "CANCELLED" if success else "FAILED",
                "order_id": order_id,
            },
            reasoning=f"Order {order_id} {'cancelled' if success else 'cancellation failed'}.",
            confidence=0.95 if success else 0.5,
            success=success,
        )

    async def _check_positions(self, context: dict) -> AgentOutput:
        """Check all current positions."""
        positions = await self.broker.get_positions()

        pos_data = []
        total_pnl = 0.0
        for p in positions:
            pos_data.append({
                "symbol": p.symbol,
                "quantity": p.quantity,
                "avg_price": p.avg_price,
                "current_price": p.current_price,
                "pnl": round(p.pnl, 2),
                "pnl_pct": round(p.pnl_pct, 2),
            })
            total_pnl += p.pnl

        return AgentOutput(
            agent_name=self.name,
            action="check_status",
            data={
                "positions": pos_data,
                "total_pnl": round(total_pnl, 2),
                "open_positions": len(positions),
            },
            reasoning=f"{len(positions)} open positions. Total P&L: ₹{total_pnl:.2f}",
            confidence=0.95,
        )
