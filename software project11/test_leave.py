"""
Test Leave Application - Debug Script
"""
from app import create_app, db
from app.models import User, LeaveApplication, LeaveBalance, LeaveType
from datetime import date, timedelta

app = create_app('development')

with app.app_context():
    # Get test user
    user = User.query.filter_by(email='employee@system.com').first()
    if not user:
        print("ERROR: Employee user not found!")
    else:
        print(f"User: {user.email} ({user.full_name})")
        
        # Get leave type
        leave_type = LeaveType.query.filter_by(name='Annual Leave').first()
        if not leave_type:
            print("ERROR: Annual Leave type not found!")
        else:
            print(f"Leave Type: {leave_type.name}")
            
            # Get balance
            balance = LeaveBalance.query.filter_by(
                user_id=user.id,
                leave_type_id=leave_type.id,
                year=date.today().year
            ).first()
            
            if balance:
                print(f"Balance: {balance.available_days} days available")
            else:
                print("ERROR: No balance found, creating one...")
                balance = LeaveBalance(
                    user_id=user.id,
                    leave_type_id=leave_type.id,
                    year=date.today().year,
                    allocated_days=20
                )
                db.session.add(balance)
                db.session.commit()
                print(f"Created balance: {balance.available_days} days")
            
            # Try to create a leave application
            start_date = date.today() + timedelta(days=5)
            end_date = date.today() + timedelta(days=7)
            
            # Calculate days (excluding weekends)
            total_days = 0
            current = start_date
            while current <= end_date:
                if current.weekday() < 5:  # Mon-Fri
                    total_days += 1
                current += timedelta(days=1)
            
            print(f"\nTesting leave application:")
            print(f"  Start: {start_date}")
            print(f"  End: {end_date}")
            print(f"  Total days: {total_days}")
            print(f"  Balance check: {balance.available_days} >= {total_days}")
            
            if balance.available_days >= total_days:
                # Create application
                app_obj = LeaveApplication(
                    user_id=user.id,
                    leave_type_id=leave_type.id,
                    balance_id=balance.id,
                    start_date=start_date,
                    end_date=end_date,
                    total_days=total_days,
                    reason="Test leave application",
                    status="Pending"
                )
                db.session.add(app_obj)
                db.session.commit()
                
                print(f"\nSUCCESS: Leave application created!")
                print(f"  Application ID: {app_obj.id}")
                print(f"  Status: {app_obj.status}")
            else:
                print(f"\nERROR: Insufficient balance!")
        
        # Check all applications
        print(f"\n--- All Leave Applications ---")
        apps = LeaveApplication.query.all()
        for a in apps:
            print(f"ID: {a.id}, User: {a.user.email}, Type: {a.leave_type.name}, Days: {a.total_days}, Status: {a.status}")
