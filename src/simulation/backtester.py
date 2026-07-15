"""
Backtesting engine for RL pricing strategies.

Replays historical market scenarios and evaluates how the trained agent
would have performed vs baseline strategies.
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field

from src.agents.ppo import PPOAgent
from src.simulation.market import MarketSimulator


@dataclass
class BacktestResult:
    strategy_name: str
    total_return: float
    sharpe_ratio: float
    max_drawdown: float
    avg_nim: float
    avg_market_share: float
    daily_pnl: list[float] = field(default_factory=list)
    cumulative_pnl: list[float] = field(default_factory=list)
    actions_taken: list[np.ndarray] = field(default_factory=list)
    metrics_history: list[dict] = field(default_factory=list)


class PricingStrategy:
    """Base class for pricing strategies."""

    def get_action(self, obs: np.ndarray, market_state) -> np.ndarray:
        raise NotImplementedError


class FixedSpreadStrategy(PricingStrategy):
    """Benchmark: fixed spread over the base rate."""

    def __init__(self, spread: float = 0.03, action_dim: int = 5):
        self.spread = spread
        self.action_dim = action_dim

    def get_action(self, obs: np.ndarray, market_state) -> np.ndarray:
        return np.full(self.action_dim, self.spread)


class CompetitorMatchStrategy(PricingStrategy):
    """Benchmark: always match competitor pricing."""

    def __init__(self, action_dim: int = 5):
        self.action_dim = action_dim

    def get_action(self, obs: np.ndarray, market_state) -> np.ndarray:
        competitor_rate = market_state.competitor_loan_rate
        fed_rate = market_state.fed_rate
        spread = competitor_rate - fed_rate
        return np.full(self.action_dim, spread)


class RLStrategy(PricingStrategy):
    """RL agent strategy."""

    def __init__(self, agent: PPOAgent, deterministic: bool = True):
        self.agent = agent
        self.deterministic = deterministic

    def get_action(self, obs: np.ndarray, market_state) -> np.ndarray:
        action, _, _ = self.agent.select_action(obs, deterministic=self.deterministic)
        return action


class AdaptiveSpreadStrategy(PricingStrategy):
    """Benchmark: rule-based adaptive spread (widens in stress)."""

    def __init__(self, base_spread: float = 0.03, action_dim: int = 5):
        self.base_spread = base_spread
        self.action_dim = action_dim

    def get_action(self, obs: np.ndarray, market_state) -> np.ndarray:
        vix_factor = max(0, (market_state.vix - 20) / 40)
        unemployment_factor = max(0, (market_state.unemployment - 0.04) / 0.06)
        stress_adjustment = (vix_factor + unemployment_factor) * 0.02
        spread = self.base_spread + stress_adjustment
        return np.full(self.action_dim, spread)


class Backtester:
    """Runs backtests comparing multiple strategies over simulated history."""

    def __init__(self, num_days: int = 504, seed: int = 42):
        self.num_days = num_days
        self.seed = seed

    def run(
        self,
        strategies: dict[str, PricingStrategy],
        env_class=None,
        env_config: dict | None = None,
    ) -> dict[str, BacktestResult]:
        from src.environments.loan_env import LoanPricingEnv

        env_class = env_class or LoanPricingEnv
        env_config = env_config or {"max_steps": self.num_days, "seed": self.seed}

        results = {}

        for name, strategy in strategies.items():
            env = env_class(env_config)
            obs, _ = env.reset(seed=self.seed)

            daily_pnl = []
            cumulative_pnl = []
            actions = []
            metrics = []
            total_pnl = 0.0

            for day in range(self.num_days):
                action = strategy.get_action(obs, env.simulator.state)
                obs, reward, terminated, truncated, info = env.step(action)

                daily_pnl.append(reward)
                total_pnl += reward
                cumulative_pnl.append(total_pnl)
                actions.append(action.copy())
                metrics.append(info.copy())

                if terminated or truncated:
                    obs, _ = env.reset(seed=self.seed + day)

            returns = np.array(daily_pnl)
            sharpe = np.mean(returns) / (np.std(returns) + 1e-8) * np.sqrt(252)

            peak = np.maximum.accumulate(cumulative_pnl)
            drawdown = (np.array(cumulative_pnl) - peak) / (np.abs(peak) + 1e-8)
            max_dd = float(np.min(drawdown))

            avg_nim = np.mean([m.get("nim", 0) for m in metrics])
            avg_share = np.mean([m.get("market_share_delta", 0) for m in metrics])

            results[name] = BacktestResult(
                strategy_name=name,
                total_return=total_pnl,
                sharpe_ratio=sharpe,
                max_drawdown=max_dd,
                avg_nim=avg_nim,
                avg_market_share=avg_share,
                daily_pnl=daily_pnl,
                cumulative_pnl=cumulative_pnl,
                actions_taken=actions,
                metrics_history=metrics,
            )

        return results

    def generate_report(self, results: dict[str, BacktestResult]) -> pd.DataFrame:
        rows = []
        for name, result in results.items():
            rows.append({
                "Strategy": name,
                "Total Return": f"{result.total_return:.2f}",
                "Sharpe Ratio": f"{result.sharpe_ratio:.3f}",
                "Max Drawdown": f"{result.max_drawdown:.3%}",
                "Avg NIM (bps)": f"{result.avg_nim * 10000:.1f}",
                "Avg Market Share Δ": f"{result.avg_market_share * 10000:.2f}bp/day",
            })
        return pd.DataFrame(rows)
