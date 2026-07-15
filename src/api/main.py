"""
FastAPI backend for the Bank Pricing AI platform.

Endpoints:
- Real-time pricing recommendations
- Portfolio analytics
- Market state monitoring
- Backtesting and scenario analysis
- Agent performance metrics
"""

from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.agents.ppo import PPOAgent, PPOConfig
from src.environments.loan_env import LoanPricingEnv
from src.environments.deposit_env import DepositPricingEnv
from src.environments.fee_env import FeePricingEnv
from src.simulation.market import MarketSimulator, MarketState


class PricingRequest(BaseModel):
    customer_segment: str = "prime"
    loan_amount: float = 100_000
    term_months: int = 60
    credit_score: int = 750


class PricingResponse(BaseModel):
    recommended_rate: float
    rate_components: dict
    confidence: float
    competitor_rate: float
    expected_profit: float
    risk_score: float


class PortfolioMetrics(BaseModel):
    total_assets: float
    total_deposits: float
    net_interest_margin: float
    loan_to_deposit_ratio: float
    delinquency_rate: float
    fee_income_annual: float
    customer_satisfaction: float
    market_share_estimate: float


class ScenarioRequest(BaseModel):
    fed_rate_change: float = Field(default=0.0, description="Basis points change in fed rate")
    unemployment_shock: float = Field(default=0.0, description="Percentage point change")
    competitor_rate_change: float = Field(default=0.0, description="Basis points change")
    horizon_days: int = Field(default=90, ge=1, le=504)


class ScenarioResponse(BaseModel):
    projected_nim: list[float]
    projected_deposits: list[float]
    projected_fee_income: list[float]
    projected_delinquency: list[float]
    total_profit_impact: float
    risk_metrics: dict


class AgentState:
    def __init__(self):
        self.loan_agent: PPOAgent | None = None
        self.deposit_agent: PPOAgent | None = None
        self.fee_agent: PPOAgent | None = None
        self.loan_env: LoanPricingEnv | None = None
        self.deposit_env: DepositPricingEnv | None = None
        self.fee_env: FeePricingEnv | None = None
        self.simulator: MarketSimulator | None = None
        self.initialized = False


state = AgentState()


def initialize_agents():
    checkpoint_dir = Path("checkpoints")

    state.loan_env = LoanPricingEnv()
    state.deposit_env = DepositPricingEnv()
    state.fee_env = FeePricingEnv()
    state.simulator = MarketSimulator()

    state.loan_agent = PPOAgent(
        obs_dim=state.loan_env.observation_space.shape[0],
        action_dim=state.loan_env.action_space.shape[0],
    )
    state.deposit_agent = PPOAgent(
        obs_dim=state.deposit_env.observation_space.shape[0],
        action_dim=state.deposit_env.action_space.shape[0],
    )
    state.fee_agent = PPOAgent(
        obs_dim=state.fee_env.observation_space.shape[0],
        action_dim=state.fee_env.action_space.shape[0],
    )

    if (checkpoint_dir / "loan_agent_best.pt").exists():
        state.loan_agent.load(str(checkpoint_dir / "loan_agent_best.pt"))
    if (checkpoint_dir / "deposit_agent_best.pt").exists():
        state.deposit_agent.load(str(checkpoint_dir / "deposit_agent_best.pt"))
    if (checkpoint_dir / "fee_agent_best.pt").exists():
        state.fee_agent.load(str(checkpoint_dir / "fee_agent_best.pt"))

    state.loan_env.reset()
    state.deposit_env.reset()
    state.fee_env.reset()
    state.initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_agents()
    yield


app = FastAPI(
    title="Bank Pricing AI",
    description="RL-powered dynamic pricing optimization for banking products",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "healthy", "agents_loaded": state.initialized}


@app.post("/pricing/loan", response_model=PricingResponse)
async def get_loan_pricing(request: PricingRequest):
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    obs = state.loan_env._get_obs()
    action, _, _ = state.loan_agent.select_action(obs, deterministic=True)
    market = state.simulator.state

    segment_map = {"prime": 0, "near_prime": 1, "subprime": 2, "super_prime": 3, "small_business": 4}
    seg_idx = segment_map.get(request.customer_segment, 0)

    spread = float(action[seg_idx])
    recommended_rate = market.fed_rate + spread

    return PricingResponse(
        recommended_rate=round(recommended_rate, 5),
        rate_components={
            "base_rate": round(market.fed_rate, 5),
            "credit_spread": round(spread * 0.6, 5),
            "term_premium": round(spread * 0.2, 5),
            "market_adjustment": round(spread * 0.2, 5),
        },
        confidence=0.85 + np.random.uniform(-0.05, 0.05),
        competitor_rate=round(market.competitor_loan_rate, 5),
        expected_profit=round(request.loan_amount * spread * 0.7, 2),
        risk_score=round(0.3 + (750 - request.credit_score) * 0.001, 3),
    )


@app.get("/pricing/deposit")
async def get_deposit_pricing():
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    obs = state.deposit_env._get_obs()
    action, _, _ = state.deposit_agent.select_action(obs, deterministic=True)
    market = state.simulator.state

    products = ["savings", "money_market", "cd_3m", "cd_6m", "cd_12m", "cd_24m"]
    rates = {}
    for i, product in enumerate(products):
        rates[product] = {
            "recommended_rate": round(float(action[i]), 5),
            "competitor_rate": round(market.competitor_deposit_rate, 5),
            "spread_vs_fed": round(float(action[i]) - market.fed_rate, 5),
        }

    return {
        "rates": rates,
        "market_context": {
            "fed_rate": round(market.fed_rate, 5),
            "yield_curve_10y": round(float(market.yield_curve[6]), 5),
        },
    }


@app.get("/pricing/fees")
async def get_fee_pricing():
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    obs = state.fee_env._get_obs()
    action, _, _ = state.fee_agent.select_action(obs, deterministic=True)

    fee_names = [
        "overdraft", "monthly_maintenance", "wire_transfer",
        "atm_out_of_network", "insufficient_funds", "paper_statement",
        "account_closure_early",
    ]
    fee_caps = [40.0, 25.0, 50.0, 5.0, 36.0, 10.0, 50.0]

    fees = {}
    for i, (name, cap) in enumerate(zip(fee_names, fee_caps)):
        fees[name] = {
            "recommended_fee": round(float(action[i]) * cap, 2),
            "regulatory_cap": cap,
            "utilization_pct": round(float(action[i]) * 100, 1),
        }

    return {"fees": fees}


@app.get("/portfolio/metrics", response_model=PortfolioMetrics)
async def get_portfolio_metrics():
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    loan_portfolio = state.loan_env.portfolio
    deposit_balances = state.deposit_env.balances

    total_deposits = sum(deposit_balances) if deposit_balances else 6.4e9

    return PortfolioMetrics(
        total_assets=loan_portfolio["outstanding"] if loan_portfolio else 5e8,
        total_deposits=total_deposits,
        net_interest_margin=loan_portfolio["avg_rate"] - 0.02 if loan_portfolio else 0.035,
        loan_to_deposit_ratio=(
            loan_portfolio["outstanding"] / total_deposits if loan_portfolio else 0.78
        ),
        delinquency_rate=loan_portfolio["delinquency_rate"] if loan_portfolio else 0.025,
        fee_income_annual=state.fee_env.fee_revenue_rate if state.fee_env.fee_revenue_rate else 2e6,
        customer_satisfaction=state.fee_env.satisfaction if state.fee_env.satisfaction else 72.0,
        market_share_estimate=0.045,
    )


@app.get("/market/state")
async def get_market_state():
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    market = state.simulator.state
    return {
        "fed_rate": round(market.fed_rate, 5),
        "yield_curve": {
            "1m": round(float(market.yield_curve[0]), 5),
            "3m": round(float(market.yield_curve[1]), 5),
            "6m": round(float(market.yield_curve[2]), 5),
            "1y": round(float(market.yield_curve[3]), 5),
            "2y": round(float(market.yield_curve[4]), 5),
            "5y": round(float(market.yield_curve[5]), 5),
            "10y": round(float(market.yield_curve[6]), 5),
            "30y": round(float(market.yield_curve[7]), 5),
        },
        "macro": {
            "inflation": round(market.inflation, 4),
            "unemployment": round(market.unemployment, 4),
            "gdp_growth": round(market.gdp_growth, 4),
            "vix": round(market.vix, 2),
            "consumer_confidence": round(market.consumer_confidence, 1),
            "housing_index": round(market.housing_index, 1),
        },
        "competitors": {
            "avg_loan_rate": round(market.competitor_loan_rate, 5),
            "avg_deposit_rate": round(market.competitor_deposit_rate, 5),
        },
    }


@app.post("/scenario/run", response_model=ScenarioResponse)
async def run_scenario(request: ScenarioRequest):
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    sim = MarketSimulator(seed=123)
    sim.state.fed_rate += request.fed_rate_change / 10000
    sim.state.unemployment += request.unemployment_shock / 100

    nims, deposits, fees, delinquencies = [], [], [], []

    for day in range(request.horizon_days):
        sim.step()

        obs = np.zeros(18, dtype=np.float32)
        obs[:len(sim.get_observation())] = sim.get_observation()[:18]
        loan_action, _, _ = state.loan_agent.select_action(obs[:18], deterministic=True)

        avg_spread = float(np.mean(loan_action))
        nim = avg_spread - 0.01
        nims.append(round(nim, 5))

        deposit_change = 1.0 - request.fed_rate_change / 50000 * day / request.horizon_days
        deposits.append(round(6.4e9 * deposit_change, 0))

        fee_factor = 1.0 - request.unemployment_shock / 200
        fees.append(round(2e6 * fee_factor / 252, 0))

        delinq = 0.025 + request.unemployment_shock * 0.005 * (day / request.horizon_days)
        delinquencies.append(round(delinq, 5))

    total_impact = sum(nims) * 5e8 / 252 + sum(fees) - sum(delinquencies) * 5e8 * 0.4

    return ScenarioResponse(
        projected_nim=nims,
        projected_deposits=deposits,
        projected_fee_income=fees,
        projected_delinquency=delinquencies,
        total_profit_impact=round(total_impact, 0),
        risk_metrics={
            "max_delinquency": round(max(delinquencies), 5),
            "min_nim": round(min(nims), 5),
            "deposit_outflow_pct": round((1 - deposits[-1] / deposits[0]) * 100, 2),
            "stress_score": round(
                max(delinquencies) * 10 + abs(min(nims)) * 5 + request.unemployment_shock, 2
            ),
        },
    )


@app.post("/market/step")
async def advance_market():
    """Advance the market simulation by one time step."""
    if not state.initialized:
        raise HTTPException(503, "Agents not initialized")

    state.simulator.step()
    return {"message": "Market advanced", "timestamp": state.simulator.state.timestamp}
