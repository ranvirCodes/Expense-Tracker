# modules/charts.py
import streamlit as st
import pandas as pd
import plotly.express as px
from auth_guard import login_required
from db_utils import (
    get_category_expense_summary,
    get_monthly_summary
)

def render_charts():
    login_required()
    user_id = st.session_state.current_user['id']
    
    st.title("📊 Charts")
    
    col1, col2, col3 = st.columns([3, 1, 1])
    with col3:
        if st.button("🔄 Refresh Data", use_container_width=True):
            # Clear all cached data
            st.cache_data.clear()
            # Clear session state cache flag
            st.session_state.data_loaded = False
            st.rerun()
    
    st.divider()
    
    # FETCH FRESH DATA
    # Don't cache - always fetch fresh
    category_summary = get_category_expense_summary(user_id)
    monthly_summary = get_monthly_summary(user_id)
    
    
    # CHARTS SECTION
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Expenses by Category")
        if category_summary:
            # Convert to DataFrame
            df = pd.DataFrame(category_summary, columns=['Category', 'Total'])
            
            # Round totals to 2 decimal places
            df['Total'] = df['Total'].round(2)
            
            # Filter out any zero or negative values
            df = df[df['Total'] > 0]
            
            if not df.empty:
                # Create pie chart
                fig = px.pie(
                    df, 
                    values='Total', 
                    names='Category', 
                    title='Category Distribution',
                    color_discrete_sequence=px.colors.qualitative.Set3,
                    hover_data={'Total': ':,.2f'}
                )
                fig.update_layout(
                    height=400,
                    showlegend=True,
                    legend=dict(
                        orientation="v",
                        yanchor="middle",
                        y=0.5,
                        xanchor="left",
                        x=1.05
                    )
                )
                fig.update_traces(
                    textposition='inside',
                    textinfo='percent+label',
                    hovertemplate='<b>%{label}</b><br>Amount: ₹%{value:,.2f}<br>Percentage: %{percent:.1%}<extra></extra>'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Show total summary
                total_expenses = df['Total'].sum()
                st.metric("Total Expenses", f"₹{total_expenses:,.2f}")
            else:
                st.info("No valid expense data to display")
        else:
            st.info("📭 No expenses to display. Start adding your expenses!")
    
    with col2:
        st.subheader("📈 Monthly Trend")
        if monthly_summary:
            # Convert to DataFrame
            df = pd.DataFrame(monthly_summary, columns=['Month', 'Total'])
            df = df.sort_values('Month')
            df['Total'] = df['Total'].round(2)
            
            # Filter out any zero values
            df = df[df['Total'] > 0]
            
            if not df.empty:
                # Create line chart
                fig = px.line(
                    df, 
                    x='Month', 
                    y='Total', 
                    title='Monthly Expense Trend',
                    markers=True,
                    color_discrete_sequence=['#4dabf7']
                )
                fig.update_layout(
                    height=400,
                    xaxis_title="Month",
                    yaxis_title="Total Expenses (₹)",
                    hovermode='x unified'
                )
                fig.update_traces(
                    hovertemplate='<b>%{x}</b><br>Total: ₹%{y:,.2f}<extra></extra>',
                    line=dict(width=3),
                    marker=dict(size=8)
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Show monthly stats
                if len(df) > 0:
                    latest_month = df.iloc[-1]
                    total_expenses = df['Total'].sum()
                    st.metric("Total (All Months)", f"₹{total_expenses:,.2f}")
            else:
                st.info("No valid monthly data to display")
        else:
            st.info("📭 No monthly data available yet.")
    
    st.divider()
    
    # EXPORT DATA
    if category_summary or monthly_summary:
        st.subheader("📥 Export Data")
        col1, col2 = st.columns(2)
        
        with col1:
            if category_summary and st.button("Download Category Summary", use_container_width=True):
                df = pd.DataFrame(category_summary, columns=['Category', 'Total'])
                # Filter out zeros
                df = df[df['Total'] > 0]
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv,
                    file_name="category_summary.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        
        with col2:
            if monthly_summary and st.button("Download Monthly Trend", use_container_width=True):
                df = pd.DataFrame(monthly_summary, columns=['Month', 'Total'])
                # Filter out zeros
                df = df[df['Total'] > 0]
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv,
                    file_name="monthly_trend.csv",
                    mime="text/csv",
                    use_container_width=True
                )