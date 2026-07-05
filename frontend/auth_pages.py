import streamlit as st
from utils.api import make_request

def login_page():
    st.title("🔐 Login")
    
    with st.form("login_form"):
        email = st.text_input("Email", placeholder="Enter your email")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("Login", use_container_width=True)
        
        if submitted:
            if not email or not password:
                st.error("❌ Please fill in all fields")
                return
            
            try:
                with st.spinner("Logging in..."):
                    response = make_request("POST", "/api/login", {"email": email, "password": password})
                    
                    if response and response.status_code == 200:
                        st.session_state.token = response.json()["access_token"]
                        
                        # Get user info
                        user_response = make_request("GET", "/api/me")
                        if user_response and user_response.status_code == 200:
                            st.session_state.user = user_response.json()
                            st.success("✅ Login successful! 🎉")
                            st.session_state.page = "dashboard"
                            st.rerun()
                        else:
                            st.error("❌ Failed to get user information")
                    elif response is None:
                        # Error already shown in make_request
                        pass
                    else:
                        # Error already shown in make_request
                        pass
            except Exception as e:
                st.error(f"❌ Login failed: {str(e)}")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Create Account", use_container_width=True):
            st.session_state.page = "signup"
            st.rerun()

def signup_page():
    st.title("📝 Sign Up")
    
    with st.form("signup_form"):
        username = st.text_input("Username", placeholder="Choose a username")
        email = st.text_input("Email", placeholder="Enter your email")
        password = st.text_input("Password", type="password", placeholder="Enter a strong password")
        confirm = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
        submitted = st.form_submit_button("Sign Up", use_container_width=True)
        
        if submitted:
            if not all([username, email, password, confirm]):
                st.error("❌ Please fill in all fields")
                return
            
            if password != confirm:
                st.error("❌ Passwords do not match")
                return
            
            if len(password) < 6:
                st.error("❌ Password must be at least 6 characters")
                return
            
            try:
                with st.spinner("Creating account..."):
                    response = make_request("POST", "/api/signup", {
                        "username": username,
                        "email": email,
                        "password": password
                    })
                    
                    if response and response.status_code == 200:
                        st.success("✅ Account created! Check your email for OTP 📧")
                        st.session_state.temp_email = email
                        st.session_state.page = "verify"
                        st.rerun()
                    elif response is None:
                        # Error already shown in make_request
                        pass
            except Exception as e:
                st.error(f"❌ Signup failed: {str(e)}")
    
    if st.button("Back to Login", use_container_width=True):
        st.session_state.page = "login"
        st.rerun()

def verify_page():
    st.title("✉️ Verify Email")
    
    email = st.session_state.get("temp_email", "")
    if not email:
        st.error("❌ Email not found. Please sign up again.")
        if st.button("Go to Signup"):
            st.session_state.page = "signup"
            st.rerun()
        return
    
    st.info(f"OTP sent to: **{email}**")
    
    # Initialize verification status
    if "verified_success" not in st.session_state:
        st.session_state.verified_success = False
    
    # VERIFICATION FORM
    with st.form("verify_form"):
        otp = st.text_input("Enter OTP", placeholder="Enter 6-digit OTP", max_chars=6)
        submitted = st.form_submit_button("Verify", use_container_width=True)
        
        if submitted:
            if not otp:
                st.error("❌ Please enter the OTP")
            elif len(otp) != 6:
                st.error("❌ OTP must be 6 digits")
            else:
                try:
                    with st.spinner("Verifying..."):
                        response = make_request("POST", "/api/verify-otp", {"email": email, "otp": otp})
                        
                        if response and response.status_code == 200:
                            st.success("✅ Email verified successfully! 🎉")
                            st.session_state.verified_success = True
                            st.rerun()  # Rerun to show the button outside form
                        elif response is None:
                            pass  # Error already shown
                except Exception as e:
                    st.error(f"❌ Verification failed: {str(e)}")
    

    if st.session_state.verified_success:
        st.info("You can now login with your credentials")
        if st.button("Go to Login", use_container_width=True):
            st.session_state.page = "login"
            st.rerun()
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Resend OTP", use_container_width=True):
            try:
                with st.spinner("Sending OTP..."):
                    response = make_request("POST", "/api/resend-otp", {"email": email})
                    if response and response.status_code == 200:
                        st.success("✅ New OTP sent! Check your email 📧")
                    elif response is None:
                        pass
            except Exception as e:
                st.error(f"❌ Failed to resend OTP: {str(e)}")
    
    with col2:
        if st.button("Back to Login", use_container_width=True):
            st.session_state.page = "login"
            st.rerun()