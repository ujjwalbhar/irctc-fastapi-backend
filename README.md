# RailConnect - Railway Booking Backend

RailConnect is a backend API built with FastAPI, SQLModel, and SQLite for booking train tickets and managing railway data.

## Features
- **User Accounts**: Register, login, profile check, logout (with server-side JWT revocation using a `revoked_tokens` table), and forgot/reset password with single-use expiring tokens.
- **Admin Panel**: Add stations, add/update trains with timings and fares, and deactivate trains. Protected by admin role checks.
- **Train Search**: Search trains by starting station, destination, and journey date.
- **Ticket Booking**: Book seats, generate a unique 10-digit PNR, view booking history, and cancel tickets. Uses database transactions and locking to update seat counts accurately and prevent double booking.

## Tech Stack
- Python 3.11+
- FastAPI & Uvicorn
- SQLModel & SQLite
- Pydantic & pydantic-settings
- python-jose (JWT) & bcrypt
- Pytest & HTTPX

## Installation & Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/ujjwalbhar/railconnect.git
   cd railconnect
   ```

2. Create a `.env` file from `.env.example`:
   ```bash
   cp .env.example .env
   ```

3. Install required packages:
   ```bash
   pip install -r requirements.txt
   ```

4. (Optional) Load sample railway data:
   ```bash
   python seed_data.py
   ```

## How to Run

Start the development server:
```bash
uvicorn app.main:app --reload
```
Open `http://127.0.0.1:8000/docs` in your browser to test the APIs.

Run the automated tests:
```bash
pytest -v
```

## Main API Endpoints

- `POST /auth/register` - Create a new user or admin account
- `POST /auth/login` - Login and get a JWT access token
- `POST /auth/logout` - Revoke the current JWT token
- `GET /auth/me` - View logged-in user profile
- `POST /auth/forgot-password` - Request a password reset token
- `POST /auth/reset-password` - Reset password using a valid token
- `POST /trains/stations` - Add a railway station (Admin)
- `GET /trains/stations` - View all stations
- `POST /trains/` - Add a new train with timings, fare, and seats (Admin)
- `GET /trains/` - Search trains by source, destination, and journey date
- `PUT /trains/{train_id}` - Update train details or seats (Admin)
- `PATCH /trains/{train_id}/deactivate` - Deactivate a train (Admin)
- `POST /bookings/` - Book train tickets and generate PNR
- `GET /bookings/my` - View current user's bookings
- `GET /bookings/pnr/{pnr}` - Check booking details by PNR
- `POST /bookings/{booking_id}/cancel` - Cancel a ticket and restore seats

## Screenshots

### 1. Signup and Login
![Signup and Login](screenshots/1_signup_and_login.png)

### 2. Failed Login / Unauthorized Access
![Unauthorized Access](screenshots/2_unauthorized_access.png)

### 3. Forgot Password and Reset Password
![Forgot and Reset Password](screenshots/3_forgot_and_reset_password.png)

### 4. Admin Adding a Train
![Admin Adding a Train](screenshots/4_admin_add_train.png)

### 5. Searching for a Train and Checking Seats
![Searching for a Train](screenshots/5_search_train_and_seats.png)

### 6. Booking a Ticket and Receiving a PNR
![Booking a Ticket](screenshots/6_book_ticket_pnr.png)

### 7. Viewing and Cancelling a Booking
![Cancelling a Booking](screenshots/7_cancel_booking.png)

### 8. Tests Running Successfully
![Tests Running Successfully](screenshots/8_tests_passing.png)
