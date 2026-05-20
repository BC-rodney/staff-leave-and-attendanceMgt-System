# Staff Leave and Attendance Management System (SLAMS)

A web-based system for managing staff leave and attendance in schools, offices, and NGOs.

## Features

- **User Authentication**: Secure login with role-based access control
- **Leave Management**: Apply for leave, track balances, approval workflow
- **Attendance Tracking**: Check-in/check-out, late detection, attendance history
- **Reports**: Generate and export leave and attendance reports (PDF/Excel)
- **Admin Panel**: User management, leave types, departments, holidays

## Tech Stack

- **Backend**: Python 3.x with Flask
- **Database**: PostgreSQL (can use SQLite for development)
- **Frontend**: HTML5, Bootstrap 5, Font Awesome
- **Additional**: ReportLab (PDF), OpenPyXL (Excel)

## Installation

### 1. Clone the Repository
```bash
git clone https://github.com/BC-rodney/staff-leave-and-attendanceMgt-System.git
cd staff-leave-and-attendanceMgt-System
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
Copy `.env.example` to `.env` and update settings:
```bash
cp .env.example .env
```

Edit `.env`:
```
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgresql://user:password@localhost:5432/staff_leave_db
FLASK_ENV=development
```

### 5. Initialize Database
```bash
python init_db.py
```

### 6. Run the Application
```bash
python run.py
```

Access at: `http://localhost:5000`

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@system.com | admin123 |
| HR | hr@system.com | hr123 |
| Manager | manager@system.com | manager123 |
| Employee | employee@system.com | employee123 |

## Project Structure

```
staff_leave_mgt/
├── app/
│   ├── __init__.py       # App factory
│   ├── models.py         # Database models
│   ├── services.py      # Business logic
│   ├── routes/         # Route blueprints
│   │   ├── auth.py
│   │   ├── main.py
│   │   ├── leave.py
│   │   ├── attendance.py
│   │   ├── reports.py
│   │   └── admin.py
│   └── templates/       # HTML templates
├── config.py           # Configuration
├── run.py              # Application entry point
├── requirements.txt   # Dependencies
└── init_db.py         # Database initialization
```

## Business Rules Implemented

1. Leave must be applied at least 2 days in advance (except emergency)
2. Sick leave above 3 days requires medical proof
3. Annual leave cannot exceed available balance
4. Late arrival beyond 15 minutes is flagged
5. Managers cannot approve their own leave

## API Endpoints

### Authentication
- `POST /login` - User login
- `GET /logout` - User logout
- `POST /register` - User registration

### Leave
- `GET/POST /leave/apply` - Apply for leave
- `GET /leave/my-applications` - View leave applications
- `POST /leave/approve/<id>` - Approve/reject leave

### Attendance
- `POST /attendance/check-in` - Check in
- `POST /attendance/check-out` - Check out
- `GET /attendance/my-attendance` - View attendance

### Reports
- `GET /reports/leave` - Leave report
- `GET /reports/attendance` - Attendance report

## Export Features

- PDF Reports: Leave reports, Attendance reports
- Excel Reports: Leave and attendance data with formatting

## License

MIT License

## Authors

- Guma Rodney - 224-063011-29811
- Lule Huzaipha - 224-063011-29757
