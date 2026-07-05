from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List
import traceback
import logging
from models import User, OTP, Category, Blog
from database import engine, get_db
from auth import (
    hash_password, verify_password, create_token, 
    get_current_user, create_and_send_otp
)
from config import settings
from schemas import *

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Blog API with Authentication")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables
try:
    User.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created successfully")
except Exception as e:
    logger.error(f"❌ Failed to create database tables: {e}")

# ==================== AUTH ROUTES ====================

@app.post("/api/signup")
def signup(user_data: UserCreate, db: Session = Depends(get_db)):
    try:
        logger.info(f"📝 Signup attempt for email: {user_data.email}")
        
        # Check if user exists
        existing = db.query(User).filter(
            (User.email == user_data.email) | 
            (User.username == user_data.username)
        ).first()
        if existing:
            logger.warning(f"⚠️ User already exists: {user_data.email}")
            raise HTTPException(
                status_code=400, 
                detail="Email or username already exists"
            )
        
        # Create user
        user = User(
            email=user_data.email,
            username=user_data.username,
            hashed_password=hash_password(user_data.password)
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        
        # Send OTP
        try:
            create_and_send_otp(db, user_data.email)
            logger.info(f"✅ OTP sent to: {user_data.email}")
        except Exception as email_error:
            logger.error(f"❌ Failed to send OTP email: {email_error}")
            # Don't fail signup if email fails, but log it
        
        return {"message": "Account created! Check your email for OTP"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Signup error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="An error occurred during signup. Please try again."
        )

@app.post("/api/verify-otp")
def verify_otp(otp_data: OTPVerify, db: Session = Depends(get_db)):
    try:
        logger.info(f"🔐 Verifying OTP for: {otp_data.email}")
        
        db_otp = db.query(OTP).filter(
            OTP.email == otp_data.email,
            OTP.otp_code == otp_data.otp,
            OTP.is_used == False
        ).first()
        
        if not db_otp:
            logger.warning(f"⚠️ Invalid OTP for: {otp_data.email}")
            raise HTTPException(status_code=400, detail="Invalid OTP")
        
        if datetime.utcnow() > db_otp.expires_at:
            logger.warning(f"⚠️ Expired OTP for: {otp_data.email}")
            raise HTTPException(status_code=400, detail="OTP expired")
        
        db_otp.is_used = True
        user = db.query(User).filter(User.email == otp_data.email).first()
        if user:
            user.is_verified = True
            db.commit()
            logger.info(f"✅ Email verified for: {otp_data.email}")
        else:
            logger.error(f"❌ User not found for OTP: {otp_data.email}")
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": "Email verified successfully!"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ OTP verification error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="An error occurred during verification. Please try again."
        )

@app.post("/api/login", response_model=TokenResponse)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    try:
        logger.info(f"🔑 Login attempt for: {login_data.email}")
        
        user = db.query(User).filter(User.email == login_data.email).first()
        
        if not user or not verify_password(login_data.password, user.hashed_password):
            logger.warning(f"⚠️ Invalid credentials for: {login_data.email}")
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not user.is_verified:
            logger.warning(f"⚠️ Unverified email: {login_data.email}")
            raise HTTPException(status_code=401, detail="Please verify your email first")
        
        token = create_token({"sub": user.email})
        logger.info(f"✅ Login successful for: {login_data.email}")
        return {"access_token": token, "token_type": "bearer"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Login error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="An error occurred during login. Please try again."
        )

@app.get("/api/me", response_model=UserResponse)
def get_me(current_user = Depends(get_current_user)):
    try:
        return current_user
    except Exception as e:
        logger.error(f"❌ Get user error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="Could not fetch user information"
        )

@app.post("/api/resend-otp")
def resend_otp(email_data: dict, db: Session = Depends(get_db)):
    try:
        email = email_data.get("email")
        if not email:
            raise HTTPException(status_code=400, detail="Email is required")
        
        logger.info(f"📧 Resending OTP to: {email}")
        
        user = db.query(User).filter(User.email == email).first()
        if not user:
            logger.warning(f"⚠️ User not found for OTP resend: {email}")
            raise HTTPException(status_code=404, detail="User not found")
        
        if user.is_verified:
            logger.warning(f"⚠️ Already verified: {email}")
            raise HTTPException(status_code=400, detail="Already verified")
        
        create_and_send_otp(db, email)
        logger.info(f"✅ OTP resent to: {email}")
        return {"message": "New OTP sent to your email"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Resend OTP error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="Failed to resend OTP. Please try again."
        )

# ==================== CATEGORY ROUTES ====================

@app.post("/api/categories", response_model=CategoryResponse)
def create_category(
    category_data: CategoryCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"📂 Creating category: {category_data.name} by user {current_user.id}")
        
        existing = db.query(Category).filter(Category.name == category_data.name).first()
        if existing:
            raise HTTPException(status_code=400, detail="Category already exists")
        
        category = Category(
            name=category_data.name,
            description=category_data.description,
            created_by=current_user.id
        )
        db.add(category)
        db.commit()
        db.refresh(category)
        logger.info(f"✅ Category created: {category.name}")
        return category
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Create category error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create category. Please try again."
        )

@app.get("/api/categories", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    try:
        categories = db.query(Category).order_by(Category.name).all()
        return categories
    except Exception as e:
        logger.error(f"❌ Get categories error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch categories"
        )

@app.get("/api/categories/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)):
    try:
        category = db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        return category
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get category error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch category"
        )

@app.put("/api/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    category_data: CategoryUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"✏️ Updating category {category_id} by user {current_user.id}")
        
        category = db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        
        if category.created_by != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this category")
        
        if category_data.name:
            existing = db.query(Category).filter(
                Category.name == category_data.name,
                Category.id != category_id
            ).first()
            if existing:
                raise HTTPException(status_code=400, detail="Category name already exists")
            category.name = category_data.name
        
        if category_data.description is not None:
            category.description = category_data.description
        
        db.commit()
        db.refresh(category)
        logger.info(f"✅ Category updated: {category.name}")
        return category
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Update category error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update category. Please try again."
        )

@app.delete("/api/categories/{category_id}")
def delete_category(
    category_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"🗑️ Deleting category {category_id} by user {current_user.id}")
        
        category = db.query(Category).filter(Category.id == category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        
        if category.created_by != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this category")
        
        db.delete(category)
        db.commit()
        logger.info(f"✅ Category deleted: {category.name}")
        return {"message": "Category deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Delete category error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to delete category. Please try again."
        )

# ==================== BLOG ROUTES ====================

@app.post("/api/blogs", response_model=BlogResponse)
def create_blog(
    blog_data: BlogCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"📝 Creating blog: {blog_data.title} by user {current_user.id}")
        
        category = db.query(Category).filter(Category.id == blog_data.category_id).first()
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        
        blog = Blog(
            title=blog_data.title,
            content=blog_data.content,
            status=blog_data.status,
            author_id=current_user.id,
            category_id=blog_data.category_id
        )
        db.add(blog)
        db.commit()
        db.refresh(blog)
        logger.info(f"✅ Blog created: {blog.title}")
        return blog
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Create blog error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create blog. Please try again."
        )

@app.get("/api/blogs", response_model=List[BlogResponse])
def get_blogs(
    status: Optional[str] = None,
    category_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    try:
        query = db.query(Blog)
        
        if status:
            query = query.filter(Blog.status == status)
        if category_id:
            query = query.filter(Blog.category_id == category_id)
        
        blogs = query.order_by(Blog.created_at.desc()).all()
        return blogs
        
    except Exception as e:
        logger.error(f"❌ Get blogs error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch blogs"
        )

@app.get("/api/blogs/{blog_id}", response_model=BlogResponse)
def get_blog(blog_id: int, db: Session = Depends(get_db)):
    try:
        blog = db.query(Blog).filter(Blog.id == blog_id).first()
        if not blog:
            raise HTTPException(status_code=404, detail="Blog not found")
        return blog
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get blog error: {str(e)}\n{traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail="Failed to fetch blog"
        )

@app.put("/api/blogs/{blog_id}", response_model=BlogResponse)
def update_blog(
    blog_id: int,
    blog_data: BlogUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"✏️ Updating blog {blog_id} by user {current_user.id}")
        
        blog = db.query(Blog).filter(Blog.id == blog_id).first()
        if not blog:
            raise HTTPException(status_code=404, detail="Blog not found")
        
        if blog.author_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to update this blog")
        
        if blog_data.title is not None:
            blog.title = blog_data.title
        if blog_data.content is not None:
            blog.content = blog_data.content
        if blog_data.status is not None:
            blog.status = blog_data.status
        if blog_data.category_id is not None:
            category = db.query(Category).filter(Category.id == blog_data.category_id).first()
            if not category:
                raise HTTPException(status_code=404, detail="Category not found")
            blog.category_id = blog_data.category_id
        
        db.commit()
        db.refresh(blog)
        logger.info(f"✅ Blog updated: {blog.title}")
        return blog
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Update blog error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update blog. Please try again."
        )

@app.delete("/api/blogs/{blog_id}")
def delete_blog(
    blog_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        logger.info(f"🗑️ Deleting blog {blog_id} by user {current_user.id}")
        
        blog = db.query(Blog).filter(Blog.id == blog_id).first()
        if not blog:
            raise HTTPException(status_code=404, detail="Blog not found")
        
        if blog.author_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this blog")
        
        db.delete(blog)
        db.commit()
        logger.info(f"✅ Blog deleted: {blog.title}")
        return {"message": "Blog deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Delete blog error: {str(e)}\n{traceback.format_exc()}")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to delete blog. Please try again."
        )

# ==================== GLOBAL EXCEPTION HANDLER ====================

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"❌ Unhandled exception: {str(exc)}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again later."}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)