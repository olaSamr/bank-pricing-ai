"""Tests for PPO agent."""

import numpy as np
import pytest
import tempfile
from pathlib import Path

from src.agents.ppo import PPOAgent, PPOConfig, RolloutBuffer
from src.models.networks import ActorCritic


class TestPPOAgent:
    def setup_method(self):
        self.obs_dim = 18
        self.action_dim = 5
        self.agent = PPOAgent(self.obs_dim, self.action_dim)

    def test_select_action(self):
        obs = np.random.randn(self.obs_dim).astype(np.float32)
        action, log_prob, value = self.agent.select_action(obs)

        assert action.shape == (self.action_dim,)
        assert np.isfinite(log_prob)
        assert np.isfinite(value)

    def test_select_action_deterministic(self):
        obs = np.random.randn(self.obs_dim).astype(np.float32)
        a1, _, _ = self.agent.select_action(obs, deterministic=True)
        a2, _, _ = self.agent.select_action(obs, deterministic=True)
        np.testing.assert_array_almost_equal(a1, a2)

    def test_update(self):
        buffer = RolloutBuffer(64, self.obs_dim, self.action_dim)

        for _ in range(64):
            obs = np.random.randn(self.obs_dim).astype(np.float32)
            action = np.random.randn(self.action_dim).astype(np.float32)
            buffer.store(obs, action, np.random.randn(), False, -1.0, 0.5)

        buffer.compute_gae(0.0, 0.99, 0.95)
        metrics = self.agent.update(buffer)

        assert "policy_loss" in metrics
        assert "value_loss" in metrics
        assert "entropy" in metrics
        assert all(np.isfinite(v) for v in metrics.values())

    def test_save_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = f"{tmpdir}/test_agent.pt"
            self.agent.total_steps = 1000
            self.agent.save(path)

            new_agent = PPOAgent(self.obs_dim, self.action_dim)
            new_agent.load(path)

            assert new_agent.total_steps == 1000

            obs = np.random.randn(self.obs_dim).astype(np.float32)
            a1, _, _ = self.agent.select_action(obs, deterministic=True)
            a2, _, _ = new_agent.select_action(obs, deterministic=True)
            np.testing.assert_array_almost_equal(a1, a2)


class TestRolloutBuffer:
    def test_store_and_retrieve(self):
        buffer = RolloutBuffer(100, 18, 5)

        for i in range(50):
            buffer.store(
                np.random.randn(18).astype(np.float32),
                np.random.randn(5).astype(np.float32),
                float(i), False, -1.0, 0.5,
            )

        assert buffer.ptr == 50
        assert not buffer.full

    def test_gae_computation(self):
        buffer = RolloutBuffer(10, 18, 5)

        for i in range(10):
            buffer.store(
                np.zeros(18, dtype=np.float32),
                np.zeros(5, dtype=np.float32),
                1.0, i == 9, -0.5, 1.0,
            )

        buffer.compute_gae(0.0, 0.99, 0.95)
        assert np.all(np.isfinite(buffer.advantages[:10]))
        assert np.all(np.isfinite(buffer.returns[:10]))

    def test_batch_generation(self):
        buffer = RolloutBuffer(64, 18, 5)
        for _ in range(64):
            buffer.store(
                np.random.randn(18).astype(np.float32),
                np.random.randn(5).astype(np.float32),
                1.0, False, -0.5, 1.0,
            )
        buffer.compute_gae(0.0, 0.99, 0.95)

        batches = list(buffer.get_batches(16))
        assert len(batches) == 4
        assert batches[0]["obs"].shape == (16, 18)


class TestActorCritic:
    def test_forward(self):
        import torch
        network = ActorCritic(18, 5)
        obs = torch.randn(4, 18)

        action, log_prob, entropy, value = network.get_action_and_value(obs)

        assert action.shape == (4, 5)
        assert log_prob.shape == (4,)
        assert entropy.shape == (4,)
        assert value.shape == (4, 1)

    def test_value_estimate(self):
        import torch
        network = ActorCritic(18, 5)
        obs = torch.randn(1, 18)

        value = network.get_value(obs)
        assert value.shape == (1, 1)
        assert torch.isfinite(value).all()
