import streamlit as st
from auth_pages import login_page, signup_page, verify_page
from dashboard_pages import dashboard_page, blogs_page, categories_page
from utils.api import make_request

# Initialize session state
if "token" not in st.session_state:
    st.session_state.token = None
    st.session_state.user = None
    st.session_state.page = "login"
    st.session_state.temp_email = ""

# Main app
def main():
    st.set_page_config(page_title="Blog App", page_icon="📝", layout="wide")
    
    # Custom CSS
    st.markdown("""
    <style>
    .stButton > button {
        width: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.5rem;
        font-weight: 500;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Page routing
    if st.session_state.page == "login":
        login_page()
    elif st.session_state.page == "signup":
        signup_page()
    elif st.session_state.page == "verify":
        verify_page()
    elif st.session_state.page == "dashboard":
        dashboard_page()
    elif st.session_state.page == "blogs":
        blogs_page()
    elif st.session_state.page == "categories":
        categories_page()

if __name__ == "__main__":
    main()