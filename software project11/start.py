import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models import Role, Department, User, LeaveType, LeaveBalance, Holiday
from datetime import date

# Initialize database
app = create_app('development')

with app.app_context():
    print("Creating database tables...")
    db.drop_all()
    db.create_all()
    
    # Create Roles
    roles = [
        Role(name='Admin', description='System Administrator'),
        Role(name='HR', description='Human Resources'),
        Role(name='Manager', description='Department Manager'),
        Role(name='Employee', description='Regular Employee'),
    ]
    db.session.add_all(roles)
    db.session.commit()
    
    # Create Departments
    departments = [
        Department(name='Administration', code='ADMIN'),
        Department(name='Teaching', code='TEACH'),
        Department(name='Finance', code='FIN'),
        Department(name='IT', code='IT'),
    ]
    db.session.add_all(departments)
    db.session.commit()
    
    # Create Leave Types
    leave_types = [
        LeaveType(name='Annual Leave', description='Vacation leave', max_days_per_year=20, carry_forward=True),
        LeaveType(name='Sick Leave', description='Medical leave', max_days_per_year=10, requires_proof=True, proof_days_threshold=3),
        LeaveType(name='Casual Leave', description='Personal leave', max_days_per_year=5),
        LeaveType(name='Study Leave', description='Educational leave', max_days_per_year=10),
    ]
    db.session.add_all(leave_types)
    db.session.commit()
    
    # Create Holidays
    holidays = [
        Holiday(name="New Year", date=date(2026, 1, 1)),
        Holiday(name="Labour Day", date=date(2026, 5, 1)),
        Holiday(name="Independence Day", date=date(2026, 10, 9)),
        Holiday(name="Christmas", date=date(2026, 12, 25)),
    ]
    db.session.add_all(holidays)
    db.session.commit()
    
    year = date.today().year
    
    # Create Admin
    admin = User(employee_number='EMP001', first_name='System', last_name='Admin', email='admin@system.com', role_id=1, department_id=1)
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
    
    for lt in leave_types:
        db.session.add(LeaveBalance(user_id=admin.id, leave_type_id=lt.id, year=year, allocated_days=lt.max_days_per_year))
    
    # Create Employee
    emp = User(employee_number='EMP002', first_name='John', last_name='Doe', email='employee@system.com', role_id=4, department_id=2)
    emp.set_password('employee123')
    db.session.add(emp)
    db.session.commit()
    
    for lt in leave_types:
        db.session.add(LeaveBalance(user_id=emp.id, leave_type_id=lt.id, year=year, allocated_days=lt.max_days_per_year))
    
    db.session.commit()
    
    print("Database initialized successfully!")
    print("Demo accounts ready:")
    print("  admin@system.com / admin123")
    print("  employee@system.com / employee123")
