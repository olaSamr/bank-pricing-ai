"""Tests for custom Gymnasium environments."""

import numpy as np
import pytest

from src.environments.loan_env import LoanPricingEnv
from src.environments.deposit_env import DepositPricingEnv
from src.environments.fee_env import FeePricingEnv


class TestLoanPricingEnv:
    def setup_method(self):
        self.env = LoanPricingEnv({"seed": 42, "max_steps": 50})

    def test_reset(self):
        obs, info = self.env.reset(seed=42)
        assert obs.shape == (18,)
        assert not np.any(np.isnan(obs))

    def test_step_valid_action(self):
        self.env.reset(seed=42)
        action = np.array([0.03, 0.04, 0.06, 0.02, 0.035])
        obs, reward, terminated, truncated, info = self.env.step(action)

        assert obs.shape == (18,)
        assert isinstance(reward, float)
        assert not terminated
        assert "nim" in info
        assert "originations" in info

    def test_episode_terminates(self):
        self.env.reset(seed=42)
        action = self.env.action_space.sample()

        for _ in range(50):
            obs, reward, terminated, truncated, info = self.env.step(action)
            if terminated:
                break

        assert terminated

    def test_action_clipping(self):
        self.env.reset(seed=42)
        extreme_action = np.array([0.5, -0.5, 0.5, -0.5, 0.5])
        obs, reward, terminated, truncated, info = self.env.step(extreme_action)
        assert not np.any(np.isnan(obs))
        assert np.isfinite(reward)

    def test_observation_bounds(self):
        self.env.reset(seed=42)
        for _ in range(10):
            action = self.env.action_space.sample()
            obs, _, _, _, _ = self.env.step(action)
            assert np.all(np.isfinite(obs))


class TestDepositPricingEnv:
    def setup_method(self):
        self.env = DepositPricingEnv({"seed": 42, "max_steps": 50})

    def test_reset(self):
        obs, info = self.env.reset(seed=42)
        assert obs.shape == (20,)
        assert not np.any(np.isnan(obs))

    def test_step(self):
        self.env.reset(seed=42)
        action = np.array([0.035, 0.042, 0.045, 0.048, 0.050, 0.047])
        obs, reward, terminated, truncated, info = self.env.step(action)

        assert obs.shape == (20,)
        assert "avg_funding_cost" in info
        assert "total_deposits" in info
        assert info["total_deposits"] > 0

    def test_deposit_outflow_on_low_rates(self):
        self.env.reset(seed=42)
        low_rates = np.array([0.001, 0.001, 0.001, 0.001, 0.001, 0.001])
        initial_deposits = sum(self.env.balances)

        for _ in range(20):
            self.env.step(low_rates)

        final_deposits = sum(self.env.balances)
        assert final_deposits < initial_deposits


class TestFeePricingEnv:
    def setup_method(self):
        self.env = FeePricingEnv({"seed": 42, "max_steps": 50})

    def test_reset(self):
        obs, info = self.env.reset(seed=42)
        assert obs.shape == (22,)
        assert not np.any(np.isnan(obs))

    def test_step(self):
        self.env.reset(seed=42)
        action = np.array([0.7, 0.5, 0.4, 0.5, 0.7, 0.3, 0.3])
        obs, reward, terminated, truncated, info = self.env.step(action)

        assert obs.shape == (22,)
        assert "satisfaction" in info
        assert "customer_base" in info
        assert info["customer_base"] > 0

    def test_high_fees_hurt_satisfaction(self):
        self.env.reset(seed=42)
        max_fees = np.ones(7)
        initial_satisfaction = self.env.satisfaction

        for _ in range(30):
            self.env.step(max_fees)

        assert self.env.satisfaction < initial_satisfaction

    def test_low_fees_help_satisfaction(self):
        self.env.reset(seed=42)
        self.env.satisfaction = 50.0
        low_fees = np.ones(7) * 0.2

        for _ in range(30):
            self.env.step(low_fees)

        assert self.env.satisfaction > 50.0
