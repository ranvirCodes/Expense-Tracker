# modules/profile.py
import streamlit as st
import re
from auth_guard import login_required
from db_utils import (
    get_user_by_id,
    update_username,
    update_email,
    update_password,
    delete_user_account,
    check_username_exists,
    check_email_exists
)
from utils import send_email_otp, verify_email_otp

def render_profile():
    """Render profile settings page"""
    login_required()
    
    user_id = st.session_state.current_user['id']
    user = get_user_by_id(user_id)
    
    if not user:
        st.error("User not found!")
        return
    
    # Update session state with fresh data from database
    st.session_state.current_user['username'] = user['username']
    st.session_state.current_user['email'] = user['email']
    
    st.title("⚙️ Account Settings")
    st.write(f"Manage your account settings for **{user['username']}**")
    
    st.divider()
    
    # Create tabs for different settings
    tab1, tab2, tab3, tab4 = st.tabs(["Change Username", "Change Email", "Change Password", "Delete Account"])
    
    with tab1:
        render_change_username(user_id, user['username'])
    
    with tab2:
        render_change_email(user_id, user['email'])
    
    with tab3:
        render_change_password(user_id)
    
    with tab4:
        render_delete_account(user_id, user['username'])

def render_change_username(user_id, current_username):
    """Render change username form"""
    st.subheader("Change Username")
    
    # Get fresh username from session state
    current_username = st.session_state.current_user['username']
    st.write(f"Current username: **{current_username}**")
    
    with st.form("change_username_form"):
        new_username = st.text_input(
            "New Username",
            placeholder="Enter new username",
            help="Must be at least 5 characters and contain at least 3 letters"
        )
        
        # Real-time validation
        if new_username:
            if new_username == current_username:
                st.warning("This is your current username. Please enter a different one.")
            elif len(new_username) < 5:
                st.error("Username must be at least 5 characters")
            elif len(re.findall(r"[A-Za-z]", new_username)) < 3:
                st.error("Username must contain at least 3 letters")
            elif check_username_exists(new_username):
                st.error("Username already taken!")
            else:
                st.success("Username available!")
        
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button("Update Username", type="primary", use_container_width=True)
        with col2:
            if st.form_submit_button("Cancel", use_container_width=True):
                st.rerun()
        
        if submitted:
            # Double-check with fresh data
            fresh_user = get_user_by_id(user_id)
            if not fresh_user:
                st.error("User not found!")
                return
                
            if not new_username:
                st.error("Please enter a new username")
            elif new_username == fresh_user['username']:
                st.error("New username cannot be the same as current username!")
            elif len(new_username) < 5:
                st.error("Username must be at least 5 characters")
            elif len(re.findall(r"[A-Za-z]", new_username)) < 3:
                st.error("Username must contain at least 3 letters")
            elif check_username_exists(new_username):
                st.error("Username already taken!")
            else:
                if update_username(user_id, new_username):
                    st.session_state.current_user['username'] = new_username
                    st.success(f"✅ Username updated to '{new_username}'!")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("Failed to update username. Please try again.")

def render_change_email(user_id, current_email):
    """Render change email form with OTP verification"""
    st.subheader("Change Email")
    
    current_email = st.session_state.current_user['email']
    st.write(f"Current email: **{current_email}**")
    
    if 'new_email_step' not in st.session_state:
        st.session_state.new_email_step = "enter_email"
    
    if st.session_state.new_email_step == "enter_email":
        with st.form("change_email_form"):
            new_email = st.text_input(
                "New Email",
                placeholder="Enter new email address",
                help="Enter a valid email address"
            )
            
            if new_email:
                if '@' not in new_email or '.' not in new_email:
                    st.error("Please enter a valid email address")
                elif new_email == current_email:
                    st.warning("This is your current email. Please enter a different one.")
                elif check_email_exists(new_email):
                    st.error("Email already registered!")
                else:
                    st.success("Email available!")
            
            col1, col2 = st.columns(2)
            with col1:
                submitted = st.form_submit_button("Send OTP", type="primary", use_container_width=True)
            with col2:
                if st.form_submit_button("Cancel", use_container_width=True):
                    st.rerun()
            
            if submitted:
                fresh_user = get_user_by_id(user_id)
                if not fresh_user:
                    st.error("User not found!")
                    return
                    
                if not new_email:
                    st.error("Please enter a new email")
                elif '@' not in new_email or '.' not in new_email:
                    st.error("Please enter a valid email address")
                elif new_email == fresh_user['email']:
                    st.error("New email cannot be the same as current email!")
                elif check_email_exists(new_email):
                    st.error("Email already registered!")
                else:
                    st.session_state.pending_new_email = new_email
                    send_email_otp(new_email)
                    st.session_state.new_email_step = "verify_otp"
                    st.session_state.email_otp_attempts = 0
                    st.rerun()
    
    elif st.session_state.new_email_step == "verify_otp":
        st.info(f"📧 OTP sent to: **{st.session_state.pending_new_email}**")
        
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            otp_input = st.text_input(
                "Enter OTP",
                key="email_change_otp",
                placeholder="Enter 6-digit OTP",
                type="password"
            )
        
        with col2:
            if st.button("Verify OTP", use_container_width=True):
                if otp_input:
                    try:
                        if int(otp_input) == st.session_state.generated_email_otp:
                            if check_email_exists(st.session_state.pending_new_email):
                                st.error("Email was taken by someone else. Please try again.")
                                st.session_state.new_email_step = "enter_email"
                                st.session_state.pending_new_email = None
                                st.rerun()
                                return
                                
                            if update_email(user_id, st.session_state.pending_new_email):
                                st.session_state.current_user['email'] = st.session_state.pending_new_email
                                st.success(f"✅ Email updated successfully to {st.session_state.pending_new_email}!")
                                st.balloons()
                                st.session_state.new_email_step = "enter_email"
                                st.session_state.pending_new_email = None
                                st.session_state.generated_email_otp = None
                                st.rerun()
                            else:
                                st.error("Failed to update email. Please try again.")
                        else:
                            st.session_state.email_otp_attempts = st.session_state.get('email_otp_attempts', 0) + 1
                            remaining = 3 - st.session_state.email_otp_attempts
                            st.error(f"Invalid OTP. {remaining} attempts remaining.")
                            if st.session_state.email_otp_attempts >= 3:
                                st.error("Too many failed attempts. Please try again.")
                                st.session_state.new_email_step = "enter_email"
                                st.rerun()
                    except ValueError:
                        st.error("Please enter a valid numeric OTP")
                else:
                    st.warning("Please enter the OTP")
        
        with col3:
            if st.button("Resend OTP", use_container_width=True):
                st.session_state.email_otp_attempts = 0
                send_email_otp(st.session_state.pending_new_email)
                st.rerun()
        
        if st.button("← Back to Change Email"):
            st.session_state.new_email_step = "enter_email"
            st.session_state.pending_new_email = None
            st.rerun()

def render_change_password(user_id):
    """Render change password form - WITHOUT Clear button"""
    st.subheader("Change Password")
    
    with st.form("change_password_form"):
        current_password = st.text_input("Current Password", type="password", placeholder="Enter your current password")
        new_password = st.text_input("New Password", type="password", placeholder="Min 6 characters")
        confirm_password = st.text_input("Confirm New Password", type="password", placeholder="Confirm your new password")
        
        if new_password and confirm_password:
            if new_password != confirm_password:
                st.warning("Passwords do not match")
            elif len(new_password) < 6:
                st.warning("Password must be at least 6 characters")

        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button("Update Password", type="primary", use_container_width=True)
        with col2:
            if st.form_submit_button("Cancel", use_container_width=True):
                st.rerun()
        
        if submitted:
            errors = []
            
            if not current_password:
                errors.append("Please enter your current password")
            elif not new_password:
                errors.append("Please enter a new password")
            elif len(new_password) < 6:
                errors.append("Password must be at least 6 characters")
            elif new_password != confirm_password:
                errors.append("Passwords do not match")
            
            if errors:
                for error in errors:
                    st.error(f"{error}")
            else:
                from db_utils import get_user_by_username
                from utils import verify_password
                
                user = get_user_by_username(st.session_state.current_user['username'])
                
                if user and verify_password(current_password, user[2]):
                    if verify_password(new_password, user[2]):
                        st.error("New password cannot be the same as current password!")
                    else:
                        if update_password(user_id, new_password):
                            st.success("✅ Password updated successfully!")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error("Failed to update password. Please try again.")
                else:
                    st.error("Current password is incorrect.")

def render_delete_account(user_id, username):
    """Render delete account form - COMPLETELY FIXED"""
    st.subheader("🗑️ Delete Account")
    st.warning("⚠️ Danger Zone: This action is irreversible!")
    st.write("Deleting your account will permanently remove:")
    st.markdown("""
    - All your expenses
    - All your categories
    - Your profile information
    """)
    
    st.divider()
    
    # Step 1: Initial form for deletion
    with st.form("delete_account_form"):
        reason = st.selectbox(
            "Why are you deleting your account?",
            options=[
                "Select a reason...",
                "I don't use the app anymore",
                "I found a better alternative",
                "The app is too complex",
                "Privacy concerns",
                "Too many emails/notifications",
                "Technical issues",
                "Other"
            ]
        )
        
        if reason == "Other":
            other_reason = st.text_area(
                "Please specify:",
                placeholder="Tell us why you're leaving..."
            )
        
        feedback = st.text_area(
            "Additional feedback (optional)",
            placeholder="Any suggestions to improve the app?",
            help="We value your feedback!"
        )
        
        confirm_username = st.text_input(
            f"Type your username **{username}** to confirm:",
            placeholder="Enter your username"
        )
        
        st.warning("⚠️ This will permanently delete all your data!")
        
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button(
                "Delete Account",
                type="primary",
                use_container_width=True
            )
        with col2:
            if st.form_submit_button("Cancel", use_container_width=True):
                st.rerun()
        
        if submitted:
            errors = []
            
            if reason == "Select a reason...":
                errors.append("Please select a reason for deleting your account")
            
            if confirm_username != username:
                errors.append("Username confirmation does not match")
            
            if errors:
                for error in errors:
                    st.error(error)
            else:
                # Store deletion info in session state
                st.session_state.delete_reason = reason
                st.session_state.delete_feedback = feedback
                st.session_state.confirm_delete = True
                st.rerun()
    
    # Step 2: Final confirmation OUTSIDE the form
    if st.session_state.get('confirm_delete', False):
        st.warning("⚠️⚠️⚠️ FINAL WARNING: This action cannot be undone! ⚠️⚠️⚠️")
        st.error(f"You are about to permanently delete your account: **{username}**")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🗑️ YES, DELETE FOREVER", type="primary", use_container_width=True):
                # Actually delete the account
                if delete_user_account(user_id):
                    st.success("✅ Account deleted successfully!")
                    st.info("We're sorry to see you go. Your feedback helps us improve.")
                    
                    # Clear session state
                    st.session_state.logged_in = False
                    st.session_state.current_user = None
                    st.session_state.auth_mode = "login"
                    st.session_state.confirm_delete = False
                    st.rerun()
                else:
                    st.error("Failed to delete account. Please try again or contact support.")
        
        with col2:
            if st.button("❌ Cancel Deletion", use_container_width=True):
                st.session_state.confirm_delete = False
                st.rerun()