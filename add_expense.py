import streamlit as st
from datetime import datetime
from auth_guard import login_required
from db_utils import (
    add_expense,
    get_user_categories
)

def render_add_expense():
    login_required()
    """Render add expense page"""
    user_id = st.session_state.current_user['id']
    
    st.title("Add New Expense")
    
    categories = get_user_categories(user_id)
    
    if not categories:
        st.warning("⚠️ You don't have any categories. Please add categories first.")
        return
    
    category_options = {cat[0]: cat[1] for cat in categories}
    
    with st.form("add_expense_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            category = st.selectbox(
                "Category",
                options=list(category_options.keys()),
                format_func=lambda x: category_options[x]
            )
            
            date = st.date_input("Date", datetime.now())
            
        with col2:
            amount = st.number_input("Amount (Rs)", min_value=0.01, step=0.01, max_value=1000000.0)
            description = st.text_input("Description", placeholder="Enter expense description")
        
        submitted = st.form_submit_button("Add Expense", type="primary", use_container_width=True)
        
        if submitted:
            if amount <= 0:
                st.error("Amount must be greater than 0")
            elif not description:
                st.error("Please enter a description")
            else:
                if add_expense(
                    user_id,
                    category,
                    date.strftime("%Y-%m-%d"),
                    amount,
                    description
                ):
                    st.success(f"Expense of Rs {amount:,.2f} added successfully!")
                    st.balloons()  # Celebration effect
                    st.rerun()
                else:
                    st.error("Failed to add expense")