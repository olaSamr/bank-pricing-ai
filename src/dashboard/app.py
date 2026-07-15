"""
Streamlit dashboard for Bank Pricing AI platform.

Interactive visualization of:
- Real-time pricing recommendations
- Portfolio health metrics
- Market conditions
- Scenario analysis
- Agent performance
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import numpy as np
import pandas as pd
import requests

API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="Bank Pricing AI",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .stMetric { background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                border-radius: 10px; padding: 15px; }
    .main-header { font-size: 2.5rem; font-weight: 700;
                   background: linear-gradient(90deg, #00d2ff, #3a7bd5);
                   -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
</style>
""", unsafe_allow_html=True)


def fetch_api(endpoint: str, method: str = "GET", json=None) -> dict | None:
    try:
        if method == "GET":
            resp = requests.get(f"{API_BASE}{endpoint}", timeout=5)
        else:
            resp = requests.post(f"{API_BASE}{endpoint}", json=json, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def render_header():
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown('<p class="main-header">Bank Pricing AI</p>', unsafe_allow_html=True)
        st.caption("Reinforcement Learning-Powered Pricing Optimization")
    with col2:
        health = fetch_api("/health")
        if health and health.get("agents_loaded"):
            st.success("● Agents Online")
        else:
            st.warning("● Agents Offline — Using Demo Mode")
    with col3:
        if st.button("⟳ Advance Market"):
            fetch_api("/market/step", method="POST")
            st.rerun()


def render_market_overview():
    st.subheader("Market Conditions")

    market = fetch_api("/market/state")
    if not market:
        market = generate_demo_market()

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Fed Rate", f"{market['fed_rate']*100:.2f}%", f"+2bp")
    with col2:
        st.metric("10Y Yield", f"{market['yield_curve']['10y']*100:.2f}%")
    with col3:
        st.metric("VIX", f"{market['macro']['vix']:.1f}")
    with col4:
        st.metric("Inflation", f"{market['macro']['inflation']*100:.1f}%")
    with col5:
        st.metric("Unemployment", f"{market['macro']['unemployment']*100:.1f}%")

    col1, col2 = st.columns(2)

    with col1:
        tenors = ["1M", "3M", "6M", "1Y", "2Y", "5Y", "10Y", "30Y"]
        rates = [market["yield_curve"][k] * 100 for k in market["yield_curve"]]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=tenors, y=rates, mode="lines+markers",
            line=dict(color="#00d2ff", width=3),
            marker=dict(size=8),
            name="Current Curve",
        ))
        fig.update_layout(
            title="Yield Curve",
            xaxis_title="Tenor",
            yaxis_title="Rate (%)",
            template="plotly_dark",
            height=300,
            margin=dict(t=40, b=40),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        categories = ["Inflation", "Unemployment", "GDP Growth", "Consumer Conf.", "Housing"]
        values = [
            market["macro"]["inflation"] * 100,
            market["macro"]["unemployment"] * 100,
            market["macro"]["gdp_growth"] * 100,
            market["macro"]["consumer_confidence"] / 1.5,
            market["macro"]["housing_index"] / 6,
        ]

        fig = go.Figure(go.Scatterpolar(
            r=values, theta=categories, fill="toself",
            line=dict(color="#3a7bd5"),
        ))
        fig.update_layout(
            title="Macro Radar",
            template="plotly_dark",
            height=300,
            margin=dict(t=40, b=40),
            polar=dict(radialaxis=dict(visible=True, range=[0, 10])),
        )
        st.plotly_chart(fig, use_container_width=True)


def render_pricing_recommendations():
    st.subheader("AI Pricing Recommendations")

    tab1, tab2, tab3 = st.tabs(["💰 Loans", "🏦 Deposits", "📋 Fees"])

    with tab1:
        col1, col2 = st.columns([1, 2])
        with col1:
            segment = st.selectbox("Customer Segment", [
                "super_prime", "prime", "near_prime", "subprime", "small_business"
            ])
            amount = st.number_input("Loan Amount ($)", 10000, 5000000, 250000, step=10000)
            term = st.selectbox("Term (months)", [12, 24, 36, 48, 60, 84, 120, 180, 240, 360])
            credit_score = st.slider("Credit Score", 500, 850, 720)

        pricing = fetch_api("/pricing/loan", method="POST", json={
            "customer_segment": segment,
            "loan_amount": amount,
            "term_months": term,
            "credit_score": credit_score,
        })

        if not pricing:
            pricing = generate_demo_loan_pricing(segment, credit_score)

        with col2:
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Recommended Rate", f"{pricing['recommended_rate']*100:.3f}%")
            with m2:
                st.metric("vs Competitor", f"{(pricing['recommended_rate']-pricing['competitor_rate'])*100:+.1f}bp")
            with m3:
                st.metric("Expected Profit", f"${pricing['expected_profit']:,.0f}")

            components = pricing["rate_components"]
            fig = go.Figure(go.Waterfall(
                x=list(components.keys()) + ["Total"],
                y=list(v * 100 for v in components.values()) + [pricing["recommended_rate"] * 100],
                measure=["relative"] * len(components) + ["total"],
                connector=dict(line=dict(color="rgba(63, 63, 63, 0.6)")),
            ))
            fig.update_layout(
                title="Rate Decomposition",
                yaxis_title="Rate (%)",
                template="plotly_dark",
                height=250,
                margin=dict(t=40, b=40),
            )
            st.plotly_chart(fig, use_container_width=True)

    with tab2:
        deposits = fetch_api("/pricing/deposit")
        if not deposits:
            deposits = generate_demo_deposit_pricing()

        products = list(deposits["rates"].keys())
        rec_rates = [deposits["rates"][p]["recommended_rate"] * 100 for p in products]
        comp_rates = [deposits["rates"][p]["competitor_rate"] * 100 for p in products]

        fig = go.Figure()
        fig.add_trace(go.Bar(name="Our Rate", x=products, y=rec_rates, marker_color="#00d2ff"))
        fig.add_trace(go.Bar(name="Competitor", x=products, y=comp_rates, marker_color="#ff6b6b"))
        fig.update_layout(
            title="Deposit Rate Comparison",
            yaxis_title="Rate (%)",
            barmode="group",
            template="plotly_dark",
            height=350,
        )
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        fees = fetch_api("/pricing/fees")
        if not fees:
            fees = generate_demo_fee_pricing()

        fee_data = fees["fees"]
        names = list(fee_data.keys())
        recommended = [fee_data[n]["recommended_fee"] for n in names]
        caps = [fee_data[n]["regulatory_cap"] for n in names]

        fig = make_subplots(rows=1, cols=2, column_widths=[0.6, 0.4],
                           specs=[[{"type": "bar"}, {"type": "domain"}]])

        fig.add_trace(go.Bar(
            x=names, y=recommended, name="Recommended",
            marker_color="#3a7bd5",
        ), row=1, col=1)
        fig.add_trace(go.Bar(
            x=names, y=caps, name="Regulatory Cap",
            marker_color="rgba(255, 107, 107, 0.4)",
        ), row=1, col=1)

        utilizations = [fee_data[n]["utilization_pct"] for n in names]
        fig.add_trace(go.Pie(
            labels=names, values=recommended,
            hole=0.4, name="Revenue Mix",
        ), row=1, col=2)

        fig.update_layout(template="plotly_dark", height=350, title="Fee Structure Optimization")
        st.plotly_chart(fig, use_container_width=True)


def render_scenario_analysis():
    st.subheader("Scenario Analysis & Stress Testing")

    col1, col2 = st.columns([1, 3])

    with col1:
        st.markdown("**Scenario Parameters**")
        fed_change = st.slider("Fed Rate Change (bp)", -200, 200, 0, step=25)
        unemployment = st.slider("Unemployment Shock (pp)", 0.0, 5.0, 0.0, step=0.5)
        competitor = st.slider("Competitor Rate Change (bp)", -100, 100, 0, step=10)
        horizon = st.slider("Horizon (days)", 30, 504, 180)

        run_scenario = st.button("Run Scenario", type="primary")

    with col2:
        if run_scenario:
            with st.spinner("Running simulation..."):
                result = fetch_api("/scenario/run", method="POST", json={
                    "fed_rate_change": fed_change,
                    "unemployment_shock": unemployment,
                    "competitor_rate_change": competitor,
                    "horizon_days": horizon,
                })

            if not result:
                result = generate_demo_scenario(fed_change, unemployment, horizon)

            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.metric("Profit Impact", f"${result['total_profit_impact']:,.0f}")
            with m2:
                st.metric("Max Delinquency", f"{result['risk_metrics']['max_delinquency']*100:.2f}%")
            with m3:
                st.metric("Min NIM", f"{result['risk_metrics']['min_nim']*100:.2f}%")
            with m4:
                st.metric("Stress Score", f"{result['risk_metrics']['stress_score']:.1f}")

            fig = make_subplots(rows=2, cols=2, subplot_titles=[
                "Net Interest Margin", "Deposit Base", "Fee Income", "Delinquency Rate"
            ])

            days = list(range(len(result["projected_nim"])))
            fig.add_trace(go.Scatter(x=days, y=[n*100 for n in result["projected_nim"]],
                                     line=dict(color="#00d2ff")), row=1, col=1)
            fig.add_trace(go.Scatter(x=days, y=[d/1e9 for d in result["projected_deposits"]],
                                     line=dict(color="#3a7bd5")), row=1, col=2)
            fig.add_trace(go.Scatter(x=days, y=result["projected_fee_income"],
                                     line=dict(color="#00ff88")), row=2, col=1)
            fig.add_trace(go.Scatter(x=days, y=[d*100 for d in result["projected_delinquency"]],
                                     line=dict(color="#ff6b6b")), row=2, col=2)

            fig.update_layout(template="plotly_dark", height=500, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Configure scenario parameters and click 'Run Scenario' to simulate.")


def render_portfolio_dashboard():
    st.subheader("Portfolio Health")

    metrics = fetch_api("/portfolio/metrics")
    if not metrics:
        metrics = generate_demo_portfolio()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Assets", f"${metrics['total_assets']/1e9:.2f}B")
    with col2:
        st.metric("NIM", f"{metrics['net_interest_margin']*100:.2f}%")
    with col3:
        st.metric("Delinquency", f"{metrics['delinquency_rate']*100:.2f}%")
    with col4:
        st.metric("Customer Satisfaction", f"{metrics['customer_satisfaction']:.0f}/100")

    col1, col2 = st.columns(2)

    with col1:
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=metrics["net_interest_margin"] * 100,
            delta={"reference": 3.0},
            title={"text": "Net Interest Margin (%)"},
            gauge={
                "axis": {"range": [0, 6]},
                "bar": {"color": "#00d2ff"},
                "steps": [
                    {"range": [0, 2], "color": "rgba(255,107,107,0.3)"},
                    {"range": [2, 4], "color": "rgba(255,200,0,0.3)"},
                    {"range": [4, 6], "color": "rgba(0,255,136,0.3)"},
                ],
                "threshold": {"line": {"color": "white", "width": 2}, "value": 3.5},
            },
        ))
        fig.update_layout(template="plotly_dark", height=250, margin=dict(t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = go.Figure(go.Indicator(
            mode="gauge+number",
            value=metrics["loan_to_deposit_ratio"] * 100,
            title={"text": "Loan-to-Deposit Ratio (%)"},
            gauge={
                "axis": {"range": [50, 120]},
                "bar": {"color": "#3a7bd5"},
                "steps": [
                    {"range": [50, 75], "color": "rgba(0,255,136,0.3)"},
                    {"range": [75, 95], "color": "rgba(255,200,0,0.3)"},
                    {"range": [95, 120], "color": "rgba(255,107,107,0.3)"},
                ],
            },
        ))
        fig.update_layout(template="plotly_dark", height=250, margin=dict(t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)


# Demo data generators (when API is not available)
def generate_demo_market():
    return {
        "fed_rate": 0.0425,
        "yield_curve": {"1m": 0.042, "3m": 0.044, "6m": 0.046, "1y": 0.047,
                        "2y": 0.045, "5y": 0.043, "10y": 0.042, "30y": 0.044},
        "macro": {"inflation": 0.032, "unemployment": 0.038, "gdp_growth": 0.021,
                  "vix": 18.5, "consumer_confidence": 102.0, "housing_index": 310.0},
        "competitors": {"avg_loan_rate": 0.065, "avg_deposit_rate": 0.04},
    }


def generate_demo_loan_pricing(segment, credit_score):
    base = 0.0425
    spreads = {"super_prime": 0.02, "prime": 0.03, "near_prime": 0.045, "subprime": 0.07, "small_business": 0.035}
    spread = spreads.get(segment, 0.03)
    rate = base + spread
    return {
        "recommended_rate": rate,
        "rate_components": {"base_rate": base, "credit_spread": spread*0.6,
                            "term_premium": spread*0.2, "market_adjustment": spread*0.2},
        "confidence": 0.87,
        "competitor_rate": 0.065,
        "expected_profit": 250000 * spread * 0.7,
        "risk_score": 0.3 + (750-credit_score)*0.001,
    }


def generate_demo_deposit_pricing():
    return {
        "rates": {
            "savings": {"recommended_rate": 0.035, "competitor_rate": 0.04, "spread_vs_fed": -0.0075},
            "money_market": {"recommended_rate": 0.042, "competitor_rate": 0.04, "spread_vs_fed": -0.0005},
            "cd_3m": {"recommended_rate": 0.045, "competitor_rate": 0.04, "spread_vs_fed": 0.0025},
            "cd_6m": {"recommended_rate": 0.048, "competitor_rate": 0.04, "spread_vs_fed": 0.0055},
            "cd_12m": {"recommended_rate": 0.050, "competitor_rate": 0.04, "spread_vs_fed": 0.0075},
            "cd_24m": {"recommended_rate": 0.047, "competitor_rate": 0.04, "spread_vs_fed": 0.0045},
        },
    }


def generate_demo_fee_pricing():
    return {
        "fees": {
            "overdraft": {"recommended_fee": 28.50, "regulatory_cap": 40.0, "utilization_pct": 71.3},
            "monthly_maintenance": {"recommended_fee": 9.75, "regulatory_cap": 25.0, "utilization_pct": 39.0},
            "wire_transfer": {"recommended_fee": 22.00, "regulatory_cap": 50.0, "utilization_pct": 44.0},
            "atm_out_of_network": {"recommended_fee": 2.50, "regulatory_cap": 5.0, "utilization_pct": 50.0},
            "insufficient_funds": {"recommended_fee": 25.00, "regulatory_cap": 36.0, "utilization_pct": 69.4},
            "paper_statement": {"recommended_fee": 3.00, "regulatory_cap": 10.0, "utilization_pct": 30.0},
            "account_closure_early": {"recommended_fee": 15.00, "regulatory_cap": 50.0, "utilization_pct": 30.0},
        },
    }


def generate_demo_portfolio():
    return {
        "total_assets": 5.2e8,
        "total_deposits": 6.4e9,
        "net_interest_margin": 0.035,
        "loan_to_deposit_ratio": 0.81,
        "delinquency_rate": 0.025,
        "fee_income_annual": 2.1e6,
        "customer_satisfaction": 74.0,
        "market_share_estimate": 0.045,
    }


def generate_demo_scenario(fed_change, unemployment, horizon):
    days = list(range(horizon))
    nims = [0.035 - fed_change/100000*d/horizon + np.random.randn()*0.0001 for d in days]
    deposits = [6.4e9 * (1 - fed_change/50000*d/horizon) for d in days]
    fees = [2e6/252 * (1 - unemployment/200) for _ in days]
    delinq = [0.025 + unemployment*0.005*d/horizon for d in days]
    return {
        "projected_nim": nims,
        "projected_deposits": deposits,
        "projected_fee_income": fees,
        "projected_delinquency": delinq,
        "total_profit_impact": sum(nims)*5e8/252,
        "risk_metrics": {"max_delinquency": max(delinq), "min_nim": min(nims),
                         "deposit_outflow_pct": 2.5, "stress_score": unemployment*2+abs(fed_change)/50},
    }


def main():
    render_header()
    st.divider()

    page = st.sidebar.radio("Navigation", [
        "📊 Market Overview",
        "💡 Pricing Engine",
        "📈 Portfolio Health",
        "🔬 Scenario Analysis",
    ])

    if page == "📊 Market Overview":
        render_market_overview()
    elif page == "💡 Pricing Engine":
        render_pricing_recommendations()
    elif page == "📈 Portfolio Health":
        render_portfolio_dashboard()
    elif page == "🔬 Scenario Analysis":
        render_scenario_analysis()

    st.sidebar.divider()
    st.sidebar.markdown("### Model Info")
    st.sidebar.markdown("""
    - **Algorithm**: PPO (Proximal Policy Optimization)
    - **Architecture**: Actor-Critic with Attention
    - **Training**: 500K steps per agent
    - **Market Model**: CIR + Nelson-Siegel
    """)


if __name__ == "__main__":
    main()
