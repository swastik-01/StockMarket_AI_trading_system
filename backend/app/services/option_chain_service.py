"""
StockMarket AI - Option Chain Service
Provides option chain analysis with Greeks, IV, OI analysis, PCR, and Max Pain calculations.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional
import math

import numpy as np
from loguru import logger

from app.models.schemas import (
    OptionChainResponse, OptionChainRow, OptionStrikeData,
    OptionGreeks, OptionType,
)
from app.services.broker_service import BaseBroker, OptionChainData


@dataclass
class GreeksResult:
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float


class OptionChainService:
    """
    High-level option chain analysis service.
    Provides Greeks calculation, IV analysis, OI tracking, PCR, and Max Pain.
    """

    def __init__(self, broker: BaseBroker):
        self.broker = broker

    async def get_full_chain(
        self, symbol: str, expiry: Optional[str] = None
    ) -> OptionChainResponse:
        """Fetch and analyze the full option chain with Greeks."""
        raw = await self.broker.get_option_chain(symbol, expiry)
        available_expiries = await self.broker.get_available_expiries(symbol)

        spot = raw.spot_price
        atm_strike = self._find_atm_strike(spot, raw.strikes)
        days_to_expiry = self._calc_days_to_expiry(raw.expiry)

        chain: list[OptionChainRow] = []
        total_ce_oi = 0
        total_pe_oi = 0
        oi_by_strike: dict[float, dict] = {}

        for strike_data in raw.strikes:
            sp = strike_data.get("strike_price", 0)

            # Calculate Greeks for CE
            ce_greeks = None
            ce_iv = strike_data.get("ce_iv", 0)
            if ce_iv and ce_iv > 0 and spot > 0:
                ce_greeks = self._calculate_greeks(
                    spot, sp, ce_iv / 100.0, days_to_expiry, 0.065, "CE"
                )

            # Calculate Greeks for PE
            pe_greeks = None
            pe_iv = strike_data.get("pe_iv", 0)
            if pe_iv and pe_iv > 0 and spot > 0:
                pe_greeks = self._calculate_greeks(
                    spot, sp, pe_iv / 100.0, days_to_expiry, 0.065, "PE"
                )

            ce_data = OptionStrikeData(
                strike_price=sp,
                option_type=OptionType.CE,
                ltp=strike_data.get("ce_ltp", 0),
                volume=strike_data.get("ce_volume", 0),
                oi=strike_data.get("ce_oi", 0),
                oi_change=strike_data.get("ce_oi_change", 0),
                iv=ce_iv,
                bid_price=strike_data.get("ce_bid"),
                ask_price=strike_data.get("ce_ask"),
                greeks=OptionGreeks(**ce_greeks.__dict__) if ce_greeks else None,
            )

            pe_data = OptionStrikeData(
                strike_price=sp,
                option_type=OptionType.PE,
                ltp=strike_data.get("pe_ltp", 0),
                volume=strike_data.get("pe_volume", 0),
                oi=strike_data.get("pe_oi", 0),
                oi_change=strike_data.get("pe_oi_change", 0),
                iv=pe_iv,
                bid_price=strike_data.get("pe_bid"),
                ask_price=strike_data.get("pe_ask"),
                greeks=OptionGreeks(**pe_greeks.__dict__) if pe_greeks else None,
            )

            total_ce_oi += ce_data.oi
            total_pe_oi += pe_data.oi

            oi_by_strike[sp] = {
                "ce_oi": ce_data.oi,
                "pe_oi": pe_data.oi,
                "ce_ltp": ce_data.ltp,
                "pe_ltp": pe_data.ltp,
            }

            chain.append(OptionChainRow(
                strike_price=sp,
                ce=ce_data,
                pe=pe_data,
                is_atm=(sp == atm_strike),
            ))

        pcr = total_pe_oi / total_ce_oi if total_ce_oi > 0 else 0
        max_pain = self._calculate_max_pain(oi_by_strike, spot)

        return OptionChainResponse(
            symbol=symbol,
            spot_price=spot,
            expiry_date=raw.expiry,
            available_expiries=available_expiries,
            atm_strike=atm_strike,
            max_pain=max_pain,
            pcr=round(pcr, 4),
            total_ce_oi=total_ce_oi,
            total_pe_oi=total_pe_oi,
            chain=chain,
            updated_at=datetime.now(),
        )

    def _find_atm_strike(self, spot: float, strikes: list[dict]) -> float:
        """Find the At-The-Money strike closest to spot price."""
        if not strikes:
            return spot
        strike_prices = [s.get("strike_price", 0) for s in strikes]
        return min(strike_prices, key=lambda x: abs(x - spot))

    def _calc_days_to_expiry(self, expiry: str) -> float:
        """Calculate days to expiry from expiry date string."""
        try:
            if not expiry:
                return 7.0  # Default
            exp_date = datetime.strptime(expiry, "%Y-%m-%d")
            delta = (exp_date - datetime.now()).total_seconds() / 86400.0
            return max(delta, 0.001)  # Avoid division by zero
        except (ValueError, TypeError):
            return 7.0

    def _calculate_greeks(
        self,
        spot: float,
        strike: float,
        iv: float,
        days_to_expiry: float,
        risk_free_rate: float,
        option_type: str,
    ) -> GreeksResult:
        """
        Calculate option Greeks using Black-Scholes model.
        
        Args:
            spot: Current underlying price
            strike: Strike price
            iv: Implied volatility (as decimal, e.g., 0.15 for 15%)
            days_to_expiry: Days until expiry
            risk_free_rate: Risk-free interest rate (annual)
            option_type: "CE" or "PE"
        """
        try:
            T = days_to_expiry / 365.0
            if T <= 0 or iv <= 0 or spot <= 0 or strike <= 0:
                return GreeksResult(0, 0, 0, 0, 0)

            d1 = (math.log(spot / strike) + (risk_free_rate + 0.5 * iv ** 2) * T) / (iv * math.sqrt(T))
            d2 = d1 - iv * math.sqrt(T)

            # Standard normal CDF and PDF
            from scipy.stats import norm
            n_d1 = norm.cdf(d1)
            n_d2 = norm.cdf(d2)
            n_d1_neg = norm.cdf(-d1)
            n_d2_neg = norm.cdf(-d2)
            pdf_d1 = norm.pdf(d1)

            if option_type == "CE":
                delta = round(n_d1, 6)
                rho = round(strike * T * math.exp(-risk_free_rate * T) * n_d2 / 100, 6)
            else:
                delta = round(n_d1 - 1, 6)
                rho = round(-strike * T * math.exp(-risk_free_rate * T) * n_d2_neg / 100, 6)

            gamma = round(pdf_d1 / (spot * iv * math.sqrt(T)), 6)

            theta_common = -(spot * pdf_d1 * iv) / (2 * math.sqrt(T))
            if option_type == "CE":
                theta = round((theta_common - risk_free_rate * strike * math.exp(-risk_free_rate * T) * n_d2) / 365, 6)
            else:
                theta = round((theta_common + risk_free_rate * strike * math.exp(-risk_free_rate * T) * n_d2_neg) / 365, 6)

            vega = round(spot * pdf_d1 * math.sqrt(T) / 100, 6)

            return GreeksResult(
                delta=delta,
                gamma=gamma,
                theta=theta,
                vega=vega,
                rho=rho,
            )
        except Exception as e:
            logger.warning(f"Greeks calculation error for {option_type} {strike}: {e}")
            return GreeksResult(0, 0, 0, 0, 0)

    def _calculate_max_pain(self, oi_by_strike: dict, spot: float) -> float:
        """
        Calculate Max Pain — the strike price at which option writers have 
        the least financial liability (maximum pain for option buyers).
        """
        if not oi_by_strike:
            return spot

        min_pain = float("inf")
        max_pain_strike = spot

        strikes = sorted(oi_by_strike.keys())

        for test_strike in strikes:
            total_pain = 0.0
            for strike, data in oi_by_strike.items():
                # CE pain: max(0, test_strike - strike) * ce_oi
                ce_pain = max(0, test_strike - strike) * data.get("ce_oi", 0)
                # PE pain: max(0, strike - test_strike) * pe_oi
                pe_pain = max(0, strike - test_strike) * data.get("pe_oi", 0)
                total_pain += ce_pain + pe_pain

            if total_pain < min_pain:
                min_pain = total_pain
                max_pain_strike = test_strike

        return max_pain_strike

    def calculate_iv_percentile(self, current_iv: float, historical_ivs: list[float]) -> float:
        """
        Calculate IV percentile — what % of historical IV readings 
        are below the current IV.
        """
        if not historical_ivs or current_iv <= 0:
            return 50.0
        below = sum(1 for iv in historical_ivs if iv < current_iv)
        return round((below / len(historical_ivs)) * 100, 2)

    def get_oi_analysis(self, chain: OptionChainResponse) -> dict:
        """Analyze OI patterns to identify support/resistance levels."""
        ce_oi_map = {}
        pe_oi_map = {}
        ce_oi_change_map = {}
        pe_oi_change_map = {}

        for row in chain.chain:
            if row.ce:
                ce_oi_map[row.strike_price] = row.ce.oi
                ce_oi_change_map[row.strike_price] = row.ce.oi_change
            if row.pe:
                pe_oi_map[row.strike_price] = row.pe.oi
                pe_oi_change_map[row.strike_price] = row.pe.oi_change

        # Highest OI strikes = key support/resistance
        max_ce_oi_strike = max(ce_oi_map, key=ce_oi_map.get) if ce_oi_map else 0
        max_pe_oi_strike = max(pe_oi_map, key=pe_oi_map.get) if pe_oi_map else 0

        # Highest OI change = smart money activity
        max_ce_oi_change_strike = max(ce_oi_change_map, key=lambda k: abs(ce_oi_change_map[k])) if ce_oi_change_map else 0
        max_pe_oi_change_strike = max(pe_oi_change_map, key=lambda k: abs(pe_oi_change_map[k])) if pe_oi_change_map else 0

        return {
            "resistance": max_ce_oi_strike,  # Highest CE OI = resistance
            "support": max_pe_oi_strike,      # Highest PE OI = support
            "ce_oi_buildup_strike": max_ce_oi_change_strike,
            "pe_oi_buildup_strike": max_pe_oi_change_strike,
            "pcr": chain.pcr,
            "pcr_interpretation": self._interpret_pcr(chain.pcr),
            "max_pain": chain.max_pain,
        }

    def _interpret_pcr(self, pcr: float) -> str:
        """Interpret Put-Call Ratio for market sentiment."""
        if pcr > 1.5:
            return "EXTREMELY_BULLISH"  # High PE writing = bullish
        elif pcr > 1.2:
            return "BULLISH"
        elif pcr > 0.8:
            return "NEUTRAL"
        elif pcr > 0.5:
            return "BEARISH"
        else:
            return "EXTREMELY_BEARISH"  # Low PCR = bearish
