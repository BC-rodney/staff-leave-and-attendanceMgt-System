from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User, LeaveApplication, Attendance, LeaveBalance, LeaveType
from app.services import LeaveService, AttendanceService
from datetime import datetime, date

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard route."""
    today = date.today()
    user_id = current_user.id
    
    # Get pending leave applications for current user
    pending_leaves = LeaveApplication.query.filter_by(
        user_id=user_id,
        status=LeaveApplication.STATUS_PENDING
    ).order_by(LeaveApplication.created_at.desc()).limit(5).all()
    
    # Get leave balances (for current year, fallback to any year)
    leave_balances = LeaveBalance.query.filter_by(
        user_id=user_id, 
        year=today.year
    ).all()
    
    # If no balances for current year, get all for user
    if not leave_balances:
        leave_balances = LeaveBalance.query.filter_by(user_id=user_id).order_by(LeaveBalance.year.desc()).all()
    
    # Get today's attendance
    today_attendance = Attendance.query.filter_by(
        user_id=user_id,
        date=today
    ).first()
    
    # Get leave statistics
    leave_stats = LeaveService.get_leave_statistics(user_id)
    
    # Get attendance summary
    attendance_summary = AttendanceService.get_attendance_summary(user_id)
    
    # For managers and HR - get pending approvals
    pending_approvals = []
    if current_user.is_manager():
        pending_approvals = LeaveApplication.query.filter(
            LeaveApplication.status == LeaveApplication.STATUS_PENDING
        ).order_by(LeaveApplication.created_at.desc()).limit(5).all()
    
    return render_template('main/dashboard.html',
                        pending_leaves=pending_leaves,
                        leave_balances=leave_balances,
                        today_attendance=today_attendance,
                        leave_stats=leave_stats,
                        attendance_summary=attendance_summary,
                        pending_approvals=pending_approvals,
                        current_date=today)


@main_bp.route('/home')
def home():
    """Home page route."""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return render_template('main/home.html')


@main_bp.route('/calendar')
@login_required
def calendar_view():
    """Calendar view route."""
    year = request.args.get('year', type=int, default=date.today().year)
    month = request.args.get('month', type=int, default=date.today().month)
    
    # Get holidays for the month
    from app.models import Holiday
    holidays = Holiday.query.filter(
        db.extract('year', Holiday.date) == year,
        db.extract('month', Holiday.date) == month
    ).all()
    
    # Get leave applications for the month
    leaves = LeaveApplication.query.filter(
        db.extract('year', LeaveApplication.start_date) == year,
        db.extract('month', LeaveApplication.start_date) == month,
        LeaveApplication.status == LeaveApplication.STATUS_APPROVED
    ).all()
    
    return render_template('main/calendar.html',
                        year=year,
                        month=month,
                        holidays=holidays,
                        leaves=leaves)


@main_bp.route('/notifications')
@login_required
def notifications():
    """Notifications view route."""
    # In a full implementation, this would show user notifications
    return render_template('main/notifications.html')


@main_bp.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Settings route."""
    if request.method == 'POST':
        # Save settings (would be implemented with user preferences)
        flash('Settings saved successfully!', 'success')
        return redirect(url_for('main.settings'))
    
    return render_template('main/settings.html')


@main_bp.errorhandler(404)
def not_found_error(error):
    """404 error handler."""
    return render_template('errors/404.html'), 404


@main_bp.errorhandler(500)
def internal_error(error):
    """500 error handler."""
    db.session.rollback()
    return render_template('errors/500.html'), 500
