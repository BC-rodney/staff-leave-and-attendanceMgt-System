from datetime import datetime, date, time, timedelta
from app import db
from app.models import LeaveBalance, LeaveApplication, Holiday
import calendar


class LeaveService:
    """Service class for leave-related business logic."""
    
    @staticmethod
    def calculate_leave_days(start_date, end_date):
        """Calculate working days between start and end date (excluding weekends and holidays)."""
        if start_date > end_date:
            return 0
        
        total_days = 0
        current_date = start_date
        
        while current_date <= end_date:
            if current_date.weekday() < 5:
                if not LeaveService.is_holiday(current_date):
                    total_days += 1
            current_date += timedelta(days=1)
        
        return total_days
    
    @staticmethod
    def is_holiday(check_date):
        """Check if a given date is a holiday."""
        holiday = Holiday.query.filter(
            ((Holiday.date == check_date) | 
             (db.and_(Holiday.is_recurring == True, 
                      db.extract('month', Holiday.date) == check_date.month,
                      db.extract('day', Holiday.date) == check_date.day)))
        ).first()
        return holiday is not None
    
    @staticmethod
    def check_leave_balance(user_id, leave_type_id, requested_days, year=None):
        """Check if user has sufficient leave balance."""
        if year is None:
            year = date.today().year
        
        balance = LeaveBalance.query.filter_by(
            user_id=user_id,
            leave_type_id=leave_type_id,
            year=year
        ).first()
        
        if not balance:
            return False, "No leave balance found for this leave type."
        
        available = balance.available_days
        if available < requested_days:
            return False, f"Insufficient balance. Available: {available} days, Requested: {requested_days} days."
        
        return True, "Sufficient balance."
    
    @staticmethod
    def update_leave_balance(leave_application_id, approved=True):
        """Update leave balance when leave is approved or rejected."""
        application = LeaveApplication.query.get(leave_application_id)
        if not application:
            return False, "Leave application not found."
        
        balance = LeaveBalance.query.get(application.balance_id)
        if not balance:
            return False, "Leave balance not found."
        
        if approved:
            balance.used_days += application.total_days
            db.session.commit()
            return True, "Leave balance updated."
        else:
            return True, "Leave balance unchanged (rejected)."
    
    @staticmethod
    def check_policy_compliance(user, application):
        """Check if leave application complies with business rules."""
        start_date = application.start_date
        leave_type = application.leave_type
        today = date.today()
        days_in_advance = (start_date - today).days
        
        if days_in_advance < 2 and leave_type.name != 'Emergency':
            return False, "Leave must be applied at least 2 days in advance."
        
        if leave_type.requires_proof and application.total_days > leave_type.proof_days_threshold:
            if not application.supporting_document:
                return False, f"Sick leave above {leave_type.proof_days_threshold} days requires medical proof."
        
        is_valid, message = LeaveService.check_leave_balance(
            user.id, application.leave_type_id, application.total_days
        )
        if not is_valid:
            return False, message
        
        if start_date < today:
            return False, "Cannot apply for leave on past dates."
        
        return True, "Policy compliance check passed."
    
    @staticmethod
    def get_leave_statistics(user_id, year=None):
        """Get leave statistics for a user."""
        if year is None:
            year = date.today().year
        
        applications = LeaveApplication.query.filter(
            LeaveApplication.user_id == user_id,
            db.extract('year', LeaveApplication.start_date) == year
        ).all()
        
        stats = {
            'total_applied': len(applications),
            'pending': 0,
            'approved': 0,
            'rejected': 0,
            'cancelled': 0,
            'total_days_applied': 0,
            'total_days_approved': 0
        }
        
        for app in applications:
            stats['total_days_applied'] += app.total_days
            if app.status == 'Pending':
                stats['pending'] += 1
            elif app.status == 'Approved':
                stats['approved'] += 1
                stats['total_days_approved'] += app.total_days
            elif app.status == 'Rejected':
                stats['rejected'] += 1
            elif app.status == 'Cancelled':
                stats['cancelled'] += 1
        
        return stats


class AttendanceService:
    """Service class for attendance-related business logic."""
    
    @staticmethod
    def check_late_status(check_in_time, office_start_time='08:00'):
        """Check if check-in time is late."""
        check_in = datetime.strptime(check_in_time, '%H:%M').time()
        start = datetime.strptime(office_start_time, '%H:%M').time()
        
        if check_in > start:
            late_delta = datetime.combine(date.today(), check_in) - datetime.combine(date.today(), start)
            late_minutes = int(late_delta.total_seconds() / 60)
            return True, late_minutes
        return False, 0
    
    @staticmethod
    def calculate_late_penalties(user_id, month=None, year=None):
        """Calculate late arrivals that may deduct leave."""
        if year is None:
            year = date.today().year
        if month is None:
            month = date.today().month
        
        from app.models import Attendance
        
        late_arrivals = Attendance.query.filter(
            Attendance.user_id == user_id,
            db.extract('year', Attendance.date) == year,
            db.extract('month', Attendance.date) == month,
            Attendance.status == Attendance.STATUS_LATE
        ).all()
        
        penalty_days = 0
        if len(late_arrivals) > 3:
            penalty_days = (len(late_arrivals) - 3) * 0.5
        
        return {
            'total_late': len(late_arrivals),
            'penalty_days': penalty_days,
            'late_arrivals': late_arrivals
        }
    
    @staticmethod
    def get_attendance_summary(user_id, month=None, year=None):
        """Get attendance summary for a user."""
        if year is None:
            year = date.today().year
        if month is None:
            month = date.today().month
        
        from app.models import Attendance
        
        records = Attendance.query.filter(
            Attendance.user_id == user_id,
            db.extract('year', Attendance.date) == year,
            db.extract('month', Attendance.date) == month
        ).all()
        
        summary = {
            'present': 0,
            'late': 0,
            'absent': 0,
            'on_leave': 0,
            'total': len(records)
        }
        
        for record in records:
            if record.status == Attendance.STATUS_PRESENT:
                summary['present'] += 1
            elif record.status == Attendance.STATUS_LATE:
                summary['late'] += 1
            elif record.status == Attendance.STATUS_ABSENT:
                summary['absent'] += 1
            elif record.status == Attendance.STATUS_ON_LEAVE:
                summary['on_leave'] += 1
        
        return summary


class ReportService:
    """Service class for generating reports."""
    
    @staticmethod
    def generate_leave_report(department_id=None, start_date=None, end_date=None):
        """Generate leave report."""
        from app.models import LeaveApplication, User
        
        query = LeaveApplication.query
        
        if department_id:
            query = query.join(User).filter(User.department_id == department_id)
        
        if start_date:
            query = query.filter(LeaveApplication.start_date >= start_date)
        
        if end_date:
            query = query.filter(LeaveApplication.end_date <= end_date)
        
        return query.all()
    
    @staticmethod
    def generate_attendance_report(department_id=None, month=None, year=None):
        """Generate attendance report."""
        from app.models import Attendance, User
        
        query = Attendance.query
        
        if department_id:
            query = query.join(User).filter(User.department_id == department_id)
        
        if year:
            query = query.filter(db.extract('year', Attendance.date) == year)
        
        if month:
            query = query.filter(db.extract('month', Attendance.date) == month)
        
        return query.all()


class AuditService:
    """Service class for audit logging."""
    
    @staticmethod
    def log_action(user_id, action, entity_type=None, entity_id=None, 
                  old_values=None, new_values=None, ip_address=None):
        """Log an action to the audit log."""
        from app.models import AuditLog
        import json
        
        log = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=json.dumps(old_values) if old_values else None,
            new_values=json.dumps(new_values) if new_values else None,
            ip_address=ip_address
        )
        db.session.add(log)
        db.session.commit()
        return log
