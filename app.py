import streamlit as st
import pandas as pd
import numpy as np

# ========================
# App Config
# ========================
st.set_page_config(
    page_title="Autonomous Marketing Decision Engine",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("Autonomous Marketing Decision Engine")
st.write("Upload previous ad performance data to get optimized ad budget recommendations, decisions, and actionable advice.")

# ========================
# File Upload & Validation
# ========================
required_cols = ["campaign_id","budget","impressions","clicks","conversions","revenue"]

uploaded_file = st.file_uploader(
    "Upload CSV file (campaign_id,budget,impressions,clicks,conversions,revenue)", type=["csv"]
)

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file)
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            st.error(f"❌ Uploaded CSV is missing required columns: {', '.join(missing)}")
        else:
            st.success("✅ CSV loaded successfully!")

            # ========================
            # Compute Metrics
            # ========================
            df["CTR"] = df["clicks"] / df["impressions"]
            df["CPA"] = np.where(df["conversions"] == 0, np.nan, df["budget"] / df["conversions"])
            df["ROI"] = (df["revenue"] - df["budget"]) / df["budget"]

            # ========================
            # Decision Logic
            # ========================
            avg_ctr = df["CTR"].mean()
            decisions, reasons = [], []

            for _, row in df.iterrows():
                if row["conversions"] == 0 or row["ROI"] < 0:
                    decisions.append("PAUSE")
                    reasons.append("Unprofitable or no conversions")
                elif row["ROI"] > 0.30 and row["CTR"] >= avg_ctr:
                    decisions.append("SCALE")
                    reasons.append("High ROI and above-average CTR")
                else:
                    decisions.append("MAINTAIN")
                    reasons.append("Stable performance")

            df["Decision"] = decisions
            df["Reason"] = reasons

            # ========================
            # KPI Summary
            # ========================
            total_campaigns = len(df)
            kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
            kpi_col1.metric("Total Campaigns", total_campaigns)
            kpi_col2.metric("Average CTR", f"{df['CTR'].mean():.2%}")
            kpi_col3.metric("Average CPA", f"${df['CPA'].mean():.2f}" if not np.isnan(df['CPA'].mean()) else "N/A")
            kpi_col4.metric("Average ROI", f"{df['ROI'].mean():.2%}")

            # Decision summary
            decision_summary = df["Decision"].value_counts()
            summary_col1, summary_col2, summary_col3 = st.columns(3)
            summary_col1.metric("SCALE", decision_summary.get("SCALE", 0))
            summary_col2.metric("MAINTAIN", decision_summary.get("MAINTAIN", 0))
            summary_col3.metric("PAUSE", decision_summary.get("PAUSE", 0))

            # ========================
            # Top Campaigns
            # ========================
            st.subheader("🏆 Top 3 Campaigns by ROI")
            top3 = df.sort_values("ROI", ascending=False).head(3)
            st.table(top3[["campaign_id", "ROI", "CTR", "CPA", "Decision"]])

            # ========================
            # Campaigns to Pause
            # ========================
            st.subheader("⚠️ Campaigns to PAUSE")
            pause_df = df[df["Decision"] == "PAUSE"]
            if not pause_df.empty:
                campaign_to_check = st.selectbox(
                    "Select a campaign to inspect", pause_df["campaign_id"].tolist()
                )
                st.table(pause_df[pause_df["campaign_id"] == campaign_to_check][["campaign_id", "ROI", "CTR", "CPA", "Reason"]])
            else:
                st.write("No campaigns require pausing.")

            # ========================
            # Scale Campaigns & Budget Suggestions
            # ========================
            st.subheader("💰 Scale Campaigns & Budget Recommendations")
            scale_df = df[df["Decision"] == "SCALE"]
            if not scale_df.empty:
                total_budget = df["budget"].sum()
                total_roi = scale_df["ROI"].sum()
                scale_df = scale_df.copy()
                scale_df["New_Budget"] = scale_df["ROI"] / total_roi * total_budget

                campaign_to_check_scale = st.selectbox(
                    "Select a campaign to see budget recommendation", scale_df["campaign_id"].tolist()
                )
                st.table(scale_df[scale_df["campaign_id"] == campaign_to_check_scale][["campaign_id", "budget", "New_Budget", "ROI", "CTR", "Reason"]])

                # Download CSV for all scaled campaigns
                csv = scale_df[["campaign_id", "New_Budget"]].to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="Download All Scale Campaign Budgets CSV",
                    data=csv,
                    file_name='new_budget_recommendations.csv',
                    mime='text/csv'
                )
            else:
                st.write("No campaigns eligible to scale.")

            # ========================
            # Actionable Messages (Summarized)
            # ========================
            st.subheader("💡 Ad Manager Suggestions")
            if "SCALE" in df["Decision"].values:
                st.info("High ROI campaigns: consider increasing budget or expanding audience.")
            if "PAUSE" in df["Decision"].values:
                st.warning("Underperforming campaigns: consider pausing or revising creatives.")
            if "MAINTAIN" in df["Decision"].values:
                st.success("Stable campaigns: monitor performance and adjust if necessary.")

    except Exception as e:
        st.error(f"❌ Could not read CSV. Error: {str(e)}")

# ========================
# Sidebar Info
# ========================
st.sidebar.title("ℹ️ Info")
st.sidebar.info(
    """
    Autonomous Marketing Decision Engine:
    - Computes CTR, CPA, ROI
    - Generates SCALE / MAINTAIN / PAUSE decisions
    - Summarized KPIs for large datasets
    - Select campaign to inspect instead of showing all rows
    - Summarized actionable advice for team leaders
    - Custom error messages for invalid CSV uploads
    """
)
