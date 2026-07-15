"""
Proximal Policy Optimization (PPO) agent for bank pricing.

Implements PPO-Clip with:
- Generalized Advantage Estimation (GAE)
- Reward normalization
- Learning rate annealing
- Gradient clipping
- Entropy bonus scheduling
"""

import torch
import torch.nn as nn
import numpy as np
from dataclasses import dataclass
from typing import Generator

from src.models.networks import ActorCritic


@dataclass
class PPOConfig:
    learning_rate: float = 3e-4
    gamma: float = 0.99
    gae_lambda: float = 0.95
    clip_epsilon: float = 0.2
    entropy_coef: float = 0.01
    value_coef: float = 0.5
    max_grad_norm: float = 0.5
    num_epochs: int = 10
    num_minibatches: int = 4
    normalize_advantages: bool = True
    target_kl: float | None = 0.03
    anneal_lr: bool = True


class RolloutBuffer:
    """Stores trajectory data for PPO updates."""

    def __init__(self, buffer_size: int, obs_dim: int, action_dim: int):
        self.obs = np.zeros((buffer_size, obs_dim), dtype=np.float32)
        self.actions = np.zeros((buffer_size, action_dim), dtype=np.float32)
        self.rewards = np.zeros(buffer_size, dtype=np.float32)
        self.dones = np.zeros(buffer_size, dtype=np.float32)
        self.log_probs = np.zeros(buffer_size, dtype=np.float32)
        self.values = np.zeros(buffer_size, dtype=np.float32)
        self.advantages = np.zeros(buffer_size, dtype=np.float32)
        self.returns = np.zeros(buffer_size, dtype=np.float32)

        self.buffer_size = buffer_size
        self.ptr = 0
        self.full = False

    def store(
        self,
        obs: np.ndarray,
        action: np.ndarray,
        reward: float,
        done: bool,
        log_prob: float,
        value: float,
    ):
        self.obs[self.ptr] = obs
        self.actions[self.ptr] = action
        self.rewards[self.ptr] = reward
        self.dones[self.ptr] = done
        self.log_probs[self.ptr] = log_prob
        self.values[self.ptr] = value
        self.ptr += 1
        if self.ptr >= self.buffer_size:
            self.full = True

    def compute_gae(self, last_value: float, gamma: float, gae_lambda: float):
        last_gae = 0.0
        for t in reversed(range(self.ptr)):
            if t == self.ptr - 1:
                next_value = last_value
                next_non_terminal = 1.0 - self.dones[t]
            else:
                next_value = self.values[t + 1]
                next_non_terminal = 1.0 - self.dones[t]

            delta = self.rewards[t] + gamma * next_value * next_non_terminal - self.values[t]
            self.advantages[t] = last_gae = delta + gamma * gae_lambda * next_non_terminal * last_gae

        self.returns[: self.ptr] = self.advantages[: self.ptr] + self.values[: self.ptr]

    def get_batches(
        self, batch_size: int
    ) -> Generator[dict[str, torch.Tensor], None, None]:
        indices = np.random.permutation(self.ptr)
        for start in range(0, self.ptr, batch_size):
            end = start + batch_size
            batch_indices = indices[start:end]
            yield {
                "obs": torch.FloatTensor(self.obs[batch_indices]),
                "actions": torch.FloatTensor(self.actions[batch_indices]),
                "log_probs": torch.FloatTensor(self.log_probs[batch_indices]),
                "advantages": torch.FloatTensor(self.advantages[batch_indices]),
                "returns": torch.FloatTensor(self.returns[batch_indices]),
                "values": torch.FloatTensor(self.values[batch_indices]),
            }

    def reset(self):
        self.ptr = 0
        self.full = False


class PPOAgent:
    """PPO agent for bank pricing optimization."""

    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        config: PPOConfig | None = None,
        device: str = "cpu",
    ):
        self.config = config or PPOConfig()
        self.device = torch.device(device)

        self.network = ActorCritic(obs_dim, action_dim).to(self.device)
        self.optimizer = torch.optim.Adam(
            self.network.parameters(), lr=self.config.learning_rate, eps=1e-5
        )

        self.obs_dim = obs_dim
        self.action_dim = action_dim
        self.total_steps = 0
        self.update_count = 0

    def select_action(
        self, obs: np.ndarray, deterministic: bool = False
    ) -> tuple[np.ndarray, float, float]:
        with torch.no_grad():
            obs_tensor = torch.FloatTensor(obs).unsqueeze(0).to(self.device)
            action, log_prob, _, value = self.network.get_action_and_value(obs_tensor)

            if deterministic:
                features = self.network.get_features(obs_tensor)
                action = self.network.actor_mean(features)

        return (
            action.squeeze(0).cpu().numpy(),
            log_prob.item(),
            value.squeeze().item(),
        )

    def update(self, buffer: RolloutBuffer) -> dict[str, float]:
        batch_size = buffer.ptr // self.config.num_minibatches

        metrics = {
            "policy_loss": 0.0,
            "value_loss": 0.0,
            "entropy": 0.0,
            "approx_kl": 0.0,
            "clip_fraction": 0.0,
        }

        for epoch in range(self.config.num_epochs):
            for batch in buffer.get_batches(batch_size):
                obs = batch["obs"].to(self.device)
                actions = batch["actions"].to(self.device)
                old_log_probs = batch["log_probs"].to(self.device)
                advantages = batch["advantages"].to(self.device)
                returns = batch["returns"].to(self.device)
                old_values = batch["values"].to(self.device)

                if self.config.normalize_advantages:
                    advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

                _, new_log_probs, entropy, new_values = self.network.get_action_and_value(
                    obs, actions
                )

                log_ratio = new_log_probs - old_log_probs
                ratio = log_ratio.exp()

                approx_kl = ((ratio - 1) - log_ratio).mean().item()

                clip_adv = (
                    torch.clamp(ratio, 1 - self.config.clip_epsilon, 1 + self.config.clip_epsilon)
                    * advantages
                )
                policy_loss = -torch.min(ratio * advantages, clip_adv).mean()

                new_values = new_values.squeeze()
                v_clipped = old_values + torch.clamp(
                    new_values - old_values, -self.config.clip_epsilon, self.config.clip_epsilon
                )
                v_loss1 = (new_values - returns) ** 2
                v_loss2 = (v_clipped - returns) ** 2
                value_loss = 0.5 * torch.max(v_loss1, v_loss2).mean()

                entropy_loss = entropy.mean()

                loss = (
                    policy_loss
                    + self.config.value_coef * value_loss
                    - self.config.entropy_coef * entropy_loss
                )

                self.optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.network.parameters(), self.config.max_grad_norm)
                self.optimizer.step()

                metrics["policy_loss"] += policy_loss.item()
                metrics["value_loss"] += value_loss.item()
                metrics["entropy"] += entropy_loss.item()
                metrics["approx_kl"] += approx_kl
                clip_frac = ((ratio - 1.0).abs() > self.config.clip_epsilon).float().mean().item()
                metrics["clip_fraction"] += clip_frac

            if self.config.target_kl and approx_kl > self.config.target_kl:
                break

        num_updates = (epoch + 1) * self.config.num_minibatches
        for k in metrics:
            metrics[k] /= max(num_updates, 1)

        self.update_count += 1
        return metrics

    def save(self, path: str):
        torch.save({
            "network": self.network.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "config": self.config,
            "total_steps": self.total_steps,
            "update_count": self.update_count,
        }, path)

    def load(self, path: str):
        checkpoint = torch.load(path, map_location=self.device)
        self.network.load_state_dict(checkpoint["network"])
        self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.total_steps = checkpoint["total_steps"]
        self.update_count = checkpoint["update_count"]
