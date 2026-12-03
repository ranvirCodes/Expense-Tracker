import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from auth_guard import login_required
from db_utils import (
    get_user_expenses,
    get_expenses_by_date_range,
    get_user_categories,
    update_expense,
    delete_expense,
    get_expense_by_id
)

def render_expenses():
    login_required()
    """Render expenses page with filtering and editing"""
    user_id = st.session_state.current_user['id']
    
    st.title("💳 My Expenses")
    
    # Get categories for filter and edit
    categories = get_user_categories(user_id)
    category_options = {cat[0]: cat[1] for cat in categories}
    category_list = ["All"] + [cat[1] for cat in categories]
    
    # FILTERS

    col1, col2, col3 = st.columns(3)
    with col1:
        filter_category = st.selectbox(
            "Filter by Category",
            options=category_list
        )
    with col2:
        start_date = st.date_input("Start Date", datetime.now() - timedelta(days=30))
    with col3:
        end_date = st.date_input("End Date", datetime.now())
    
    # Get expenses
    if filter_category == "All":
        expenses = get_expenses_by_date_range(
            user_id,
            start_date.strftime("%Y-%m-%d"),
            end_date.strftime("%Y-%m-%d")
        )
    else:
        cat_id = next((c[0] for c in categories if c[1] == filter_category), None)
        if cat_id:
            all_expenses = get_expenses_by_date_range(
                user_id,
                start_date.strftime("%Y-%m-%d"),
                end_date.strftime("%Y-%m-%d")
            )
            expenses = [e for e in all_expenses if e[4] == filter_category]
        else:
            expenses = []
    
    # DISPLAY EXPENSES WITH INLINE EDIT

    if expenses:
        st.write(f"Total expenses: {len(expenses)}")
        total_amount = sum([exp[2] for exp in expenses])
        st.metric("Total Amount", f"Rs {total_amount:,.2f}")
        
        # Display each expense
        for expense in expenses:
            exp_id, date, amount, description, category = expense
            
            with st.container():
                # Check if this expense is being edited
                is_editing = (st.session_state.get('edit_mode', False) and 
                             st.session_state.get('editing_expense_id') == exp_id)
                
                if not is_editing:
                    
                    # VIEW MODE - Show expense details
                    
                    col1, col2, col3, col4, col5 = st.columns([2, 2, 3, 1.5, 1.5])
                    
                    with col1:
                        st.caption("📅 Date")
                        st.write(date)
                    with col2:
                        st.caption("📁 Category")
                        st.write(category)
                    with col3:
                        st.caption("📝 Description")
                        st.write(description)
                    with col4:
                        st.caption("💰 Amount")
                        st.write(f"Rs {amount:,.2f}")
                    with col5:
                        if st.button("✏️ Edit", key=f"edit_{exp_id}", use_container_width=True):
                            st.session_state.editing_expense_id = exp_id
                            st.session_state.edit_mode = True
                            st.rerun()
                    
                    # Delete button
                    col_del1, col_del2 = st.columns([5, 1])
                    with col_del2:
                        if st.button("🗑️ Delete", key=f"delete_{exp_id}", use_container_width=True):
                            if delete_expense(exp_id, user_id):
                                st.success("✅ Expense deleted!")
                                st.rerun()
                    
                    st.divider()
                
                else:
                    
                    # EDIT MODE - Show edit form below this expense
                    
                    st.info(f"✏️ Editing expense: {description}")
                    
                    expense_data = get_expense_by_id(exp_id, user_id)
                    
                    if expense_data:
                        exp_id, date, amount, description, category_id, category_name = expense_data
                        
                        # Get current category index
                        cat_list = list(category_options.keys())
                        current_index = cat_list.index(category_id) if category_id in cat_list else 0
                        
                        with st.form(key=f"edit_form_{exp_id}"):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                edit_category = st.selectbox(
                                    "Category",
                                    options=cat_list,
                                    format_func=lambda x: category_options[x],
                                    index=current_index
                                )
                                edit_date = st.date_input("Date", pd.to_datetime(date))
                                
                            with col2:
                                edit_amount = st.number_input(
                                    "Amount (Rs)", 
                                    min_value=0.01,
                                    max_value=1000000.00,  
                                    step=0.01,
                                    value=float(amount)
                                )
                                edit_description = st.text_input("Description", value=description)
                            
                            col1, col2 = st.columns(2)
                            with col1:
                                update_clicked = st.form_submit_button(
                                    "💾 Update Expense", 
                                    type="primary", 
                                    use_container_width=True
                                )
                            with col2:
                                cancel_clicked = st.form_submit_button(
                                    "❌ Cancel", 
                                    use_container_width=True
                                )
                            
                            if update_clicked:
                                if update_expense(
                                    exp_id,
                                    user_id,
                                    edit_category,
                                    edit_date.strftime("%Y-%m-%d"),
                                    edit_amount,
                                    edit_description
                                ):
                                    st.success("✅ Expense updated successfully!")
                                    st.session_state.edit_mode = False
                                    st.session_state.editing_expense_id = None
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to update expense. Please try again.")
                            
                            if cancel_clicked:
                                st.session_state.edit_mode = False
                                st.session_state.editing_expense_id = None
                                st.rerun()
                        
                        st.divider()
                    else:
                        st.error("❌ Expense not found!")
                        st.session_state.edit_mode = False
                        st.session_state.editing_expense_id = None
                        st.rerun()
    
    else:
        st.info("📭 No expenses found for the selected filters.")
        # Reset edit mode if no expenses
        st.session_state.edit_mode = False
        st.session_state.editing_expense_id = None