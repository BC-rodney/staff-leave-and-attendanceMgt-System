import os
os.chdir("c:/Users/Rodney/Desktop/software project11")
os.environ.setdefault('FLASK_APP', 'run.py')
os.environ.setdefault('FLASK_ENV', 'development')

from app import create_app, db
from app.models import Role, Department, User, LeaveType, LeaveBalance, Holiday
from datetime import date

app = create_app('development')

with app.app_context():
    print("Dropping all tables...")
    db.drop_all()
    print("Creating all tables...")
    db.create_all()
    
    # Create Roles
    roles = [
        Role(name='Admin', description='System Administrator'),
        Role(name='HR', description='Human Resources'),
        Role(name='Manager', description='Department Manager'),
        Role(name='Employee', description='Regular Employee'),
    ]
    db.session.add_all(roles)
    
    # Create Departments
    departments = [
        Department(name='Administration', code='ADMIN', description='Administrative Department'),
        Department(name='Teaching', code='TEACH', description='Teaching Staff'),
        Department(name='Finance', code='FIN', description='Finance Department'),
        Department(name='IT', code='IT', description='Information Technology'),
    ]
    db.session.add_all(departments)
    
    # Create Leave Types
    leave_types = [
        LeaveType(name='Annual Leave', description='Annual vacation leave', max_days_per_year=20, requires_proof=False, carry_forward=True),
        LeaveType(name='Sick Leave', description='Medical sick leave', max_days_per_year=10, requires_proof=True, proof_days_threshold=3),
        LeaveType(name='Casual Leave', description='Casual personal leave', max_days_per_year=5, requires_proof=False),
        LeaveType(name='Study Leave', description='Educational study leave', max_days_per_year=10, requires_proof=True, proof_days_threshold=1),
    ]
    db.session.add_all(leave_types)
    db.session.commit()
    
    current_year = date.today().year  # This will be 2026
    
    # Create Admin
    admin = User(employee_number='EMP001', first_name='System', last_name='Administrator', email='admin@system.com', role_id=1, department_id=1)
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
    
    # Create balances for admin for current year
    for lt in LeaveType.query.all():
        balance = LeaveBalance(user_id=admin.id, leave_type_id=lt.id, year=current_year, allocated_days=lt.max_days_per_year)
        db.session.add(balance)
    
    # Create HR
    hr = User(employee_number='EMP002', first_name='HR', last_name='Manager', email='hr@system.com', role_id=2, department_id=1)
    hr.set_password('hr123')
    db.session.add(hr)
    db.session.commit()
    
    for lt in LeaveType.query.all():
        balance = LeaveBalance(user_id=hr.id, leave_type_id=lt.id, year=current_year, allocated_days=lt.max_days_per_year)
        db.session.add(balance)
    
    # Create Manager
    manager = User(employee_number='EMP003', first_name='Department', last_name='Manager', email='manager@system.com', role_id=3, department_id=2)
    manager.set_password('manager123')
    db.session.add(manager)
    db.session.commit()
    
    for lt in LeaveType.query.all():
        balance = LeaveBalance(user_id=manager.id, leave_type_id=lt.id, year=current_year, allocated_days=lt.max_days_per_year)
        db.session.add(balance)
    
    # Create Employee
    employee = User(employee_number='EMP004', first_name='John', last_name='Doe', email='employee@system.com', role_id=4, department_id=2)
    employee.set_password('employee123')
    db.session.add(employee)
    db.session.commit()
    
    for lt in LeaveType.query.all():
        balance = LeaveBalance(user_id=employee.id, leave_type_id=lt.id, year=current_year, allocated_days=lt.max_days_per_year)
        db.session.add(balance)
    
    db.session.commit()
    
    print(f"Database reinitialized successfully for year {current_year}!")
    print(f"Total Users: {User.query.count()}")
    print(f"Current Year: {current_year}")
    print(f"Leave Balances Created: {LeaveBalance.query.count()}")
