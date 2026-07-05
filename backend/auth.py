from datetime import datetime, timedelta
import random
import smtplib
from email.mime.text import MIMEText
from jose import JWTError, jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import bcrypt
from models import User, OTP
from database import get_db
from config import settings

# Password hashing using bcrypt directly
def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    plain_bytes = plain_password.encode('utf-8')
    hashed_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(plain_bytes, hashed_bytes)

security = HTTPBearer()

def create_token(data: dict):
    """Create JWT token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), 
                     db: Session = Depends(get_db)):
    """Get current user from JWT token"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

def generate_otp():
    """Generate 6-digit OTP"""
    return ''.join(random.choices('0123456789', k=6))

def send_email(to_email: str, otp: str):
    """Send OTP via email"""
    try:
        msg = MIMEText(f"Your OTP is: {otp}\nIt expires in 10 minutes.")
        msg['Subject'] = "Your OTP Code"
        msg['From'] = settings.SMTP_USER
        msg['To'] = to_email
        
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"✅ Email sent to {to_email}")
        return True
    except Exception as e:
        print(f"❌ Email failed: {e}")
        return False

def create_and_send_otp(db: Session, email: str):
    """Create OTP and send via email"""
    # Delete old OTPs
    db.query(OTP).filter(OTP.email == email).delete()
    
    # Create new OTP
    otp = generate_otp()
    expires_at = datetime.utcnow() + timedelta(minutes=10)
    db_otp = OTP(email=email, otp_code=otp, expires_at=expires_at)
    db.add(db_otp)
    db.commit()
    
    # Send email
    send_email(email, otp)
    return otp