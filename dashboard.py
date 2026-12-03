import streamlit as st
import pandas as pd
from auth_guard import login_required
from db_utils import (
    get_user_expenses,
    get_category_expense_summary,
    get_monthly_summary,
    get_expenses_by_date_range
)
import plotly.express as px
from datetime import datetime



def render_home():
    login_required()
    """Render home page with dashboard"""
    user_id = st.session_state.current_user['id']
    
    st.title(f"Welcome, {st.session_state.current_user['username']}!")
    
    # Get recent expenses (last 5)
    recent_expenses = get_user_expenses(user_id, limit=5)
    
    # Get category summary
    category_summary = get_category_expense_summary(user_id)
    
    # Get monthly summary
    monthly_summary = get_monthly_summary(user_id)
    
    # Calculate totals
    total_expenses = sum([exp[2] for exp in recent_expenses]) if recent_expenses else 0
    
    # Get current month expenses
    current_month = datetime.now().strftime("%Y-%m")
    month_expenses = get_expenses_by_date_range(
        user_id, 
        f"{current_month}-01", 
        datetime.now().strftime("%Y-%m-%d")
    )
    month_total = sum([exp[2] for exp in month_expenses]) if month_expenses else 0
    
    # Summary cards
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Expenses", f"Rs {total_expenses:,.2f}")
    with col2:
        st.metric("This Month", f"Rs {month_total:,.2f}")
    with col3:
        st.metric("Categories", len(category_summary))
    
    st.divider()
    
    # Recent expenses
    st.subheader("Recent Expenses")
    if recent_expenses:
        df_recent = pd.DataFrame(
            recent_expenses,
            columns=['ID', 'Date', 'Amount', 'Description', 'Category']
        )
        df_recent['Amount'] = df_recent['Amount'].apply(lambda x: f"Rs {x:,.2f}")
        st.dataframe(
            df_recent[['Date', 'Category', 'Description', 'Amount']],
            width= 'stretch',
            hide_index=True
        )
    else:
        st.info("No recent expenses. Start tracking your expenses now!")
    
    # Category breakdown
    st.divider()
    st.subheader("Category Breakdown")
    if category_summary:
        for category, total in category_summary:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(category)
            with col2:
                st.write(f"Rs {total:,.2f}")
            max_total = max([t for _, t in category_summary]) if category_summary else 1
            st.progress(min(total / max_total, 1.0))
    else:
        st.info("No categories with expenses yet.")
