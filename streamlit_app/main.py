"""Main Streamlit application for e-commerce data pipeline dashboard."""

import streamlit as st
import sys
from pathlib import Path

# Add src to path for imports
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from pages import dashboard, transactions, chargebacks, financial_reports
from utils.data_loader import load_and_process_data


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="E-Commerce Data Pipeline Dashboard",
        page_icon="🛒",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Custom CSS
    st.markdown(
        """
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .sidebar .sidebar-content {
        background-color: #fafbfc;
    }
    </style>
    """,
        unsafe_allow_html=True,
    )

    # Main header
    st.markdown(
        '<h1 class="main-header">🛒 E-Commerce Data Pipeline Dashboard</h1>',
        unsafe_allow_html=True,
    )

    # Sidebar navigation
    st.sidebar.title("📊 Navigation")

    pages = {
        "🏠 Dashboard Overview": dashboard,
        "💳 Transaction Analysis": transactions,
        "⚠️ Chargeback Analysis": chargebacks,
        "📈 Financial Reports": financial_reports,
    }

    selected_page = st.sidebar.selectbox("Select Page", list(pages.keys()))

    # Data loading section
    st.sidebar.markdown("---")
    st.sidebar.subheader("📁 Data Management")

    # Sample data or file upload
    data_source = st.sidebar.radio("Data Source", ["Use Sample Data", "Upload Files"])

    if data_source == "Upload Files":
        st.sidebar.info("Upload your JSON/CSV files:")
        uploaded_transactions = st.sidebar.file_uploader(
            "Transactions", type=["json"], key="tx"
        )
        uploaded_orders = st.sidebar.file_uploader(
            "Orders", type=["json"], key="orders"
        )
        uploaded_chargebacks = st.sidebar.file_uploader(
            "Chargebacks", type=["csv"], key="cb"
        )

        if uploaded_transactions or uploaded_orders or uploaded_chargebacks:
            st.sidebar.success("Files uploaded successfully!")
    else:
        st.sidebar.info("Using sample data for demonstration")

    # Load data
    with st.spinner("Loading and processing data..."):
        try:
            data = load_and_process_data(
                use_sample_data=(data_source == "Use Sample Data")
            )

            if data is None:
                st.error("Data loading returned None")
            elif all(df.empty for df in data.values()):
                st.error("All dataframes are empty")
                st.write("Data keys:", list(data.keys()))
            elif data and any(not df.empty for df in data.values()):
                # Store data in session state
                st.session_state.data = data

                # Show data summary in sidebar
                st.sidebar.markdown("---")
                st.sidebar.subheader("📋 Data Summary")

                for name, df in data.items():
                    if not df.empty:
                        st.sidebar.metric(
                            f"{name.replace('_', ' ').title()}", f"{len(df):,} records"
                        )

                # Render selected page
                pages[selected_page].render(data)

            else:
                st.error("No data available. Please upload files or check sample data.")

        except Exception as e:
            st.error(f"Error loading data: {str(e)}")
            st.info("Please check your data files and try again.")

    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #666; padding: 1rem;'>
            <p>E-Commerce Data Pipeline Dashboard v1.0.0</p>
            <p>Built with Streamlit, Pandas, and Plotly</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
