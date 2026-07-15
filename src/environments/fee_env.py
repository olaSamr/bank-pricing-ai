"""
Gymnasium environment for bank fee structure optimization.

The agent dynamically adjusts fees (overdraft, maintenance, wire, ATM, etc.)
to maximize fee income while managing customer satisfaction and regulatory risk.
"""

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from src.simulation.market import MarketSimulator


class FeeProduct:
    def __init__(
        self,
        name: str,
        base_fee: float,
        volume_per_1000_customers: float,
        sensitivity: float,
        regulatory_cap: float,
    ):
        self.name = name
        self.base_fee = base_fee
        self.volume_per_1000_customers = volume_per_1000_customers
        self.sensitivity = sensitivity
        self.regulatory_cap = regulatory_cap


FEE_PRODUCTS = [
    FeeProduct("overdraft", 35.0, 150, 2.0, 40.0),
    FeeProduct("monthly_maintenance", 12.0, 1000, 1.5, 25.0),
    FeeProduct("wire_transfer", 25.0, 50, 0.8, 50.0),
    FeeProduct("atm_out_of_network", 3.0, 400, 1.2, 5.0),
    FeeProduct("insufficient_funds", 30.0, 80, 2.2, 36.0),
    FeeProduct("paper_statement", 5.0, 200, 0.5, 10.0),
    FeeProduct("account_closure_early", 25.0, 10, 0.3, 50.0),
]


class FeePricingEnv(gym.Env):
    """
    RL environment for fee optimization.

    Observation (22 dims):
        - Market indicators
        - Customer base size and satisfaction score
        - Current fee revenue run rate
        - Competitor fee levels
        - Regulatory pressure indicator

    Action (7 dims, continuous):
        - Fee level for each product (normalized 0-1, scaled to product range)

    Reward:
        - Fee income generated
        - Customer satisfaction (affects long-term revenue via attrition)
        - Regulatory compliance bonus
        - Cross-sell opportunity from satisfied customers
    """

    metadata = {"render_modes": ["human"]}

    def __init__(self, config: dict | None = None):
        super().__init__()
        self.config = config or {}
        self.simulator = MarketSimulator(seed=self.config.get("seed", 42))
        self.products = FEE_PRODUCTS
        self.max_steps = self.config.get("max_steps", 252)

        obs_dim = 22
        self.observation_space = spaces.Box(
            low=-1.0, high=3.0, shape=(obs_dim,), dtype=np.float32
        )
        self.action_space = spaces.Box(
            low=0.0, high=1.0, shape=(len(self.products),), dtype=np.float32
        )

        self.customer_base = None
        self.satisfaction = None
        self.step_count = 0

    def _get_obs(self) -> np.ndarray:
        market_obs = self.simulator.get_observation()
        state_obs = np.array([
            self.customer_base / 100_000,
            self.satisfaction / 100,
            self.fee_revenue_rate / 1e6,
            self.regulatory_pressure,
            self.competitor_fee_index,
        ], dtype=np.float32)
        combined = np.concatenate([market_obs, state_obs])
        return combined[:22]

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.simulator = MarketSimulator(seed=seed or 42)
        self.customer_base = 50_000
        self.satisfaction = 72.0  # NPS-like score (0-100)
        self.fee_revenue_rate = 2_000_000  # annual run rate
        self.regulatory_pressure = 0.3  # 0=no scrutiny, 1=high scrutiny
        self.competitor_fee_index = 1.0  # 1.0 = at market avg
        self.step_count = 0
        return self._get_obs(), {}

    def step(self, action: np.ndarray):
        action = np.clip(action, 0, 1)
        market = self.simulator.step()
        self.step_count += 1

        total_fee_income = 0.0
        satisfaction_impact = 0.0

        for i, (product, level) in enumerate(zip(self.products, action)):
            fee = level * product.regulatory_cap
            fee_vs_base = fee / product.base_fee

            volume_factor = np.exp(-product.sensitivity * max(0, fee_vs_base - 1))
            volume = (
                product.volume_per_1000_customers
                * (self.customer_base / 1000)
                * volume_factor
                / 252
            )

            income = volume * fee
            total_fee_income += income

            if fee > product.base_fee * 1.2:
                satisfaction_impact -= product.sensitivity * (fee_vs_base - 1.2) * 0.5
            elif fee < product.base_fee * 0.8:
                satisfaction_impact += 0.2

            if fee > product.regulatory_cap * 0.9:
                self.regulatory_pressure += 0.005

        self.satisfaction += satisfaction_impact
        self.satisfaction = np.clip(self.satisfaction, 0, 100)

        churn_rate = max(0, (70 - self.satisfaction) / 1000)
        new_customers = int(self.customer_base * 0.001 * (self.satisfaction / 70))
        lost_customers = int(self.customer_base * churn_rate)
        self.customer_base += new_customers - lost_customers
        self.customer_base = max(1000, self.customer_base)

        self.regulatory_pressure *= 0.99  # decays naturally
        self.regulatory_pressure = np.clip(self.regulatory_pressure, 0, 1)

        self.fee_revenue_rate = total_fee_income * 252
        self.competitor_fee_index = 1.0 + np.random.randn() * 0.05

        reward = (
            total_fee_income / 10000  # daily fee income
            + (self.satisfaction - 70) * 0.5  # satisfaction above/below target
            - self.regulatory_pressure * 20  # regulatory risk
            + (new_customers - lost_customers) * 0.1  # net customer growth
        )

        terminated = self.step_count >= self.max_steps
        truncated = False

        info = {
            "fee_income_daily": total_fee_income,
            "fee_income_annual": self.fee_revenue_rate,
            "satisfaction": self.satisfaction,
            "customer_base": self.customer_base,
            "regulatory_pressure": self.regulatory_pressure,
            "churn_rate": churn_rate,
        }

        return self._get_obs(), reward, terminated, truncated, info
