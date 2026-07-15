"""
Market simulation engine using stochastic interest rate models.

Implements Vasicek and CIR models for yield curve dynamics,
plus agent-based customer behavior and competitive response.
"""

import numpy as np
from dataclasses import dataclass, field


@dataclass
class MarketState:
    fed_rate: float
    yield_curve: np.ndarray  # [1m, 3m, 6m, 1y, 2y, 5y, 10y, 30y]
    inflation: float
    unemployment: float
    gdp_growth: float
    credit_spread: float
    vix: float
    competitor_loan_rate: float
    competitor_deposit_rate: float
    housing_index: float
    consumer_confidence: float
    timestamp: int = 0


@dataclass
class CustomerSegment:
    name: str
    size: int
    credit_score_mean: float
    credit_score_std: float
    rate_sensitivity: float  # elasticity of demand to rate changes
    loyalty_factor: float  # probability of staying despite better competitor offer
    default_probability: float
    prepayment_probability: float


DEFAULT_SEGMENTS = [
    CustomerSegment("prime", 10000, 750, 30, 1.2, 0.7, 0.02, 0.15),
    CustomerSegment("near_prime", 8000, 680, 40, 1.8, 0.5, 0.05, 0.10),
    CustomerSegment("subprime", 5000, 600, 50, 2.5, 0.3, 0.12, 0.05),
    CustomerSegment("super_prime", 3000, 800, 20, 0.8, 0.85, 0.005, 0.20),
    CustomerSegment("small_business", 2000, 720, 35, 1.5, 0.6, 0.04, 0.08),
]


class VasicekModel:
    """Short-rate model: dr = a(b - r)dt + σdW"""

    def __init__(self, speed: float = 0.15, mean: float = 0.035, volatility: float = 0.01):
        self.speed = speed
        self.mean = mean
        self.volatility = volatility

    def step(self, current_rate: float, dt: float = 1 / 252) -> float:
        drift = self.speed * (self.mean - current_rate) * dt
        diffusion = self.volatility * np.sqrt(dt) * np.random.randn()
        return current_rate + drift + diffusion


class CIRModel:
    """CIR model: dr = a(b - r)dt + σ√r dW (ensures non-negative rates)"""

    def __init__(self, speed: float = 0.2, mean: float = 0.04, volatility: float = 0.05):
        self.speed = speed
        self.mean = mean
        self.volatility = volatility

    def step(self, current_rate: float, dt: float = 1 / 252) -> float:
        rate = max(current_rate, 1e-6)
        drift = self.speed * (self.mean - rate) * dt
        diffusion = self.volatility * np.sqrt(rate * dt) * np.random.randn()
        return max(rate + drift + diffusion, 0.0)


class YieldCurveModel:
    """Nelson-Siegel-Svensson yield curve dynamics."""

    TENORS = np.array([1 / 12, 3 / 12, 6 / 12, 1, 2, 5, 10, 30])

    def __init__(self, short_rate_model: CIRModel | None = None):
        self.short_rate_model = short_rate_model or CIRModel()
        self.beta0 = 0.04  # long-term level
        self.beta1 = -0.02  # slope
        self.beta2 = 0.01  # curvature
        self.tau1 = 1.5
        self.tau2 = 5.0

    def compute_curve(self, short_rate: float) -> np.ndarray:
        t = self.TENORS
        factor1 = (1 - np.exp(-t / self.tau1)) / (t / self.tau1)
        factor2 = factor1 - np.exp(-t / self.tau1)
        factor3 = (1 - np.exp(-t / self.tau2)) / (t / self.tau2) - np.exp(-t / self.tau2)

        level = short_rate + self.beta0
        curve = level + self.beta1 * factor1 + self.beta2 * factor2
        noise = np.random.randn(len(t)) * 0.001
        return np.clip(curve + noise, 0.001, 0.20)

    def step(self, current_short_rate: float) -> tuple[float, np.ndarray]:
        new_rate = self.short_rate_model.step(current_short_rate)
        curve = self.compute_curve(new_rate)
        return new_rate, curve


class CompetitorModel:
    """Simulates competitor pricing behavior — follows market with noise and delay."""

    def __init__(self, reaction_speed: float = 0.3, noise: float = 0.002):
        self.reaction_speed = reaction_speed
        self.noise = noise
        self.loan_rate = 0.065
        self.deposit_rate = 0.04

    def step(self, market_state: MarketState) -> tuple[float, float]:
        target_loan = market_state.fed_rate + 0.03 + np.random.randn() * self.noise
        target_deposit = market_state.fed_rate - 0.005 + np.random.randn() * self.noise

        self.loan_rate += self.reaction_speed * (target_loan - self.loan_rate)
        self.deposit_rate += self.reaction_speed * (target_deposit - self.deposit_rate)

        self.loan_rate = np.clip(self.loan_rate, 0.02, 0.25)
        self.deposit_rate = np.clip(self.deposit_rate, 0.001, 0.15)

        return self.loan_rate, self.deposit_rate


class CustomerDemandModel:
    """Agent-based model of customer acquisition and attrition."""

    def __init__(self, segments: list[CustomerSegment] | None = None):
        self.segments = segments or DEFAULT_SEGMENTS

    def compute_loan_demand(
        self,
        our_rate: float,
        competitor_rate: float,
        segment: CustomerSegment,
        market: MarketState,
    ) -> int:
        rate_diff = our_rate - competitor_rate
        base_demand = segment.size * 0.02  # 2% of segment seeks loans per period

        confidence_factor = market.consumer_confidence / 100.0
        elasticity_effect = np.exp(-segment.rate_sensitivity * rate_diff)

        demand = base_demand * confidence_factor * elasticity_effect
        return max(0, int(np.random.poisson(max(demand, 0.1))))

    def compute_deposit_demand(
        self,
        our_rate: float,
        competitor_rate: float,
        segment: CustomerSegment,
        market: MarketState,
    ) -> float:
        rate_diff = our_rate - competitor_rate
        base_flow = segment.size * 5000  # avg deposit per customer

        loyalty_retention = segment.loyalty_factor
        rate_attraction = 1.0 + segment.rate_sensitivity * rate_diff

        net_flow = base_flow * (loyalty_retention + (1 - loyalty_retention) * rate_attraction)
        return max(0, net_flow * (1 + np.random.randn() * 0.05))

    def compute_attrition(
        self,
        our_rate: float,
        competitor_rate: float,
        segment: CustomerSegment,
    ) -> float:
        if competitor_rate > our_rate:
            gap = competitor_rate - our_rate
            churn_prob = (1 - segment.loyalty_factor) * min(gap * segment.rate_sensitivity * 10, 1.0)
        else:
            churn_prob = (1 - segment.loyalty_factor) * 0.01
        return churn_prob


class MarketSimulator:
    """Full market simulation orchestrator."""

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)
        np.random.seed(seed)

        self.yield_curve_model = YieldCurveModel()
        self.competitor_model = CompetitorModel()
        self.demand_model = CustomerDemandModel()

        self.state = MarketState(
            fed_rate=0.0425,
            yield_curve=self.yield_curve_model.compute_curve(0.0425),
            inflation=0.032,
            unemployment=0.038,
            gdp_growth=0.021,
            credit_spread=0.015,
            vix=18.0,
            competitor_loan_rate=0.065,
            competitor_deposit_rate=0.04,
            housing_index=310.0,
            consumer_confidence=102.0,
        )

    def step(self) -> MarketState:
        new_rate, new_curve = self.yield_curve_model.step(self.state.fed_rate)

        self.state.inflation += np.random.randn() * 0.001
        self.state.inflation = np.clip(self.state.inflation, -0.01, 0.12)

        self.state.unemployment += np.random.randn() * 0.001
        self.state.unemployment = np.clip(self.state.unemployment, 0.02, 0.15)

        self.state.gdp_growth += np.random.randn() * 0.002
        self.state.gdp_growth = np.clip(self.state.gdp_growth, -0.05, 0.08)

        self.state.vix += np.random.randn() * 1.5
        self.state.vix = np.clip(self.state.vix, 9, 80)

        self.state.consumer_confidence += np.random.randn() * 2.0
        self.state.consumer_confidence = np.clip(self.state.consumer_confidence, 50, 150)

        self.state.housing_index *= 1 + np.random.randn() * 0.005
        self.state.housing_index = np.clip(self.state.housing_index, 100, 600)

        comp_loan, comp_deposit = self.competitor_model.step(self.state)

        self.state.fed_rate = new_rate
        self.state.yield_curve = new_curve
        self.state.competitor_loan_rate = comp_loan
        self.state.competitor_deposit_rate = comp_deposit
        self.state.credit_spread = 0.01 + self.state.vix / 1000 + np.random.randn() * 0.002
        self.state.timestamp += 1

        return self.state

    def get_observation(self) -> np.ndarray:
        obs = np.concatenate([
            [self.state.fed_rate],
            self.state.yield_curve,
            [
                self.state.inflation,
                self.state.unemployment,
                self.state.gdp_growth,
                self.state.credit_spread,
                self.state.vix / 100,
                self.state.competitor_loan_rate,
                self.state.competitor_deposit_rate,
                self.state.housing_index / 500,
                self.state.consumer_confidence / 100,
            ],
        ])
        return obs.astype(np.float32)
