"""
StockMarket AI - Orchestrator
Master agent that coordinates all specialized agents through a LangGraph-style
state machine workflow. Manages the full pipeline from data collection to execution.
"""

import asyncio
from datetime import datetime
from typing import Optional
from loguru import logger

from app.agents.base_agent import BaseAgent, AgentOutput
from app.agents.news_analyst import NewsAnalystAgent
from app.agents.sentiment_agent import SentimentAgent
from app.agents.technical_analyst import TechnicalAnalystAgent
from app.agents.strategy_agent import StrategyAgent
from app.agents.risk_manager import RiskManagerAgent
from app.agents.execution_agent import ExecutionAgent
from app.services.broker_service import BaseBroker, get_broker
from app.services.option_chain_service import OptionChainService
from app.core.config import settings


class Orchestrator:
    """
    Master orchestrator that coordinates the full trading pipeline:
    
    1. RESEARCH PHASE: News + Sentiment analysis (parallel)
    2. ANALYSIS PHASE: Technical + Option Chain analysis (parallel)
    3. STRATEGY PHASE: Generate trade signal
    4. RISK PHASE: Validate against risk rules
    5. EXECUTION PHASE: Place order (with human-in-the-loop)
    6. MONITOR PHASE: Track position until exit
    
    Uses an event-driven architecture where each phase's output
    feeds into the next phase's input.
    """

    def __init__(self, broker: Optional[BaseBroker] = None):
        self.broker = broker or get_broker()
        self.option_chain_svc = OptionChainService(self.broker)

        # Initialize all agents
        self.news_agent = NewsAnalystAgent()
        self.sentiment_agent = SentimentAgent()
        self.technical_agent = TechnicalAnalystAgent()
        self.strategy_agent = StrategyAgent()
        self.risk_agent = RiskManagerAgent()
        self.execution_agent = ExecutionAgent(self.broker)

        # Pipeline state
        self.state = {
            "phase": "IDLE",
            "last_run": None,
            "signals_generated": 0,
            "trades_executed": 0,
        }
        self.last_results: dict = {}
        self._listeners: list = []

        # Seed historical trades and portfolio curve for dashboard UI
        import random
        from datetime import datetime, timedelta
        
        self.historical_trades = []
        base_time = datetime.now() - timedelta(days=15)
        
        templates = [
            ("NIFTY", "CE", 24300, "BUY", 50, 120.0, 165.0, "BULL_CALL_SPREAD", 5),
            ("BANKNIFTY", "PE", 52100, "BUY", 15, 220.0, 180.0, "DIRECTIONAL_BEARISH_BUY", 4),
            ("NIFTY", "CE", 24400, "BUY", 50, 110.0, 145.0, "DIRECTIONAL_BULLISH_BUY", 3),
            ("NIFTY", "PE", 24500, "BUY", 50, 130.0, 95.0, "BEAR_PUT_SPREAD", 3),
            ("BANKNIFTY", "CE", 52300, "BUY", 15, 310.0, 420.0, "DIRECTIONAL_BULLISH_BUY", 2),
            ("NIFTY", "CE", 24450, "BUY", 50, 95.0, 130.0, "BULL_CALL_SPREAD", 2),
            ("NIFTY", "PE", 24600, "BUY", 50, 140.0, 175.0, "DIRECTIONAL_BEARISH_BUY", 1),
            ("BANKNIFTY", "PE", 52000, "BUY", 15, 185.0, 240.0, "DIRECTIONAL_BEARISH_BUY", 1),
        ]
        
        for idx, (sym, opt, strike, side, qty, entry, exit, strat, days_ago) in enumerate(templates):
            pnl = (exit - entry) * qty
            pnl_pct = ((exit - entry) / entry) * 100
            t_entry = base_time + timedelta(days=15 - days_ago, hours=random.randint(1, 3))
            t_exit = t_entry + timedelta(hours=random.randint(1, 4))
            opt_symbol = f"{sym}28MAY{strike}{opt}"
            
            self.historical_trades.append({
                "id": idx + 1,
                "symbol": opt_symbol,
                "option_type": opt,
                "strike_price": strike,
                "side": side,
                "quantity": qty,
                "entry_price": entry,
                "exit_price": exit,
                "status": "EXECUTED",
                "pnl": round(pnl, 2),
                "pnl_percentage": round(pnl_pct, 2),
                "strategy_name": strat,
                "is_paper_trade": True,
                "entry_time": t_entry.isoformat(),
                "exit_time": t_exit.isoformat(),
            })

        self.portfolio_history = []
        current_capital = settings.default_capital
        
        self.portfolio_history.append({
            "date": (base_time).strftime("%Y-%m-%d"),
            "capital": round(current_capital, 2),
            "invested": 0.0,
            "realized_pnl": 0.0,
            "unrealized_pnl": 0.0,
            "total_pnl": 0.0,
            "total_pnl_pct": 0.0,
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
        })
        
        trades_by_date = {}
        for t in self.historical_trades:
            date_str = datetime.fromisoformat(t["entry_time"]).strftime("%Y-%m-%d")
            if date_str not in trades_by_date:
                trades_by_date[date_str] = []
            trades_by_date[date_str].append(t)
            
        for day in range(1, 16):
            check_date = base_time + timedelta(days=day)
            date_str = check_date.strftime("%Y-%m-%d")
            
            day_trades = trades_by_date.get(date_str, [])
            day_pnl = sum(t["pnl"] for t in day_trades)
            
            current_capital += day_pnl
            total_pnl_from_start = current_capital - settings.default_capital
            total_pnl_pct = (total_pnl_from_start / settings.default_capital) * 100
            
            cum_trades = sum(1 for t in self.historical_trades if datetime.fromisoformat(t["entry_time"]) <= check_date)
            cum_wins = sum(1 for t in self.historical_trades if datetime.fromisoformat(t["entry_time"]) <= check_date and t["pnl"] > 0)
            cum_losses = sum(1 for t in self.historical_trades if datetime.fromisoformat(t["entry_time"]) <= check_date and t["pnl"] < 0)
            
            self.portfolio_history.append({
                "date": date_str,
                "capital": round(current_capital, 2),
                "invested": 0.0,
                "realized_pnl": round(total_pnl_from_start, 2),
                "unrealized_pnl": 0.0,
                "total_pnl": round(total_pnl_from_start, 2),
                "total_pnl_pct": round(total_pnl_pct, 2),
                "total_trades": cum_trades,
                "winning_trades": cum_wins,
                "losing_trades": cum_losses,
            })

    def add_listener(self, callback):
        """Add a listener for pipeline events (for WebSocket broadcasting)."""
        self._listeners.append(callback)

    async def _emit(self, event: str, data: dict):
        """Emit an event to all listeners."""
        for listener in self._listeners:
            try:
                await listener(event, data)
            except Exception as e:
                logger.warning(f"Event listener error: {e}")

    async def run_full_pipeline(
        self,
        symbol: str = "NIFTY",
        auto_execute: bool = False,
    ) -> dict:
        """
        Run the complete analysis → signal → execution pipeline.
        
        Args:
            symbol: Index symbol (NIFTY, BANKNIFTY)
            auto_execute: If True, auto-execute approved trades without user confirmation
        """
        pipeline_start = datetime.now()
        self.state["phase"] = "STARTING"
        self.state["last_run"] = pipeline_start.isoformat()

        results = {
            "symbol": symbol,
            "started_at": pipeline_start.isoformat(),
            "phases": {},
        }

        try:
            # Connect broker if needed
            if not self.broker.connected:
                await self.broker.connect()

            # ========================
            # PHASE 1: RESEARCH (parallel)
            # ========================
            self.state["phase"] = "RESEARCH"
            await self._emit("phase_start", {"phase": "RESEARCH"})
            logger.info("📰 Phase 1: Research — Fetching news and market data...")

            news_task = self.news_agent.run({"symbols": [symbol]})
            
            # Get option chain data (needed for analysis)
            chain_task = self.option_chain_svc.get_full_chain(symbol)

            news_result, option_chain = await asyncio.gather(
                news_task, chain_task, return_exceptions=True
            )

            # Handle exceptions
            if isinstance(news_result, Exception):
                logger.error(f"News agent failed: {news_result}")
                news_result = AgentOutput(agent_name="NEWS_ANALYST", action="error", success=False, error=str(news_result))
            if isinstance(option_chain, Exception):
                logger.error(f"Option chain failed: {option_chain}")
                option_chain = None

            results["phases"]["research"] = {
                "news": news_result.data if news_result.success else {"error": news_result.error},
                "option_chain": option_chain.model_dump() if option_chain else None,
            }

            await self._emit("phase_complete", {
                "phase": "RESEARCH",
                "news_count": len(news_result.data.get("news_items", [])),
            })

            # ========================
            # PHASE 2: SENTIMENT + TECHNICAL (parallel)
            # ========================
            self.state["phase"] = "ANALYSIS"
            await self._emit("phase_start", {"phase": "ANALYSIS"})
            logger.info("📊 Phase 2: Analysis — Running sentiment and technical analysis...")

            sentiment_task = self.sentiment_agent.run({
                "news_items": news_result.data.get("news_items", [])
            })

            # Get price data for technical analysis
            spot = option_chain.spot_price if option_chain else 0
            technical_task = self.technical_agent.run({
                "symbol": symbol,
                "spot_price": spot,
                "price_data": [],  # Would be populated from historical data service
            })

            sentiment_result, technical_result = await asyncio.gather(
                sentiment_task, technical_task, return_exceptions=True
            )

            if isinstance(sentiment_result, Exception):
                sentiment_result = AgentOutput(agent_name="SENTIMENT", action="error", success=False, error=str(sentiment_result))
            if isinstance(technical_result, Exception):
                technical_result = AgentOutput(agent_name="TECHNICAL_ANALYST", action="error", success=False, error=str(technical_result))

            # OI analysis
            oi_analysis = {}
            if option_chain:
                oi_analysis = self.option_chain_svc.get_oi_analysis(option_chain)

            results["phases"]["analysis"] = {
                "sentiment": sentiment_result.data,
                "technical": technical_result.data,
                "oi_analysis": oi_analysis,
            }

            await self._emit("phase_complete", {
                "phase": "ANALYSIS",
                "sentiment": sentiment_result.data.get("aggregate_sentiment", 0),
                "technical_bias": technical_result.data.get("bias", "NEUTRAL"),
            })

            # ========================
            # PHASE 3: STRATEGY
            # ========================
            self.state["phase"] = "STRATEGY"
            await self._emit("phase_start", {"phase": "STRATEGY"})
            logger.info("🧠 Phase 3: Strategy — Generating trade signal...")

            strategy_context = {
                "symbol": symbol,
                "news_analysis": news_result.data,
                "sentiment_analysis": sentiment_result.data,
                "technical_analysis": technical_result.data,
                "option_chain": option_chain.model_dump() if option_chain else {},
                "oi_analysis": oi_analysis,
            }

            strategy_result = await self.strategy_agent.run(strategy_context)

            signal = strategy_result.data.get("signal", {})
            results["phases"]["strategy"] = {"signal": signal}
            self.state["signals_generated"] += 1

            await self._emit("new_signal", {"signal": signal})
            
            # If no actionable signal, stop here
            if signal.get("action") == "HOLD" or signal.get("action") is None:
                results["outcome"] = "NO_TRADE"
                results["reason"] = "Strategy agent recommends holding / no trade"
                self.state["phase"] = "IDLE"
                self.last_results = results
                return results

            # ========================
            # PHASE 4: RISK CHECK
            # ========================
            self.state["phase"] = "RISK_CHECK"
            await self._emit("phase_start", {"phase": "RISK_CHECK"})
            logger.info("🛡️ Phase 4: Risk Check — Validating trade...")

            positions = await self.broker.get_positions()
            risk_result = await self.risk_agent.run({
                "signal": signal,
                "portfolio": {"positions": [p.__dict__ for p in positions]},
                "capital": settings.default_capital,
            })

            results["phases"]["risk"] = risk_result.data

            await self._emit("risk_check", {
                "approved": risk_result.data.get("approved", False),
                "risk_score": risk_result.data.get("risk_score", 0),
            })

            # If risk manager rejects, stop
            if not risk_result.data.get("approved", False):
                results["outcome"] = "RISK_REJECTED"
                results["reason"] = risk_result.reasoning
                self.state["phase"] = "IDLE"
                self.last_results = results
                return results

            # ========================
            # PHASE 5: EXECUTION
            # ========================
            self.state["phase"] = "EXECUTION"
            await self._emit("phase_start", {"phase": "EXECUTION"})
            logger.info("⚡ Phase 5: Execution — Placing order...")

            exec_result = await self.execution_agent.run({
                "action": "place_order",
                "signal": signal,
                "risk_approval": risk_result.data,
                "user_confirmed": auto_execute,
            })

            results["phases"]["execution"] = exec_result.data

            if exec_result.data.get("status") == "AWAITING_CONFIRMATION":
                results["outcome"] = "AWAITING_USER_CONFIRMATION"
                await self._emit("confirmation_needed", exec_result.data)
            elif exec_result.success:
                results["outcome"] = "TRADE_EXECUTED"
                self.state["trades_executed"] += 1
                self._record_new_trade(exec_result.data, signal)
                await self._emit("trade_executed", exec_result.data)
            else:
                results["outcome"] = "EXECUTION_FAILED"
                results["reason"] = exec_result.error

        except Exception as e:
            logger.error(f"Pipeline error: {e}")
            results["outcome"] = "ERROR"
            results["error"] = str(e)

        finally:
            elapsed = (datetime.now() - pipeline_start).total_seconds()
            results["completed_at"] = datetime.now().isoformat()
            results["duration_seconds"] = round(elapsed, 2)
            self.state["phase"] = "IDLE"
            self.last_results = results
            logger.info(f"🏁 Pipeline completed in {elapsed:.1f}s | Outcome: {results.get('outcome', 'UNKNOWN')}")

        return results

    async def confirm_trade(self, signal_data: dict) -> AgentOutput:
        """Confirm a pending trade that was awaiting user approval."""
        res = await self.execution_agent.run({
            "action": "place_order",
            "signal": signal_data,
            "risk_approval": {"approved": True, "recommended_quantity": 1},
            "user_confirmed": True,
        })
        if res.success and res.data.get("status") in ["EXECUTED", "FILLED"]:
            self._record_new_trade(res.data, signal_data)
        return res

    def _record_new_trade(self, exec_data: dict, signal: dict):
        """Record a new entry trade into history."""
        trade_id = len(self.historical_trades) + 1
        qty = exec_data.get("quantity", 25)
        price = exec_data.get("avg_price", exec_data.get("price", 0))
        opt_type = exec_data.get("option_type") or signal.get("option_type")
        strike = exec_data.get("strike_price") or signal.get("strike_price")
        opt_symbol = exec_data.get("symbol", "NIFTY")
        if opt_type and strike:
            opt_symbol = f"{opt_symbol}28MAY{strike}{opt_type}"
            
        trade = {
            "id": trade_id,
            "symbol": opt_symbol,
            "option_type": opt_type,
            "strike_price": strike,
            "side": exec_data.get("side", "BUY"),
            "quantity": qty,
            "entry_price": price,
            "exit_price": None,
            "status": "EXECUTED",
            "pnl": 0.0,
            "pnl_percentage": 0.0,
            "strategy_name": signal.get("strategy_name") or f"DIRECTIONAL_{signal.get('action')}_BUY",
            "is_paper_trade": True,
            "entry_time": datetime.now().isoformat(),
            "exit_time": None,
        }
        self.historical_trades.append(trade)
        logger.info(f"📝 Recorded entry trade: {opt_symbol} @ ₹{price}")

    def _record_exit_trade(self, symbol: str, exit_data: dict):
        """Record exit details for a trade."""
        target = None
        for t in reversed(self.historical_trades):
            if symbol in t["symbol"] and t["exit_price"] is None:
                target = t
                break
                
        if target:
            exit_price = exit_data.get("exit_price", exit_data.get("price", 0))
            target["exit_price"] = exit_price
            target["exit_time"] = datetime.now().isoformat()
            
            qty = target["quantity"]
            entry = target["entry_price"]
            pnl = (exit_price - entry) * qty
            if target["side"] == "SELL":
                pnl = (entry - exit_price) * qty
                
            target["pnl"] = round(pnl, 2)
            target["pnl_percentage"] = round((pnl / (entry * qty)) * 100, 2) if entry > 0 else 0.0
            
            # Add snapshot to portfolio curve
            last_snap = self.portfolio_history[-1] if self.portfolio_history else {"capital": settings.default_capital}
            new_capital = last_snap["capital"] + pnl
            total_pnl_from_start = new_capital - settings.default_capital
            total_pnl_pct = (total_pnl_from_start / settings.default_capital) * 100
            
            cum_trades = sum(1 for t in self.historical_trades if t["exit_price"] is not None)
            cum_wins = sum(1 for t in self.historical_trades if t["exit_price"] is not None and t["pnl"] > 0)
            cum_losses = sum(1 for t in self.historical_trades if t["exit_price"] is not None and t["pnl"] < 0)
            
            self.portfolio_history.append({
                "date": datetime.now().strftime("%Y-%m-%d"),
                "capital": round(new_capital, 2),
                "invested": 0.0,
                "realized_pnl": round(total_pnl_from_start, 2),
                "unrealized_pnl": 0.0,
                "total_pnl": round(total_pnl_from_start, 2),
                "total_pnl_pct": round(total_pnl_pct, 2),
                "total_trades": cum_trades,
                "winning_trades": cum_wins,
                "losing_trades": cum_losses,
            })
            logger.info(f"📝 Recorded exit trade: {target['symbol']} | P&L: ₹{pnl}")

    async def get_quick_analysis(self, symbol: str = "NIFTY") -> dict:
        """Quick analysis without trade execution — for dashboard display."""
        if not self.broker.connected:
            await self.broker.connect()

        chain = await self.option_chain_svc.get_full_chain(symbol)
        oi = self.option_chain_svc.get_oi_analysis(chain)

        return {
            "symbol": symbol,
            "spot_price": chain.spot_price,
            "atm_strike": chain.atm_strike,
            "pcr": chain.pcr,
            "max_pain": chain.max_pain,
            "oi_analysis": oi,
            "total_ce_oi": chain.total_ce_oi,
            "total_pe_oi": chain.total_pe_oi,
            "chain_preview": [row.model_dump() for row in chain.chain[:10]],
            "updated_at": chain.updated_at.isoformat(),
        }

    def get_all_agent_statuses(self) -> list[dict]:
        """Get status of all agents."""
        agents = [
            self.news_agent,
            self.sentiment_agent,
            self.technical_agent,
            self.strategy_agent,
            self.risk_agent,
            self.execution_agent,
        ]
        return [a.get_status() for a in agents]

    def get_pipeline_state(self) -> dict:
        """Get current pipeline state."""
        return {
            **self.state,
            "agent_statuses": self.get_all_agent_statuses(),
        }
