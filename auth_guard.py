import streamlit as st


def is_logged_in():
    return st.session_state.get('logged_in', False)

def login_required():
    if not is_logged_in():
        st.error("Please login first.")
        st.stop()