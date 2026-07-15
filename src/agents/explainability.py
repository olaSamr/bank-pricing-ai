"""
Explainability module for RL pricing decisions.

Uses policy gradient attribution and SHAP-style analysis to explain
why the agent chose specific pricing levels.
"""

import numpy as np
import torch
from dataclasses import dataclass

from src.agents.ppo import PPOAgent


@dataclass
class PricingExplanation:
    action: np.ndarray
    feature_importance: dict[str, float]
    top_drivers: list[tuple[str, float, str]]  # (feature, importance, direction)
    counterfactuals: list[dict]
    confidence_interval: tuple[float, float]


FEATURE_NAMES = [
    "fed_rate", "yield_1m", "yield_3m", "yield_6m", "yield_1y",
    "yield_2y", "yield_5y", "yield_10y", "yield_30y",
    "inflation", "unemployment", "gdp_growth", "credit_spread",
    "vix", "competitor_loan_rate", "competitor_deposit_rate",
    "housing_index", "consumer_confidence",
]


class PolicyExplainer:
    """Explains RL agent pricing decisions using gradient-based attribution."""

    def __init__(self, agent: PPOAgent):
        self.agent = agent
        self.network = agent.network

    def explain_action(self, obs: np.ndarray, action_idx: int = 0) -> PricingExplanation:
        obs_tensor = torch.FloatTensor(obs).unsqueeze(0).requires_grad_(True)

        action, _, _, _ = self.network.get_action_and_value(obs_tensor)
        target_action = action[0, action_idx]
        target_action.backward()

        gradients = obs_tensor.grad[0].numpy()
        importance = np.abs(gradients)
        importance = importance / (importance.sum() + 1e-8)

        feature_importance = {}
        for i, name in enumerate(FEATURE_NAMES[:len(importance)]):
            feature_importance[name] = float(importance[i])

        sorted_features = sorted(feature_importance.items(), key=lambda x: -x[1])
        top_drivers = []
        for name, imp in sorted_features[:5]:
            idx = FEATURE_NAMES.index(name)
            direction = "↑ increases rate" if gradients[idx] > 0 else "↓ decreases rate"
            top_drivers.append((name, imp, direction))

        counterfactuals = self._generate_counterfactuals(obs, action_idx)

        with torch.no_grad():
            features = self.network.get_features(torch.FloatTensor(obs).unsqueeze(0))
            mean = self.network.actor_mean(features)[0, action_idx].item()
            std = self.network.actor_log_std[action_idx].exp().item()
            ci = (mean - 1.96 * std, mean + 1.96 * std)

        return PricingExplanation(
            action=action.detach().numpy()[0],
            feature_importance=feature_importance,
            top_drivers=top_drivers,
            counterfactuals=counterfactuals,
            confidence_interval=ci,
        )

    def _generate_counterfactuals(
        self, obs: np.ndarray, action_idx: int, n_scenarios: int = 5
    ) -> list[dict]:
        counterfactuals = []
        perturbations = [
            ("fed_rate +50bp", 0, 0.005),
            ("fed_rate -50bp", 0, -0.005),
            ("unemployment +1%", 10, 0.01),
            ("vix doubles", 13, obs[13] if len(obs) > 13 else 0.18),
            ("competitor cuts 25bp", 14, -0.0025),
        ]

        with torch.no_grad():
            base_action = self.network.get_action_and_value(
                torch.FloatTensor(obs).unsqueeze(0)
            )[0][0, action_idx].item()

            for name, idx, delta in perturbations[:n_scenarios]:
                if idx >= len(obs):
                    continue
                perturbed = obs.copy()
                perturbed[idx] += delta
                new_action = self.network.get_action_and_value(
                    torch.FloatTensor(perturbed).unsqueeze(0)
                )[0][0, action_idx].item()

                counterfactuals.append({
                    "scenario": name,
                    "original_action": round(base_action, 5),
                    "new_action": round(new_action, 5),
                    "delta": round(new_action - base_action, 5),
                    "delta_bps": round((new_action - base_action) * 10000, 1),
                })

        return counterfactuals


class SHAPExplainer:
    """
    Kernel SHAP approximation for RL policy explanations.
    Samples coalition masks to estimate Shapley values.
    """

    def __init__(self, agent: PPOAgent, background_obs: np.ndarray | None = None):
        self.agent = agent
        self.background = background_obs if background_obs is not None else np.zeros(agent.obs_dim)

    def compute_shap_values(
        self, obs: np.ndarray, action_idx: int = 0, n_samples: int = 200
    ) -> np.ndarray:
        n_features = len(obs)
        shap_values = np.zeros(n_features)

        with torch.no_grad():
            full_pred = self.agent.network.get_action_and_value(
                torch.FloatTensor(obs).unsqueeze(0)
            )[0][0, action_idx].item()

            for _ in range(n_samples):
                mask = np.random.binomial(1, 0.5, n_features).astype(bool)

                coalition = np.where(mask, obs, self.background)
                coalition_pred = self.agent.network.get_action_and_value(
                    torch.FloatTensor(coalition).unsqueeze(0)
                )[0][0, action_idx].item()

                coalition_without = np.where(~mask, obs, self.background)
                without_pred = self.agent.network.get_action_and_value(
                    torch.FloatTensor(coalition_without).unsqueeze(0)
                )[0][0, action_idx].item()

                contribution = coalition_pred - without_pred
                shap_values[mask] += contribution / max(mask.sum(), 1)
                shap_values[~mask] -= contribution / max((~mask).sum(), 1)

        shap_values /= n_samples
        return shap_values
