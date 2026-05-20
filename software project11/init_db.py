"""
Database initialization script for SLAMS.
Creates tables and loads initial data.
"""
import os
import sys
from datetime import date, datetime

# Add app to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import Role, Department, User, LeaveType, LeaveBalance, Holiday


def init_database():
    """Initialize database with tables and sample data."""
    app = create_app('development')
    
    with app.app_context():
        # Drop all tables and recreate
        print("Creating database tables...")
        db.drop_all()
        db.create_all()
        
        # Create Roles
        print("Creating roles...")
        roles = [
            Role(name='Admin', description='System Administrator'),
            Role(name='HR', description='Human Resources'),
            Role(name='Manager', description='Department Manager'),
            Role(name='Employee', description='Regular Employee'),
        ]
        db.session.add_all(roles)
        
        # Create Departments
        print("Creating departments...")
        departments = [
            Department(name='Administration', code='ADMIN', description='Administrative Department'),
            Department(name='Teaching', code='TEACH', description='Teaching Staff'),
            Department(name='Finance', code='FIN', description='Finance Department'),
            Department(name='IT', code='IT', description='Information Technology'),
        ]
        db.session.add_all(departments)
        
        # Create Leave Types
        print("Creating leave types...")
        leave_types = [
            LeaveType(
                name='Annual Leave', 
                description='Annual vacation leave', 
                max_days_per_year=20,
                requires_proof=False,
                carry_forward=True
            ),
            LeaveType(
                name='Sick Leave', 
                description='Medical sick leave', 
                max_days_per_year=10,
                requires_proof=True,
                proof_days_threshold=3
            ),
            LeaveType(
                name='Casual Leave', 
                description='Casual personal leave', 
                max_days_per_year=5,
                requires_proof=False
            ),
            LeaveType(
                name='Study Leave', 
                description='Educational study leave', 
                max_days_per_year=10,
                requires_proof=True,
                proof_days_threshold=1
            ),
            LeaveType(
                name='Maternity Leave', 
                description='Maternity leave', 
                max_days_per_year=90,
                requires_proof=True,
                proof_days_threshold=1
            ),
            LeaveType(
                name='Paternity Leave', 
                description='Paternity leave', 
                max_days_per_year=7,
                requires_proof=True,
                proof_days_threshold=1
            ),
        ]
        db.session.add_all(leave_types)
        
        # Create Holidays
        print("Creating holidays...")
        holidays = [
            Holiday(name="New Year's Day", date=date(2024, 1, 1), is_recurring=True),
            Holiday(name="International Women's Day", date=date(2024, 3, 8), is_recurring=True),
            Holiday(name="Easter Monday", date=date(2024, 4, 1), is_recurring=False),
            Holiday(name="Good Friday", date=date(2024, 3, 29), is_recurring=False),
            Holiday(name="Labour Day", date=date(2024, 5, 1), is_recurring=True),
            Holiday(name="National Heroes Day", date=date(2024, 6, 3), is_recurring=True),
            Holiday(name="Independence Day", date=date(2024, 10, 9), is_recurring=True),
            Holiday(name="Christmas Day", date=date(2024, 12, 25), is_recurring=True),
            Holiday(name="Boxing Day", date=date(2024, 12, 26), is_recurring=True),
        ]
        db.session.add_all(holidays)
        
        db.session.commit()
        
        # Create Demo Users
        print("Creating demo users...")
        year = date.today().year
        
        # Admin User
        admin = User(
            employee_number='EMP001',
            first_name='System',
            last_name='Administrator',
            email='admin@system.com',
            role_id=1,  # Admin
            department_id=1
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        
        # Create leave balances for admin
        for lt in leave_types:
            balance = LeaveBalance(
                user_id=admin.id,
                leave_type_id=lt.id,
                year=year,
                allocated_days=lt.max_days_per_year
            )
            db.session.add(balance)
        
        # HR User
        hr = User(
            employee_number='EMP002',
            first_name='HR',
            last_name='Manager',
            email='hr@system.com',
            role_id=2,  # HR
            department_id=1
        )
        hr.set_password('hr123')
        db.session.add(hr)
        db.session.commit()
        
        for lt in leave_types:
            balance = LeaveBalance(
                user_id=hr.id,
                leave_type_id=lt.id,
                year=year,
                allocated_days=lt.max_days_per_year
            )
            db.session.add(balance)
        
        # Manager User
        manager = User(
            employee_number='EMP003',
            first_name='Department',
            last_name='Manager',
            email='manager@system.com',
            role_id=3,  # Manager
            department_id=2
        )
        manager.set_password('manager123')
        db.session.add(manager)
        db.session.commit()
        
        for lt in leave_types:
            balance = LeaveBalance(
                user_id=manager.id,
                leave_type_id=lt.id,
                year=year,
                allocated_days=lt.max_days_per_year
            )
            db.session.add(balance)
        
        # Employee User
        employee = User(
            employee_number='EMP004',
            first_name='John',
            last_name='Doe',
            email='employee@system.com',
            role_id=4,  # Employee
            department_id=2
        )
        employee.set_password('employee123')
        db.session.add(employee)
        db.session.commit()
        
        for lt in leave_types:
            balance = LeaveBalance(
                user_id=employee.id,
                leave_type_id=lt.id,
                year=year,
                allocated_days=lt.max_days_per_year
            )
            db.session.add(balance)
        
        db.session.commit()
        
        print("\n" + "="*50)
        print("Database initialized successfully!")
        print("="*50)
        print("\nDemo Accounts:")
        print("-" * 50)
        print("| Role       | Email              | Password |")
        print("-" * 50)
        print("| Admin      | admin@system.com  | admin123  |")
        print("| HR         | hr@system.com      | hr123    |")
        print("| Manager    | manager@system.com | manager123|")
        print("| Employee  | employee@system.com| employee123|")
        print("-" * 50)


if __name__ == '__main__':
    init_database()
