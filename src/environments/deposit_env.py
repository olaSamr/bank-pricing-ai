"""
Gymnasium environment for deposit rate optimization.

The agent sets rates for different deposit products (savings, CDs, money market).
Goal: minimize funding costs while maintaining deposit base and liquidity.
"""

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from src.simulation.market import MarketSimulator


class DepositProduct:
    def __init__(self, name: str, term_months: int, min_balance: float, base_elasticity: float):
        self.name = name
        self.term_months = term_months
        self.min_balance = min_balance
        self.base_elasticity = base_elasticity


DEPOSIT_PRODUCTS = [
    DepositProduct("savings", 0, 100, 1.5),
    DepositProduct("money_market", 0, 10000, 2.0),
    DepositProduct("cd_3m", 3, 1000, 1.8),
    DepositProduct("cd_6m", 6, 1000, 1.6),
    DepositProduct("cd_12m", 12, 1000, 1.3),
    DepositProduct("cd_24m", 24, 5000, 1.0),
]


class DepositPricingEnv(gym.Env):
    """
    RL environment for deposit pricing.

    Observation (20 dims):
        - Market state (fed rate, yield curve, macro)
        - Current deposit balances per product
        - Net flow direction
        - Liquidity coverage ratio

    Action (6 dims, continuous):
        - Rate for each deposit product
        - Range: [0.0, 0.08]

    Reward:
        - Negative of funding cost (we want to minimize)
        - Bonus for stable/growing deposit base
        - Penalty for liquidity shortfall
        - Penalty for excessive rate vs competitors (margin erosion)
    """

    metadata = {"render_modes": ["human"]}

    def __init__(self, config: dict | None = None):
        super().__init__()
        self.config = config or {}
        self.simulator = MarketSimulator(seed=self.config.get("seed", 42))
        self.products = DEPOSIT_PRODUCTS
        self.max_steps = self.config.get("max_steps", 252)

        obs_dim = 20
        self.observation_space = spaces.Box(
            low=-1.0, high=3.0, shape=(obs_dim,), dtype=np.float32
        )
        self.action_space = spaces.Box(
            low=0.0, high=0.08, shape=(len(self.products),), dtype=np.float32
        )

        self.balances = None
        self.step_count = 0

    def _get_obs(self) -> np.ndarray:
        market_obs = self.simulator.get_observation()
        balance_obs = np.array([b / 1e9 for b in self.balances], dtype=np.float32)
        total = sum(self.balances)
        lcr = total / max(total * 0.1, 1)  # simplified LCR
        extra = np.array([lcr, self.net_flow / 1e8], dtype=np.float32)
        combined = np.concatenate([market_obs, balance_obs, extra])
        return combined[:20]

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.simulator = MarketSimulator(seed=seed or 42)
        self.balances = [
            2_000_000_000,   # savings
            1_500_000_000,   # money market
            800_000_000,     # cd 3m
            600_000_000,     # cd 6m
            1_000_000_000,   # cd 12m
            500_000_000,     # cd 24m
        ]
        self.net_flow = 0.0
        self.step_count = 0
        return self._get_obs(), {}

    def step(self, action: np.ndarray):
        action = np.clip(action, self.action_space.low, self.action_space.high)
        market = self.simulator.step()
        self.step_count += 1

        total_funding_cost = 0.0
        total_flow = 0.0
        liquidity_stress = 0.0

        for i, (product, rate) in enumerate(zip(self.products, action)):
            rate_vs_competitor = rate - market.competitor_deposit_rate
            rate_vs_fed = rate - market.fed_rate

            if rate_vs_competitor > 0:
                flow_factor = 1.0 + product.base_elasticity * rate_vs_competitor * 10
            else:
                flow_factor = 1.0 + product.base_elasticity * rate_vs_competitor * 20

            seasonal = 1.0 + 0.05 * np.sin(2 * np.pi * self.step_count / 252)
            flow = self.balances[i] * (flow_factor - 1.0) * 0.01 * seasonal
            flow += np.random.randn() * self.balances[i] * 0.002

            self.balances[i] += flow
            self.balances[i] = max(self.balances[i], 0)

            total_flow += flow
            total_funding_cost += self.balances[i] * rate / 252  # daily cost

            if product.term_months == 0 and flow < -self.balances[i] * 0.05:
                liquidity_stress += abs(flow) / self.balances[i] if self.balances[i] > 0 else 0

        self.net_flow = total_flow
        total_deposits = sum(self.balances)
        avg_cost = total_funding_cost * 252 / max(total_deposits, 1)

        nim_contribution = market.fed_rate - avg_cost

        reward = (
            nim_contribution * 500
            + np.clip(total_flow / 1e8, -2, 2) * 10  # deposit growth
            - liquidity_stress * 100  # liquidity penalty
            - max(0, avg_cost - market.fed_rate) * 200  # overpaying penalty
        )

        terminated = self.step_count >= self.max_steps
        truncated = False

        info = {
            "avg_funding_cost": avg_cost,
            "total_deposits": total_deposits,
            "net_flow": total_flow,
            "nim_contribution": nim_contribution,
            "liquidity_stress": liquidity_stress,
        }

        return self._get_obs(), reward, terminated, truncated, info
