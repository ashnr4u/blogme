# Blog App with Authentication

A full-stack blog application built with **FastAPI** and **Streamlit** featuring JWT authentication, email verification using OTP, and CRUD operations for blogs and categories.

## Video Demo

https://drive.google.com/file/d/1m9r9pBZ4LR5EJOTfqDCPGckJD3l0SULw/view?usp=sharing

---

## Features

- User Signup & Login
- Email Verification using OTP
- JWT Authentication
- Password Hashing with bcrypt
- Protected API Routes
- CRUD Operations for Blogs
- CRUD Operations for Categories

---

## Tech Stack

### Backend

- FastAPI
- SQLAlchemy
- SQLite
- Pydantic
- JWT Authentication
- bcrypt
- Gmail SMTP

### Frontend

- Streamlit

---

## Project Structure

```text
project/
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── models.py
│   ├── database.py
│   ├── config.py
│   └── requirements.txt
├── frontend/
│   ├── app.py
│   ├── auth_pages.py
│   ├── dashboard_pages.py
│   └── utils/ api.py
└── .env
```

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Backend Setup

```bash
cd backend

python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file:

```env
SMTP_USER=your_email@gmail.com
SMTP_PASSWORD=your_app_password
SECRET_KEY=your_secret_key
```

Run the backend:

```bash
python main.py
```

---

### 3. Frontend Setup

```bash
cd frontend

pip install streamlit requests

streamlit run app.py
```

---

## API Endpoints

### Authentication

- Signup
- Verify OTP
- Login
- Get Current User
- Resend OTP

### Categories

- Create Category
- Get Categories
- Update Category
- Delete Category

### Blogs

- Create Blog
- Get Blogs
- Update Blog
- Delete Blog

---

## License

This project is licensed under the **MIT License**.