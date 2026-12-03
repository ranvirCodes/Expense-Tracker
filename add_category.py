import streamlit as st
from auth_guard import login_required
from db_utils import add_category

def render_add_category():
    login_required()

    user_id = st.session_state.current_user['id']

    st.title("Add Category")

    with st.form("add_category_form"):
        new_category = st.text_input(
            "Category Name",
            placeholder="Enter category name"
        )

        submitted = st.form_submit_button(
            "Add Category",
            type="primary"
        )

        if submitted:
            if new_category:
                if add_category(user_id, new_category):
                    st.success(f"Category '{new_category}' added successfully!")
                    st.rerun()
                else:
                    st.error("Category already exists.")
            else:
                st.warning("Please enter a category name")