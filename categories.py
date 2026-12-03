# modules/categories.py
import streamlit as st
import sqlite3
from auth_guard import login_required
from db_utils import (
    get_user_categories, 
    add_category, 
    delete_category,
    get_category_expense_count
)

def render_categories():
    login_required()
    
    user_id = st.session_state.current_user['id']
    
    st.title("📁 Categories")
    st.write("Manage your expense categories")
    
    st.divider()
    
    # ADD NEW CATEGORY SECTION
    
    st.subheader("➕ Add New Category")
    
    with st.form("add_category_form", clear_on_submit=True):
        col1, col2 = st.columns([4, 1])
        
        with col1:
            new_category = st.text_input(
                "Category Name",
                placeholder="Enter new category name (e.g., Food, Transport)",
                label_visibility="collapsed"
            )
        
        with col2:
            submitted = st.form_submit_button("➕ Add", type="primary", use_container_width=True)
        
        if submitted:
            if new_category and new_category.strip():
                category_name = new_category.strip()
                
                if len(category_name) < 2:
                    st.error("❌ Category name must be at least 2 characters!")
                elif len(category_name) > 50:
                    st.error("❌ Category name cannot exceed 50 characters!")
                else:
                    if add_category(user_id, category_name):
                        st.success(f"✅ Category '{category_name}' added successfully!")
                        st.rerun()
                    else:
                        st.error("❌ Category already exists! Please use a different name.")
            else:
                st.warning("⚠️ Please enter a category name")
    
    st.divider()
    
    # VIEW ALL CATEGORIES SECTION
    st.subheader("📋 Your Categories")
    
    categories = get_user_categories(user_id)
    
    if categories:
        st.caption(f"Total: {len(categories)} categories")
        
        # Display categories in a simple list with delete buttons
        for category in categories:
            category_id, category_name = category
            
            # Get expense count
            expense_count = get_category_expense_count(user_id, category_id)
            
            col1, col2, col3 = st.columns([4, 1, 1])
            
            with col1:
                st.write(f"• {category_name}")
                st.caption(f"{expense_count} expense{'s' if expense_count != 1 else ''}")
            
            with col2:
                if expense_count > 0:
                    st.caption("🔒 Has expenses")
                else:
                    if st.button("🗑️ Delete", key=f"del_{category_id}", use_container_width=True):
                        if delete_category(user_id, category_id):
                            st.success(f"✅ Category '{category_name}' deleted!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to delete category")
            
            with col3:
                if expense_count > 0:
                    with st.popover("⚠️ Can't Delete"):
                        st.warning(f"This category has {expense_count} expense(s).")
                        st.caption("Delete the expenses first or reassign them to another category.")
            
            st.divider()
    else:
        st.info("📭 No categories found. Add your first category above!")
        
        # Show suggested categories
        with st.expander("💡 Suggested Categories"):
            st.markdown("""
                Here are some common categories to get you started:
                - 🍕 **Food & Dining**
                - 🚗 **Transportation**
                - 🛍️ **Shopping**
                - 💡 **Bills & Utilities**
                - 🎮 **Entertainment**
                - 🏥 **Healthcare**
                - 📚 **Education**
                - ✈️ **Travel**
                - 🏠 **Rent**
                - 🏦 **Insurance**
            """)
    
    st.divider()
    

    # CLEANUP SECTION - Delete Orphaned Expenses
 
    with st.expander("🧹 Advanced: Clean Up Orphaned Expenses"):
        st.warning("⚠️ This will delete expenses that don't belong to any category.")
        st.caption("Use this if you have expenses without a category.")
        
        if st.button("🧹 Delete Orphaned Expenses", type="primary"):
            try:
                conn = sqlite3.connect("app_data.db")
                cursor = conn.cursor()
                
                # Check orphaned expenses
                cursor.execute("""
                    SELECT COUNT(*) 
                    FROM expenses e
                    LEFT JOIN categories c ON e.category_id = c.id
                    WHERE e.user_id = ? AND c.id IS NULL
                """, (user_id,))
                count = cursor.fetchone()[0]
                
                if count > 0:
                    st.warning(f"Found {count} orphaned expense(s). Deleting...")
                    
                    cursor.execute("""
                        DELETE FROM expenses 
                        WHERE user_id = ? 
                        AND category_id NOT IN (SELECT id FROM categories WHERE user_id = ?)
                    """, (user_id, user_id))
                    conn.commit()
                    conn.close()
                    
                    st.success(f"✅ Deleted {count} orphaned expense(s)!")
                    st.rerun()
                else:
                    conn.close()
                    st.success("✅ No orphaned expenses found!")
            except Exception as e:
                st.error(f"Error cleaning up: {e}")
    
    st.divider()
    
    # Tips
    with st.expander("💡 Tips for Categories"):
        st.markdown("""
            ### 📌 Important Rules
            - ⚠️ **You cannot delete a category that has expenses**
            - 📝 To delete, first delete all expenses in that category
            - 🔄 Orphaned expenses can be cleaned up in the section above
            
            ### 📊 Why use categories?
            - Track where your money goes
            - See spending patterns in charts
            - Better budget management
        """)