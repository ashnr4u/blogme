import requests
import streamlit as st
import traceback

API_URL = "http://localhost:8000"

def make_request(method, endpoint, data=None, show_error=True):
    """
    Make API request with authentication and error handling
    
    Args:
        method: HTTP method (GET, POST, PUT, DELETE)
        endpoint: API endpoint
        data: Request data (for POST/PUT)
        show_error: Whether to show error messages in UI
    
    Returns:
        Response object or None if error
    """
    headers = {}
    if st.session_state.get("token"):
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    
    try:
        if method == "GET":
            response = requests.get(f"{API_URL}{endpoint}", headers=headers, timeout=30)
        elif method == "POST":
            response = requests.post(f"{API_URL}{endpoint}", json=data, headers=headers, timeout=30)
        elif method == "PUT":
            response = requests.put(f"{API_URL}{endpoint}", json=data, headers=headers, timeout=30)
        elif method == "DELETE":
            response = requests.delete(f"{API_URL}{endpoint}", headers=headers, timeout=30)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        # Handle error responses
        if response.status_code >= 400:
            error_detail = "An error occurred"
            try:
                error_data = response.json()
                if "detail" in error_data:
                    error_detail = error_data["detail"]
                elif "message" in error_data:
                    error_detail = error_data["message"]
            except:
                error_detail = response.text or "Unknown error"
            
            if show_error:
                st.error(f"❌ {error_detail}")
            
            # Log error for debugging
            print(f"API Error: {method} {endpoint} - {response.status_code} - {error_detail}")
            return None
        
        return response
        
    except requests.exceptions.ConnectionError:
        if show_error:
            st.error("❌ Cannot connect to server. Make sure backend is running on port 8000")
        print(f"Connection Error: {method} {endpoint}")
        return None
        
    except requests.exceptions.Timeout:
        if show_error:
            st.error("❌ Request timed out. Server might be slow or unresponsive.")
        print(f"Timeout Error: {method} {endpoint}")
        return None
        
    except requests.exceptions.RequestException as e:
        if show_error:
            st.error(f"❌ Request failed: {str(e)}")
        print(f"Request Error: {method} {endpoint} - {str(e)}")
        return None
        
    except Exception as e:
        if show_error:
            st.error(f"❌ Unexpected error: {str(e)}")
        print(f"Unexpected Error: {method} {endpoint} - {str(e)}\n{traceback.format_exc()}")
        return None

def get_current_user():
    """Get current user info with error handling"""
    try:
        response = make_request("GET", "/api/me", show_error=False)
        if response and response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        print(f"Error getting current user: {e}")
        return None