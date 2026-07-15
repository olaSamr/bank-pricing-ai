# Bank Pricing AI — Reinforcement Learning Optimization Platform

A production-grade AI platform that uses deep reinforcement learning to optimize bank pricing strategies across loans, deposits, and fee structures simultaneously.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Streamlit Dashboard                        │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────────┐  │
│  │ Real-time│  │ Strategy     │  │ Market Simulation     │  │
│  │ Pricing  │  │ Explorer     │  │ & Backtesting         │  │
│  └──────────┘  └──────────────┘  └───────────────────────┘  │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                     FastAPI Backend                           │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────────┐  │
│  │ Pricing  │  │ Portfolio    │  │ Risk                  │  │
│  │ Engine   │  │ Analytics    │  │ Assessment            │  │
│  └──────────┘  └──────────────┘  └───────────────────────┘  │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│              Reinforcement Learning Core                      │
│  ┌──────────────────┐  ┌────────────────────────────────┐   │
│  │  Multi-Agent RL  │  │  Custom Gymnasium Environments  │   │
│  │  ┌────────────┐  │  │  ┌─────────┐ ┌─────────────┐  │   │
│  │  │ Loan Agent │  │  │  │ Loan Env│ │ Deposit Env │  │   │
│  │  ├────────────┤  │  │  ├─────────┤ ├─────────────┤  │   │
│  │  │Deposit Agt │  │  │  │ Fee Env │ │ Market Env  │  │   │
│  │  ├────────────┤  │  │  └─────────┘ └─────────────┘  │   │
│  │  │ Fee Agent  │  │  │                                │   │
│  │  └────────────┘  │  │                                │   │
│  └──────────────────┘  └────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│              Market Simulation Engine                         │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────────┐  │
│  │ Yield    │  │ Customer     │  │ Competition           │  │
│  │ Curves   │  │ Behavior     │  │ Dynamics              │  │
│  └──────────┘  └──────────────┘  └───────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Key Features

- **Multi-Agent RL**: Independent PPO agents for loan, deposit, and fee pricing that learn to coordinate
- **Realistic Market Simulation**: Stochastic yield curves, customer demand elasticity, competitive response modeling
- **Custom Gymnasium Environments**: Full OpenAI Gym-compatible environments for each pricing domain
- **Portfolio-Aware Optimization**: Agents optimize NIM (Net Interest Margin) while respecting risk constraints
- **Real-time Strategy Dashboard**: Interactive Streamlit UI with live pricing recommendations
- **Backtesting Engine**: Historical scenario replay with counterfactual analysis
- **Explainable Decisions**: SHAP-based explanation of why the RL agent chose specific prices

## Quick Start

```bash
# Install dependencies
pip install -e ".[dev]"

# Train agents (uses synthetic market data)
python -m src.agents.train --config configs/training.yaml

# Launch API server
uvicorn src.api.main:app --reload

# Launch dashboard
streamlit run src/dashboard/app.py
```

## Project Structure

```
bank-pricing-ai/
├── src/
│   ├── agents/          # RL agents (PPO, SAC) and training loops
│   ├── environments/    # Custom Gymnasium environments
│   ├── models/          # Neural network architectures
│   ├── simulation/      # Market simulation engine
│   ├── api/             # FastAPI endpoints
│   ├── dashboard/       # Streamlit interactive UI
│   └── data/            # Data generation and processing
├── configs/             # Training and environment configs
├── notebooks/           # Analysis and experimentation
└── tests/               # Unit and integration tests
```

## Technical Highlights

| Component | Technology |
|-----------|-----------|
| RL Algorithm | PPO (Proximal Policy Optimization) with custom reward shaping |
| Environment | Gymnasium-compatible with multi-discrete action spaces |
| Neural Networks | PyTorch — Actor-Critic with attention mechanisms |
| Market Sim | Vasicek/CIR interest rate models + agent-based customer simulation |
| API | FastAPI with async inference endpoints |
| Dashboard | Streamlit with Plotly for interactive visualizations |
| Explainability | SHAP values + policy gradient attribution |

## License

MIT
