import streamlit as st
from utils.api import make_request

def dashboard_page():
    user = st.session_state.user
    
    st.sidebar.title(f"👋 {user['username']}")
    st.sidebar.divider()
    
    if st.sidebar.button("📝 Blogs", use_container_width=True):
        st.session_state.page = "blogs"
        st.rerun()
    
    if st.sidebar.button("📂 Categories", use_container_width=True):
        st.session_state.page = "categories"
        st.rerun()
    
    st.sidebar.divider()
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()
    
    st.title(f"👋 Welcome, {user['username']}!")
    st.divider()
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("📋 User Information")
        st.write(f"**Email:** {user['email']}")
        st.write(f"**Username:** {user['username']}")
    with col2:
        st.subheader("✅ Status")
        st.write(f"**Verified:** {'✅ Yes' if user['is_verified'] else '❌ No'}")
    
    st.divider()
    st.info("ℹ️ Use the sidebar to navigate to Blogs and Categories")

def blogs_page():
    user = st.session_state.user
    
    # Sidebar
    st.sidebar.title(f"👋 {user['username']}")
    st.sidebar.divider()
    
    if st.sidebar.button("📊 Dashboard", use_container_width=True):
        st.session_state.page = "dashboard"
        st.rerun()
    
    if st.sidebar.button("📂 Categories", use_container_width=True):
        st.session_state.page = "categories"
        st.rerun()
    
    st.sidebar.divider()
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()
    
    st.title("📝 Blogs")
    st.divider()
    
    # Get categories for dropdown
    cat_response = make_request("GET", "/api/categories")
    categories = cat_response.json() if cat_response and cat_response.status_code == 200 else []
    
    # Create Blog
    with st.expander("✏️ Create New Blog", expanded=False):
        with st.form("create_blog_form"):
            title = st.text_input("Blog Title")
            content = st.text_area("Content", height=200)
            category_id = st.selectbox(
                "Category",
                options=[(c['id'], c['name']) for c in categories],
                format_func=lambda x: x[1]
            )
            status = st.selectbox("Status", ["Draft", "Published", "Archived"])
            submitted = st.form_submit_button("Create Blog", use_container_width=True)
            
            if submitted:
                if not title or not content:
                    st.error("Title and content are required")
                else:
                    response = make_request("POST", "/api/blogs", {
                        "title": title,
                        "content": content,
                        "category_id": category_id[0],
                        "status": status
                    })
                    if response and response.status_code == 200:
                        st.success("Blog created successfully! 🎉")
                        st.rerun()
                    elif response:
                        st.error(response.json().get("detail", "Failed to create blog"))
    
    # Filters
    st.subheader("All Blogs")
    col1, col2 = st.columns(2)
    with col1:
        status_filter = st.selectbox("Filter by Status", ["All", "Draft", "Published", "Archived"])
    with col2:
        category_filter = st.selectbox("Filter by Category", ["All"] + [c['name'] for c in categories])
    
    # Get blogs
    response = make_request("GET", "/api/blogs")
    
    if response and response.status_code == 200:
        blogs = response.json()
        
        # Apply filters
        if status_filter != "All":
            blogs = [b for b in blogs if b['status'] == status_filter]
        if category_filter != "All":
            blogs = [b for b in blogs if b.get('category', {}).get('name') == category_filter]
        
        if blogs:
            for blog in blogs:
                with st.container():
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.subheader(blog['title'])
                        st.caption(f"📂 {blog.get('category', {}).get('name', 'Uncategorized')} • 📅 {blog['created_at'][:10]}")
                        st.caption(f"Status: {blog['status']} • Author: {blog.get('author', {}).get('username', 'Unknown')}")
                        with st.expander("Read more..."):
                            st.write(blog['content'])
                    with col2:
                        if blog['author_id'] == user['id']:
                            if st.button(f"✏️ Edit", key=f"edit_blog_{blog['id']}"):
                                st.session_state.edit_blog = blog
                            if st.button(f"🗑️ Delete", key=f"del_blog_{blog['id']}"):
                                del_response = make_request("DELETE", f"/api/blogs/{blog['id']}")
                                if del_response and del_response.status_code == 200:
                                    st.success("Blog deleted!")
                                    st.rerun()
                    st.divider()
        else:
            st.info("No blogs found. Create your first blog!")
    
    # Edit Blog Modal
    if hasattr(st.session_state, 'edit_blog'):
        blog = st.session_state.edit_blog
        with st.expander(f"✏️ Edit Blog: {blog['title']}", expanded=True):
            with st.form("edit_blog_form"):
                title = st.text_input("Blog Title", value=blog['title'])
                content = st.text_area("Content", value=blog['content'], height=200)
                category_id = st.selectbox(
                    "Category",
                    options=[(c['id'], c['name']) for c in categories],
                    format_func=lambda x: x[1],
                    index=next((i for i, c in enumerate(categories) if c['id'] == blog['category_id']), 0)
                )
                status = st.selectbox("Status", ["Draft", "Published", "Archived"], index=["Draft", "Published", "Archived"].index(blog['status']))
                submitted = st.form_submit_button("Update Blog", use_container_width=True)
                
                if submitted:
                    if not title or not content:
                        st.error("Title and content are required")
                    else:
                        response = make_request("PUT", f"/api/blogs/{blog['id']}", {
                            "title": title,
                            "content": content,
                            "category_id": category_id[0],
                            "status": status
                        })
                        if response and response.status_code == 200:
                            st.success("Blog updated successfully! 🎉")
                            del st.session_state.edit_blog
                            st.rerun()
                        elif response:
                            st.error(response.json().get("detail", "Failed to update blog"))
            
            if st.button("Cancel", use_container_width=True):
                del st.session_state.edit_blog
                st.rerun()

def categories_page():
    user = st.session_state.user
    
    # Sidebar
    st.sidebar.title(f"👋 {user['username']}")
    st.sidebar.divider()
    
    if st.sidebar.button("📊 Dashboard", use_container_width=True):
        st.session_state.page = "dashboard"
        st.rerun()
    
    if st.sidebar.button("📝 Blogs", use_container_width=True):
        st.session_state.page = "blogs"
        st.rerun()
    
    st.sidebar.divider()
    if st.sidebar.button("🚪 Logout", use_container_width=True):
        st.session_state.token = None
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()
    
    st.title("📂 Categories")
    st.divider()
    
    # Create Category
    with st.expander("➕ Create New Category", expanded=False):
        with st.form("create_category_form"):
            name = st.text_input("Category Name")
            description = st.text_area("Description (Optional)")
            submitted = st.form_submit_button("Create Category", use_container_width=True)
            
            if submitted:
                if not name:
                    st.error("Category name is required")
                else:
                    response = make_request("POST", "/api/categories", {
                        "name": name,
                        "description": description
                    })
                    if response and response.status_code == 200:
                        st.success("Category created successfully! 🎉")
                        st.rerun()
                    elif response:
                        st.error(response.json().get("detail", "Failed to create category"))
    
    # List Categories
    st.subheader("All Categories")
    response = make_request("GET", "/api/categories")
    
    if response and response.status_code == 200:
        categories = response.json()
        if categories:
            for cat in categories:
                with st.container():
                    col1, col2, col3 = st.columns([3, 1, 1])
                    with col1:
                        st.write(f"**{cat['name']}**")
                        if cat['description']:
                            st.caption(cat['description'])
                    with col2:
                        if st.button(f"✏️ Edit", key=f"edit_cat_{cat['id']}"):
                            st.session_state.edit_category = cat
                    with col3:
                        if st.button(f"🗑️ Delete", key=f"del_cat_{cat['id']}"):
                            if st.session_state.user['id'] == cat['created_by']:
                                del_response = make_request("DELETE", f"/api/categories/{cat['id']}")
                                if del_response and del_response.status_code == 200:
                                    st.success("Category deleted!")
                                    st.rerun()
                            else:
                                st.error("You can only delete your own categories")
                    st.divider()
        else:
            st.info("No categories found. Create your first category!")
    
    # Edit Category Modal
    if hasattr(st.session_state, 'edit_category'):
        cat = st.session_state.edit_category
        with st.expander(f"✏️ Edit Category: {cat['name']}", expanded=True):
            with st.form("edit_category_form"):
                name = st.text_input("Category Name", value=cat['name'])
                description = st.text_area("Description", value=cat.get('description', ''))
                submitted = st.form_submit_button("Update Category", use_container_width=True)
                
                if submitted:
                    if not name:
                        st.error("Category name is required")
                    else:
                        response = make_request("PUT", f"/api/categories/{cat['id']}", {
                            "name": name,
                            "description": description
                        })
                        if response and response.status_code == 200:
                            st.success("Category updated successfully! 🎉")
                            del st.session_state.edit_category
                            st.rerun()
                        elif response:
                            st.error(response.json().get("detail", "Failed to update category"))
            
            if st.button("Cancel", use_container_width=True):
                del st.session_state.edit_category
                st.rerun()