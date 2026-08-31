# Course Registration System

A modern Flask-based course registration system with SQLite database, featuring role-based authentication, interactive UI, and comprehensive course management.

## Features
- **Authentication**: Student signup/login with secure password hashing
- **Role-based Access**: Separate interfaces for students and administrators
- **Course Management**: View, register, and drop courses with real-time feedback
- **Admin Dashboard**: Add, edit, delete courses and view student enrollments
- **Interactive UI**: Bootstrap-styled interface with progress indicators and confirmations
- **Database Management**: Automated setup with sample data

## Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Start the application (creates database automatically)
python app.py
```

## Default Credentials

**Admin Account:**
- Username: `admin`
- Password: `admin123`

## Usage

### For Students:
1. Create account or login with existing credentials
2. View available courses on dashboard
3. Click "Register" to enroll in courses
4. Click "Drop" to remove courses (with confirmation)

### For Administrators:
1. Login with admin credentials
2. Add new courses with course code, name, and credits
3. Edit existing course information
4. View student enrollments per course
5. Delete courses (removes all enrollments)

## Technologies Used
- **Backend**: Flask, SQLAlchemy, Werkzeug
- **Frontend**: Bootstrap 5, JavaScript, Bootstrap Icons
- **Database**: SQLite
- **Security**: Password hashing, session management