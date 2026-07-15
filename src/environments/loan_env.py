"""
Gymnasium environment for loan pricing optimization.

The agent sets interest rates for different loan products and customer segments.
Reward balances revenue (NIM), volume, credit risk, and market share.
"""

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from src.simulation.market import MarketSimulator, DEFAULT_SEGMENTS


class LoanPricingEnv(gym.Env):
    """
    RL environment for dynamic loan pricing.

    Observation space (18 dims):
        - Fed rate, yield curve (8 tenors), macro indicators
        - Current portfolio metrics (outstanding, delinquency rate, avg rate)

    Action space (5 dims, continuous):
        - Rate spread over base for each of 5 customer segments
        - Range: [-0.02, +0.08] (spread over fed rate)

    Reward:
        - Net interest income from new originations
        - Penalty for excessive default risk
        - Bonus for market share growth
        - Penalty for portfolio concentration
    """

    metadata = {"render_modes": ["human"]}

    def __init__(self, config: dict | None = None):
        super().__init__()
        self.config = config or {}
        self.simulator = MarketSimulator(seed=self.config.get("seed", 42))
        self.segments = DEFAULT_SEGMENTS
        self.max_steps = self.config.get("max_steps", 252)  # 1 trading year

        obs_dim = 18
        self.observation_space = spaces.Box(
            low=-1.0, high=2.0, shape=(obs_dim,), dtype=np.float32
        )

        self.action_space = spaces.Box(
            low=-0.02, high=0.08, shape=(len(self.segments),), dtype=np.float32
        )

        self.portfolio = None
        self.step_count = 0
        self.total_originations = 0
        self.total_defaults = 0
        self.cumulative_nim = 0.0

    def _get_obs(self) -> np.ndarray:
        market_obs = self.simulator.get_observation()
        portfolio_obs = np.array([
            self.portfolio["outstanding"] / 1e9,
            self.portfolio["delinquency_rate"],
            self.portfolio["avg_rate"],
        ], dtype=np.float32)
        return np.concatenate([market_obs, portfolio_obs])[:18]

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.simulator = MarketSimulator(seed=seed or 42)
        self.portfolio = {
            "outstanding": 500_000_000,
            "delinquency_rate": 0.025,
            "avg_rate": 0.055,
            "segment_exposure": np.array([0.3, 0.25, 0.15, 0.2, 0.1]),
        }
        self.step_count = 0
        self.total_originations = 0
        self.total_defaults = 0
        self.cumulative_nim = 0.0
        return self._get_obs(), {}

    def step(self, action: np.ndarray):
        action = np.clip(action, self.action_space.low, self.action_space.high)
        market = self.simulator.step()
        self.step_count += 1

        total_revenue = 0.0
        total_new_volume = 0.0
        total_defaults_this_step = 0.0
        market_share_delta = 0.0

        for i, (segment, spread) in enumerate(zip(self.segments, action)):
            our_rate = market.fed_rate + spread
            demand = self.simulator.demand_model.compute_loan_demand(
                our_rate, market.competitor_loan_rate, segment, market
            )

            avg_loan_size = 25000 + segment.credit_score_mean * 50
            new_volume = demand * avg_loan_size

            stress_factor = 1.0 + max(0, market.unemployment - 0.05) * 5
            default_rate = segment.default_probability * stress_factor
            if our_rate > market.competitor_loan_rate + 0.02:
                default_rate *= 1.3  # adverse selection

            revenue = new_volume * (our_rate - market.fed_rate) * (1 - default_rate)
            loss = new_volume * default_rate * 0.4  # 40% LGD

            total_revenue += revenue - loss
            total_new_volume += new_volume
            total_defaults_this_step += new_volume * default_rate

            rate_diff = market.competitor_loan_rate - our_rate
            market_share_delta += np.clip(rate_diff * segment.rate_sensitivity * 0.01, -0.005, 0.005)

        self.portfolio["outstanding"] += total_new_volume * 0.1
        self.portfolio["outstanding"] *= 0.995  # amortization
        nim = total_revenue / max(self.portfolio["outstanding"], 1e6)
        self.portfolio["avg_rate"] = 0.9 * self.portfolio["avg_rate"] + 0.1 * (
            market.fed_rate + np.mean(action)
        )
        self.portfolio["delinquency_rate"] = (
            0.95 * self.portfolio["delinquency_rate"]
            + 0.05 * total_defaults_this_step / max(total_new_volume, 1)
        )

        self.cumulative_nim += nim
        self.total_originations += total_new_volume

        reward = (
            nim * 1000  # scale NIM to meaningful range
            + market_share_delta * 50  # market share bonus
            - max(0, self.portfolio["delinquency_rate"] - 0.05) * 200  # risk penalty
            - np.std(self.portfolio["segment_exposure"]) * 10  # concentration penalty
        )

        terminated = self.step_count >= self.max_steps
        truncated = False

        info = {
            "nim": nim,
            "originations": total_new_volume,
            "delinquency_rate": self.portfolio["delinquency_rate"],
            "market_share_delta": market_share_delta,
            "fed_rate": market.fed_rate,
            "avg_loan_rate": market.fed_rate + np.mean(action),
        }

        return self._get_obs(), reward, terminated, truncated, info
