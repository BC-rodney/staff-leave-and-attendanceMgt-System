from app import create_app
from app.models import LeaveBalance, User

app = create_app('development')

with app.app_context():
    emp = User.query.filter_by(email='employee@system.com').first()
    if emp:
        print(f"Employee: {emp.email}")
        for lb in LeaveBalance.query.filter_by(user_id=emp.id).all():
            print(f"  {lb.leave_type.name}: {lb.allocated_days} allocated, {lb.used_days} used, {lb.available_days} available")
    else:
        print("Employee not found!")
