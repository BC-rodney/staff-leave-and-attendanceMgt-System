"""Test login functionality."""
import os
os.environ['FLASK_ENV'] = 'development'

from app import create_app, db
from app.models import User, Role, LeaveBalance, LeaveType
from datetime import date

app = create_app('development')

with app.app_context():
    # Check database
    users = User.query.all()
    print(f"Total users: {len(users)}")
    
    for u in users:
        print(f"  - {u.email} (role_id={u.role_id})")
        
        # Test password
        if u.email == 'admin@system.com':
            print(f"    Password check: {u.check_password('admin123')}")
        elif u.email == 'employee@system.com':
            print(f"    Password check: {u.check_password('employee123')}")
    
    # Check roles
    roles = Role.query.all()
    print(f"\nRoles: {[(r.name, r.id) for r in roles]}")
    
    # Check leave balances
    balances = LeaveBalance.query.filter_by(user_id=1).all()
    print(f"\nAdmin leave balances: {len(balances)}")
    for b in balances[:3]:
        print(f"  - {b.leave_type_id}: {b.available_days} days")
