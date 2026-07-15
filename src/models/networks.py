"""
Neural network architectures for the pricing RL agents.

Features:
- Actor-Critic with shared feature extractor
- Self-attention over market signals for temporal awareness
- Separate value and policy heads with orthogonal initialization
"""

import torch
import torch.nn as nn
import numpy as np


def layer_init(layer: nn.Linear, std: float = np.sqrt(2), bias_const: float = 0.0):
    nn.init.orthogonal_(layer.weight, std)
    nn.init.constant_(layer.bias, bias_const)
    return layer


class MarketAttention(nn.Module):
    """Self-attention module for processing market signals."""

    def __init__(self, embed_dim: int, num_heads: int = 4):
        super().__init__()
        self.attention = nn.MultiheadAttention(embed_dim, num_heads, batch_first=True)
        self.norm = nn.LayerNorm(embed_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.dim() == 2:
            x = x.unsqueeze(1)
        attn_out, _ = self.attention(x, x, x)
        return self.norm(x + attn_out).squeeze(1)


class ActorCritic(nn.Module):
    """
    Actor-Critic network for continuous action pricing.

    Architecture:
        Input → Feature Extractor (shared) → Attention → [Actor Head, Critic Head]
        Actor: outputs mean and log_std for Gaussian policy
        Critic: outputs state value estimate
    """

    def __init__(self, obs_dim: int, action_dim: int, hidden_dim: int = 256):
        super().__init__()

        self.feature_extractor = nn.Sequential(
            layer_init(nn.Linear(obs_dim, hidden_dim)),
            nn.Tanh(),
            layer_init(nn.Linear(hidden_dim, hidden_dim)),
            nn.Tanh(),
        )

        self.attention = MarketAttention(hidden_dim, num_heads=4)

        self.actor_mean = nn.Sequential(
            layer_init(nn.Linear(hidden_dim, hidden_dim // 2)),
            nn.Tanh(),
            layer_init(nn.Linear(hidden_dim // 2, action_dim), std=0.01),
        )

        self.actor_log_std = nn.Parameter(torch.zeros(action_dim))

        self.critic = nn.Sequential(
            layer_init(nn.Linear(hidden_dim, hidden_dim // 2)),
            nn.Tanh(),
            layer_init(nn.Linear(hidden_dim // 2, 1), std=1.0),
        )

    def get_features(self, obs: torch.Tensor) -> torch.Tensor:
        features = self.feature_extractor(obs)
        return self.attention(features)

    def get_value(self, obs: torch.Tensor) -> torch.Tensor:
        features = self.get_features(obs)
        return self.critic(features)

    def get_action_and_value(
        self, obs: torch.Tensor, action: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        features = self.get_features(obs)

        action_mean = self.actor_mean(features)
        action_std = self.actor_log_std.exp().expand_as(action_mean)
        dist = torch.distributions.Normal(action_mean, action_std)

        if action is None:
            action = dist.sample()

        log_prob = dist.log_prob(action).sum(-1)
        entropy = dist.entropy().sum(-1)
        value = self.critic(features)

        return action, log_prob, entropy, value


class MultiAgentActorCritic(nn.Module):
    """
    Multi-agent architecture where loan, deposit, and fee agents
    share a common market understanding but have independent policies.
    """

    def __init__(
        self,
        obs_dim: int,
        loan_action_dim: int = 5,
        deposit_action_dim: int = 6,
        fee_action_dim: int = 7,
        hidden_dim: int = 256,
    ):
        super().__init__()

        self.shared_encoder = nn.Sequential(
            layer_init(nn.Linear(obs_dim, hidden_dim)),
            nn.Tanh(),
            layer_init(nn.Linear(hidden_dim, hidden_dim)),
            nn.Tanh(),
        )

        self.shared_attention = MarketAttention(hidden_dim)

        self.loan_head = ActorCriticHead(hidden_dim, loan_action_dim)
        self.deposit_head = ActorCriticHead(hidden_dim, deposit_action_dim)
        self.fee_head = ActorCriticHead(hidden_dim, fee_action_dim)

        self.coordination_layer = nn.Sequential(
            layer_init(nn.Linear(hidden_dim * 3, hidden_dim)),
            nn.Tanh(),
            layer_init(nn.Linear(hidden_dim, hidden_dim)),
        )

    def encode(self, obs: torch.Tensor) -> torch.Tensor:
        features = self.shared_encoder(obs)
        return self.shared_attention(features)

    def forward(self, obs: torch.Tensor) -> dict:
        shared_features = self.encode(obs)

        loan_features = self.loan_head.feature_transform(shared_features)
        deposit_features = self.deposit_head.feature_transform(shared_features)
        fee_features = self.fee_head.feature_transform(shared_features)

        coord_input = torch.cat([loan_features, deposit_features, fee_features], dim=-1)
        coordination_signal = self.coordination_layer(coord_input)

        return {
            "loan": self.loan_head(shared_features + coordination_signal),
            "deposit": self.deposit_head(shared_features + coordination_signal),
            "fee": self.fee_head(shared_features + coordination_signal),
        }


class ActorCriticHead(nn.Module):
    """Individual actor-critic head for one pricing domain."""

    def __init__(self, input_dim: int, action_dim: int):
        super().__init__()

        self.feature_transform = nn.Sequential(
            layer_init(nn.Linear(input_dim, input_dim // 2)),
            nn.Tanh(),
        )

        self.actor_mean = layer_init(nn.Linear(input_dim // 2, action_dim), std=0.01)
        self.actor_log_std = nn.Parameter(torch.zeros(action_dim))
        self.critic = layer_init(nn.Linear(input_dim // 2, 1), std=1.0)

    def forward(self, features: torch.Tensor) -> dict:
        transformed = self.feature_transform(features)
        mean = self.actor_mean(transformed)
        std = self.actor_log_std.exp()
        value = self.critic(transformed)
        return {"mean": mean, "std": std, "value": value}
