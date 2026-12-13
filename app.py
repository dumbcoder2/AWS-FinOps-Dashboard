import calendar
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from modules.aws_cost import get_aws_cost, get_aws_cost_by_service


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AWS FinOps Dashboard",
    page_icon="☁️",
    layout="wide",
)

today = date.today()


# ============================================================
# 2. AWS DATA LAYER
# Cache AWS API responses for one hour to reduce API calls.
# ============================================================

@st.cache_data(ttl=3600, show_spinner="Fetching AWS monthly cost...")
def fetch_aws_cost():
    return get_aws_cost()


@st.cache_data(ttl=3600, show_spinner="Fetching AWS service costs...")
def fetch_aws_service_costs():
    return get_aws_cost_by_service()


# ============================================================
# 3. DEMO DATA
# Used only for Trends, Services and Anomalies.
# ============================================================

@st.cache_data
def load_demo_data():

    services = pd.DataFrame({
        "Service": [
            "EC2",
            "S3",
            "RDS",
            "EBS",
            "Lambda",
            "CloudWatch"
        ],
        "Cost": [45, 12, 28, 8, 5, 7],
        "Average Cost": [30, 10, 25, 7, 4, 5],
    })

    monthly = pd.DataFrame({
        "Month": ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "Cost": [65, 78, 72, 90, 85, 105],
    })

    daily = pd.DataFrame({
        "Day": range(1, 16),
        "Cost": [
            2, 3, 2.5, 4, 3, 5, 4, 6,
            3.5, 7, 5, 8, 6, 9, 7
        ],
    })

    return services, monthly, daily


df, monthly_df, daily_df = load_demo_data()

df = df.copy()

df["Change (%)"] = (
    (df["Cost"] - df["Average Cost"])
    / df["Average Cost"]
) * 100


# ============================================================
# 4. SIDEBAR CONTROLS
# ============================================================

with st.sidebar:

    st.title("FinOps Controls")

    budget = st.number_input(
        "Monthly Budget ($)",
        min_value=1.0,
        value=150.0,
        step=10.0
    )

    threshold = st.slider(
        "Anomaly threshold (% above average)",
        min_value=5,
        max_value=100,
        value=30,
        step=5
    )

    warn_pct = st.slider(
        "Budget warning level (%)",
        min_value=50,
        max_value=100,
        value=80,
        step=5
    )

    st.divider()

    if st.button("🔄 Refresh AWS Data", use_container_width=True):

        fetch_aws_cost.clear()
        fetch_aws_service_costs.clear()

        st.rerun()


# ============================================================
# 5. HEADER AND LIVE AWS BILLING
# ============================================================

st.title("☁️ AWS Cloud Cost Monitoring")

st.caption(
    "FinOps | Cloud Spending | Cost Analysis | AWS Billing"
)

actual_cost = None

try:

    actual_cost = float(fetch_aws_cost())

    st.success(
        f"Actual AWS month-to-date cost: ${actual_cost:,.6f}"
    )

except Exception as e:

    st.warning(
        f"Unable to retrieve live AWS billing data: {e}"
    )


# ============================================================
# 6. KPI DASHBOARD
# ============================================================

# Use actual AWS billing when available.
# Otherwise use demo cost for the KPI.

if actual_cost is not None:
    total = actual_cost
    cost_source = "Live AWS billing"
else:
    total = float(df["Cost"].sum())
    cost_source = "Demo data"

remaining = budget - total

used_pct = (total / budget) * 100

days_in_month = calendar.monthrange(
    today.year,
    today.month
)[1]

daily_avg = daily_df["Cost"].mean()

forecast = daily_avg * days_in_month


c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Cloud Cost",
    f"${total:,.4f}"
)

c2.metric(
    "Monthly Budget",
    f"${budget:,.2f}"
)

c3.metric(
    "Budget Remaining",
    f"${remaining:,.2f}",
    delta=f"{100 - used_pct:.2f}% left",
    delta_color="normal" if remaining >= 0 else "inverse"
)

c4.metric(
    "Forecast (Month End)",
    f"${forecast:,.2f}",
    delta=f"{forecast - budget:+,.2f} vs budget",
    delta_color="inverse",
    help="Forecast uses simulated daily spending."
)

st.caption(f"Budget tracking source: {cost_source}")

st.progress(
    min(max(total / budget, 0.0), 1.0),
    text=f"{used_pct:.2f}% of budget used"
)

if total > budget:

    st.error("Budget exceeded!")

elif used_pct >= warn_pct:

    st.warning("You are approaching your budget limit.")

else:

    st.success("Cloud spending is within budget.")

if forecast > budget:

    st.warning(
        f"Demo forecast indicates a possible budget overrun "
        f"of ${forecast - budget:,.2f}."
    )

st.divider()


# ============================================================
# 7. DASHBOARD TABS
# ============================================================

tab_trends, tab_services, tab_anomaly, tab_explorer = st.tabs(
    [
        "📈 Trends",
        "🧩 Services",
        "🚨 Anomalies",
        "🔍 Explorer"
    ]
)


# ============================================================
# TAB 1: TRENDS
# Demo data
# ============================================================

with tab_trends:

    st.subheader("Cloud Spending Trends")

    st.caption(
        "Demonstration data — not actual AWS billing history."
    )

    left, right = st.columns(2)

    with left:

        fig_daily = px.area(
            daily_df,
            x="Day",
            y="Cost",
            markers=True,
            title="Daily Spending (Demo)"
        )

        fig_daily.add_hline(
            y=daily_avg,
            line_dash="dash",
            annotation_text=f"Average ${daily_avg:.2f}"
        )

        fig_daily.update_layout(
            yaxis_tickprefix="$"
        )

        st.plotly_chart(
            fig_daily,
            use_container_width=True
        )

    with right:

        fig_month = px.line(
            monthly_df,
            x="Month",
            y="Cost",
            markers=True,
            title="Monthly Spending (Demo)"
        )

        fig_month.add_hline(
            y=budget,
            line_dash="dot",
            line_color="red",
            annotation_text="Budget"
        )

        fig_month.update_layout(
            yaxis_tickprefix="$"
        )

        st.plotly_chart(
            fig_month,
            use_container_width=True
        )


# ============================================================
# TAB 2: SERVICES
# Demo data
# ============================================================

with tab_services:

    st.subheader("AWS Service Cost Analysis")

    st.caption(
        "Demonstration service costs — not actual AWS billing."
    )

    left, right = st.columns(2)

    with left:

        fig_pie = px.pie(
            df,
            names="Service",
            values="Cost",
            hole=0.4,
            title="Cost Share by Service (Demo)"
        )

        st.plotly_chart(
            fig_pie,
            use_container_width=True
        )

    with right:

        compare = df.melt(
            id_vars="Service",
            value_vars=["Cost", "Average Cost"],
            var_name="Type",
            value_name="USD"
        )

        fig_bar = px.bar(
            compare,
            x="Service",
            y="USD",
            color="Type",
            barmode="group",
            title="Current vs Historical Average (Demo)"
        )

        fig_bar.update_layout(
            yaxis_tickprefix="$"
        )

        st.plotly_chart(
            fig_bar,
            use_container_width=True
        )

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# TAB 3: ANOMALIES
# Demo data
# ============================================================

with tab_anomaly:

    st.subheader("Cost Anomaly Detection")

    st.caption(
        "Demonstration anomaly detection using sample service costs."
    )

    anomalies = df[
        df["Change (%)"] > threshold
    ].sort_values(
        "Change (%)",
        ascending=False
    )

    if anomalies.empty:

        st.success(
            "No unusual spending detected in demo data."
        )

    else:

        st.warning(
            f"{len(anomalies)} service(s) are above "
            f"the {threshold}% threshold."
        )

        st.dataframe(
            anomalies,
            use_container_width=True,
            hide_index=True,
            column_config={

                "Cost": st.column_config.NumberColumn(
                    format="$%.2f"
                ),

                "Average Cost": st.column_config.NumberColumn(
                    format="$%.2f"
                ),

                "Change (%)": st.column_config.ProgressColumn(
                    format="%.1f%%",
                    min_value=0,
                    max_value=100
                ),
            }
        )

    st.caption(
        f"Detection threshold: more than {threshold}% "
        "above historical average."
    )


# ============================================================
# TAB 4: EXPLORER
# ACTUAL AWS COST EXPLORER DATA
# ============================================================

with tab_explorer:

    st.subheader("Live AWS Service Cost Explorer")

    st.caption(
        "Actual AWS Cost Explorer billing data | Month to date"
    )

    try:

        service_costs = fetch_aws_service_costs()

        if service_costs:

            actual_df = pd.DataFrame(
                list(service_costs.items()),
                columns=["Service", "Cost (USD)"]
            )

            actual_df["Cost (USD)"] = pd.to_numeric(
                actual_df["Cost (USD)"],
                errors="coerce"
            ).fillna(0.0)

            actual_df = actual_df.sort_values(
                "Cost (USD)",
                ascending=False
            ).reset_index(drop=True)

            selected_services = st.multiselect(
                "Select AWS Services",
                options=actual_df["Service"].tolist(),
                default=actual_df["Service"].tolist(),
                key="actual_service_filter"
            )

            filtered = actual_df[
                actual_df["Service"].isin(selected_services)
            ].copy()

            displayed_total = filtered["Cost (USD)"].sum()

            st.metric(
                "Total Displayed Service Cost",
                f"${displayed_total:,.6f}"
            )

            st.caption(
                f"Showing {len(filtered)} of "
                f"{len(actual_df)} AWS billing categories."
            )

            st.dataframe(
                filtered,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Cost (USD)": st.column_config.NumberColumn(
                        "Cost (USD)",
                        format="$%.6f"
                    )
                }
            )

            if not filtered.empty:

                fig_actual = px.bar(
                    filtered,
                    x="Service",
                    y="Cost (USD)",
                    title="Actual AWS Cost by Service",
                    hover_data={
                        "Cost (USD)": ":.8f"
                    }
                )

                fig_actual.update_layout(
                    yaxis_tickprefix="$",
                    xaxis_tickangle=-45
                )

                st.plotly_chart(
                    fig_actual,
                    use_container_width=True
                )

            else:

                st.info(
                    "Select at least one AWS service to display."
                )

            st.download_button(
                "📥 Download Actual AWS Cost Report",
                data=filtered.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name=f"actual_aws_cost_{today:%Y_%m_%d}.csv",
                mime="text/csv",
                disabled=filtered.empty
            )

            st.info(
                "Note: AWS billing categories can include credits, "
                "taxes and adjustments. Small negative values may "
                "appear. The displayed total is the sum of the "
                "selected service categories."
            )

        else:

            st.info(
                "No AWS service billing data is currently available."
            )

    except Exception as e:

        st.error(
            f"Unable to retrieve AWS service costs: {e}"
        )


# ============================================================
# 8. FOOTER
# ============================================================

st.divider()

st.caption(
    "AWS FinOps Dashboard | "
    "Explorer: Live AWS billing data | "
    "Trends, Services and Anomalies: Demo data"
)
