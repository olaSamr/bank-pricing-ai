"""
Training orchestrator for multi-agent bank pricing system.

Trains independent PPO agents for loan, deposit, and fee pricing,
with optional coordination through shared market observations.
"""

import time
import argparse
from pathlib import Path

import numpy as np
import yaml

from src.agents.ppo import PPOAgent, PPOConfig, RolloutBuffer
from src.environments.loan_env import LoanPricingEnv
from src.environments.deposit_env import DepositPricingEnv
from src.environments.fee_env import FeePricingEnv


def train_single_agent(
    env_class,
    env_config: dict,
    ppo_config: PPOConfig,
    total_timesteps: int = 500_000,
    rollout_steps: int = 2048,
    log_interval: int = 10,
    save_path: str | None = None,
    agent_name: str = "agent",
) -> PPOAgent:
    env = env_class(env_config)
    obs_dim = env.observation_space.shape[0]
    action_dim = env.action_space.shape[0]

    agent = PPOAgent(obs_dim, action_dim, ppo_config)
    buffer = RolloutBuffer(rollout_steps, obs_dim, action_dim)

    obs, _ = env.reset()
    episode_rewards = []
    current_episode_reward = 0.0
    num_episodes = 0
    best_avg_reward = -float("inf")

    print(f"\n{'='*60}")
    print(f"Training {agent_name} | obs_dim={obs_dim}, action_dim={action_dim}")
    print(f"Total timesteps: {total_timesteps:,} | Rollout: {rollout_steps}")
    print(f"{'='*60}\n")

    start_time = time.time()
    num_updates = total_timesteps // rollout_steps

    for update in range(1, num_updates + 1):
        if ppo_config.anneal_lr:
            frac = 1.0 - (update - 1) / num_updates
            lr = frac * ppo_config.learning_rate
            for param_group in agent.optimizer.param_groups:
                param_group["lr"] = lr

        buffer.reset()

        for step in range(rollout_steps):
            action, log_prob, value = agent.select_action(obs)
            next_obs, reward, terminated, truncated, info = env.step(action)

            buffer.store(obs, action, reward, terminated or truncated, log_prob, value)
            current_episode_reward += reward
            agent.total_steps += 1

            if terminated or truncated:
                episode_rewards.append(current_episode_reward)
                current_episode_reward = 0.0
                num_episodes += 1
                obs, _ = env.reset()
            else:
                obs = next_obs

        _, _, last_value = agent.select_action(obs)
        buffer.compute_gae(last_value, ppo_config.gamma, ppo_config.gae_lambda)

        metrics = agent.update(buffer)

        if update % log_interval == 0:
            elapsed = time.time() - start_time
            fps = agent.total_steps / elapsed

            recent_rewards = episode_rewards[-20:] if episode_rewards else [0]
            avg_reward = np.mean(recent_rewards)

            print(
                f"[{agent_name}] Update {update}/{num_updates} | "
                f"Steps: {agent.total_steps:,} | "
                f"FPS: {fps:.0f} | "
                f"Avg Reward: {avg_reward:.2f} | "
                f"Policy Loss: {metrics['policy_loss']:.4f} | "
                f"Value Loss: {metrics['value_loss']:.4f} | "
                f"Entropy: {metrics['entropy']:.4f} | "
                f"KL: {metrics['approx_kl']:.4f}"
            )

            if avg_reward > best_avg_reward and save_path:
                best_avg_reward = avg_reward
                agent.save(f"{save_path}/{agent_name}_best.pt")

    if save_path:
        agent.save(f"{save_path}/{agent_name}_final.pt")
        print(f"\n✓ {agent_name} saved to {save_path}/")

    return agent


def train_all_agents(config_path: str = "configs/training.yaml"):
    config_file = Path(config_path)
    if config_file.exists():
        with open(config_file) as f:
            config = yaml.safe_load(f)
    else:
        config = get_default_config()

    save_dir = Path(config.get("save_dir", "checkpoints"))
    save_dir.mkdir(parents=True, exist_ok=True)

    ppo_config = PPOConfig(**config.get("ppo", {}))
    total_timesteps = config.get("total_timesteps", 500_000)

    print("\n" + "█" * 60)
    print("  BANK PRICING AI — Multi-Agent Training")
    print("█" * 60)

    agents = {}

    print("\n▶ Phase 1: Training Loan Pricing Agent")
    agents["loan"] = train_single_agent(
        LoanPricingEnv,
        config.get("loan_env", {}),
        ppo_config,
        total_timesteps=total_timesteps,
        save_path=str(save_dir),
        agent_name="loan_agent",
    )

    print("\n▶ Phase 2: Training Deposit Pricing Agent")
    agents["deposit"] = train_single_agent(
        DepositPricingEnv,
        config.get("deposit_env", {}),
        ppo_config,
        total_timesteps=total_timesteps,
        save_path=str(save_dir),
        agent_name="deposit_agent",
    )

    print("\n▶ Phase 3: Training Fee Pricing Agent")
    agents["fee"] = train_single_agent(
        FeePricingEnv,
        config.get("fee_env", {}),
        ppo_config,
        total_timesteps=total_timesteps,
        save_path=str(save_dir),
        agent_name="fee_agent",
    )

    print("\n" + "█" * 60)
    print("  Training Complete!")
    print("█" * 60)

    return agents


def get_default_config() -> dict:
    return {
        "total_timesteps": 500_000,
        "save_dir": "checkpoints",
        "ppo": {
            "learning_rate": 3e-4,
            "gamma": 0.99,
            "gae_lambda": 0.95,
            "clip_epsilon": 0.2,
            "entropy_coef": 0.01,
            "num_epochs": 10,
            "num_minibatches": 4,
        },
        "loan_env": {"max_steps": 252, "seed": 42},
        "deposit_env": {"max_steps": 252, "seed": 42},
        "fee_env": {"max_steps": 252, "seed": 42},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train bank pricing RL agents")
    parser.add_argument("--config", type=str, default="configs/training.yaml")
    parser.add_argument("--timesteps", type=int, default=None)
    args = parser.parse_args()

    if args.timesteps:
        import os
        os.environ["TOTAL_TIMESTEPS"] = str(args.timesteps)

    train_all_agents(args.config)
