# Assignment Submission System - Part 1

## What I Built

This is the first part of my assignment submission system. I set up the database and authentication using FastAPI and PostgreSQL.

## How to Run

1. Install packages:
```bash
pip install -r requirements.txt
```

2. Make a `.env` file:
```
DATABASE_URL=postgresql://user:password@localhost/assignment_db
JWT_SECRET=some-secret-key
ADMIN_CODE=teacher123
```

3. Create the database:
```bash
createdb assignment_db
```

4. Run migrations:
```bash
alembic revision --autogenerate -m "Initial tables"
alembic upgrade head
```

5. Start the server:
```bash
uvicorn main:app --reload
```

Go to `http://localhost:8000/docs` to see the API.

## What Works

### Authentication
- Register (student or teacher)
- Login (get access token and refresh token)
- Refresh token when access token expires
- Logout

### Database
- Users table with roles
- Assignments table
- Comments table
- Refresh tokens table

## Testing It

### Register a student:
```bash
POST http://localhost:8000/students/register
{
  "name": "John Doe",
  "email": "john@test.com",
  "password": "password123"
}
```

### Login:
```bash
POST http://localhost:8000/auth/login
{
  "email": "john@test.com",
  "password": "password123"
}
```

You'll get back an access_token and refresh_token. Use the access_token in the Authorization header for other requests.

## Files

- `main.py` - main app
- `database.py` - database setup
- `models.py` - database tables
- `schemas.py` - data validation
- `auth_utils.py` - JWT functions
- `routers/` - API endpoints

## Notes

- Access tokens expire in 30 minutes
- Refresh tokens expire in 30 days
- Passwords are hashed with bcrypt
- Teachers need an admin code to register