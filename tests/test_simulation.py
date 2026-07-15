"""Tests for market simulation engine."""

import numpy as np
import pytest

from src.simulation.market import (
    VasicekModel,
    CIRModel,
    YieldCurveModel,
    CompetitorModel,
    CustomerDemandModel,
    MarketSimulator,
    MarketState,
    DEFAULT_SEGMENTS,
)


class TestVasicekModel:
    def test_mean_reversion(self):
        model = VasicekModel(speed=0.5, mean=0.04, volatility=0.001)
        rate = 0.08  # start far above mean

        for _ in range(1000):
            rate = model.step(rate)

        assert abs(rate - 0.04) < 0.02

    def test_no_negative_bias(self):
        model = VasicekModel(speed=0.15, mean=0.035, volatility=0.01)
        rates = [0.035]
        for _ in range(10000):
            rates.append(model.step(rates[-1]))

        assert abs(np.mean(rates) - 0.035) < 0.005


class TestCIRModel:
    def test_non_negative(self):
        model = CIRModel(speed=0.2, mean=0.01, volatility=0.1)
        rate = 0.001

        for _ in range(10000):
            rate = model.step(rate)
            assert rate >= 0

    def test_mean_reversion(self):
        model = CIRModel(speed=0.5, mean=0.04, volatility=0.02)
        rate = 0.01

        for _ in range(5000):
            rate = model.step(rate)

        assert abs(rate - 0.04) < 0.03


class TestYieldCurveModel:
    def test_curve_shape(self):
        model = YieldCurveModel()
        curve = model.compute_curve(0.04)

        assert len(curve) == 8
        assert np.all(curve > 0)
        assert np.all(curve < 0.20)

    def test_step(self):
        model = YieldCurveModel()
        new_rate, curve = model.step(0.04)

        assert np.isfinite(new_rate)
        assert new_rate >= 0
        assert len(curve) == 8


class TestCompetitorModel:
    def test_follows_market(self):
        model = CompetitorModel(reaction_speed=0.8, noise=0.0)
        state = MarketState(
            fed_rate=0.06, yield_curve=np.zeros(8),
            inflation=0.03, unemployment=0.04, gdp_growth=0.02,
            credit_spread=0.015, vix=18.0,
            competitor_loan_rate=0.07, competitor_deposit_rate=0.04,
            housing_index=300.0, consumer_confidence=100.0,
        )

        for _ in range(50):
            loan_rate, deposit_rate = model.step(state)

        assert abs(loan_rate - 0.09) < 0.02
        assert abs(deposit_rate - 0.055) < 0.02


class TestCustomerDemandModel:
    def test_demand_decreases_with_higher_rates(self):
        model = CustomerDemandModel()
        segment = DEFAULT_SEGMENTS[0]  # prime
        state = MarketState(
            fed_rate=0.04, yield_curve=np.zeros(8),
            inflation=0.03, unemployment=0.04, gdp_growth=0.02,
            credit_spread=0.015, vix=18.0,
            competitor_loan_rate=0.06, competitor_deposit_rate=0.04,
            housing_index=300.0, consumer_confidence=100.0,
        )

        np.random.seed(42)
        demands_low = [model.compute_loan_demand(0.05, 0.06, segment, state) for _ in range(100)]
        demands_high = [model.compute_loan_demand(0.09, 0.06, segment, state) for _ in range(100)]

        assert np.mean(demands_low) > np.mean(demands_high)


class TestMarketSimulator:
    def test_initialization(self):
        sim = MarketSimulator(seed=42)
        assert sim.state.fed_rate > 0
        assert len(sim.state.yield_curve) == 8

    def test_step(self):
        sim = MarketSimulator(seed=42)
        state = sim.step()
        assert state.timestamp == 1
        assert np.isfinite(state.fed_rate)

    def test_observation_vector(self):
        sim = MarketSimulator(seed=42)
        obs = sim.get_observation()
        assert len(obs) >= 15
        assert np.all(np.isfinite(obs))

    def test_deterministic_with_seed(self):
        sim1 = MarketSimulator(seed=123)
        sim2 = MarketSimulator(seed=123)

        for _ in range(10):
            s1 = sim1.step()
            s2 = sim2.step()
            assert s1.fed_rate == s2.fed_rate
