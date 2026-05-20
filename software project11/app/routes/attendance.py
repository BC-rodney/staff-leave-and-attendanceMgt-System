from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import Attendance, LeaveApplication
from app.services import AttendanceService, AuditService
from datetime import datetime, date, time

attendance_bp = Blueprint('attendance', __name__)


@attendance_bp.route('/attendance/check-in', methods=['POST'])
@login_required
def check_in():
    """Check in route."""
    today = date.today()
    
    # Check if already checked in today
    existing = Attendance.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if existing:
        if existing.check_in:
            flash('You have already checked in today.', 'warning')
            return redirect(url_for('main.dashboard'))
    
    # Get current time
    check_in_time = datetime.now().time()
    
    # Check late status
    is_late, late_minutes = AttendanceService.check_late_status(
        check_in_time.strftime('%H:%M'), 
        '08:00'  # Office start time
    )
    
    # Determine status
    if is_late:
        status = Attendance.STATUS_LATE
    else:
        status = Attendance.STATUS_PRESENT
    
    # Check if on leave today
    on_leave = LeaveApplication.query.filter(
        LeaveApplication.user_id == current_user.id,
        LeaveApplication.status == LeaveApplication.STATUS_APPROVED,
        LeaveApplication.start_date <= today,
        LeaveApplication.end_date >= today
    ).first()
    
    if on_leave:
        status = Attendance.STATUS_ON_LEAVE
    
    # Create or update attendance record
    if existing:
        existing.check_in = check_in_time
        existing.status = status
        existing.late_minutes = late_minutes
    else:
        attendance = Attendance(
            user_id=current_user.id,
            date=today,
            check_in=check_in_time,
            status=status,
            late_minutes=late_minutes
        )
        db.session.add(attendance)
    
    # Audit log
    AuditService.log_action(
        user_id=current_user.id,
        action='Check In',
        entity_type='Attendance',
        entity_id=existing.id if existing else None,
        new_values={'check_in': str(check_in_time), 'status': status, 'late_minutes': late_minutes}
    )
    
    db.session.commit()
    
    if is_late:
        flash(f'Checked in at {check_in_time.strftime("%H:%M")}. You are {late_minutes} minutes late.', 'warning')
    else:
        flash(f'Checked in successfully at {check_in_time.strftime("%H:%M")}!', 'success')
    
    return redirect(url_for('main.dashboard'))


@attendance_bp.route('/attendance/check-out', methods=['POST'])
@login_required
def check_out():
    """Check out route."""
    today = date.today()
    
    # Get today's attendance
    attendance = Attendance.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not attendance or not attendance.check_in:
        flash('You must check in before checking out.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    if attendance.check_out:
        flash('You have already checked out today.', 'warning')
        return redirect(url_for('main.dashboard'))
    
    # Get current time
    check_out_time = datetime.now().time()
    attendance.check_out = check_out_time
    
    # Audit log
    AuditService.log_action(
        user_id=current_user.id,
        action='Check Out',
        entity_type='Attendance',
        entity_id=attendance.id,
        new_values={'check_out': str(check_out_time)}
    )
    
    db.session.commit()
    
    flash(f'Checked out successfully at {check_out_time.strftime("%H:%M")}!', 'success')
    return redirect(url_for('main.dashboard'))


@attendance_bp.route('/attendance/my-attendance')
@login_required
def my_attendance():
    """View my attendance records."""
    month = request.args.get('month', type=int, default=date.today().month)
    year = request.args.get('year', type=int, default=date.today().year)
    
    records = Attendance.query.filter(
        Attendance.user_id == current_user.id,
        db.extract('year', Attendance.date) == year,
        db.extract('month', Attendance.date) == month
    ).order_by(Attendance.date.desc()).all()
    
    # Get summary
    summary = AttendanceService.get_attendance_summary(current_user.id, month, year)
    
    return render_template('attendance/my_attendance.html',
                          records=records,
                          summary=summary,
                          month=month,
                          year=year)


@attendance_bp.route('/attendance/view/<int:attendance_id>')
@login_required
def view_attendance(attendance_id):
    """View attendance details."""
    attendance = Attendance.query.get_or_404(attendance_id)
    
    # Check ownership or manager
    if attendance.user_id != current_user.id and not current_user.is_manager():
        flash('You do not have permission to view this record.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    return render_template('attendance/view_attendance.html', attendance=attendance)


@attendance_bp.route('/attendance/team-attendance')
@login_required
def team_attendance():
    """View team attendance (for managers)."""
    if not current_user.is_manager():
        flash('You do not have permission to view this page.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    selected_date = request.args.get('date')
    if selected_date:
        selected_date = datetime.strptime(selected_date, '%Y-%m-%d').date()
    else:
        selected_date = date.today()
    
    # Get all users in department (or all for HR/Admin)
    from app.models import User
    if current_user.is_hr():
        users = User.query.filter_by(is_active=True).all()
    elif current_user.department_id:
        users = User.query.filter_by(
            department_id=current_user.department_id,
            is_active=True
        ).all()
    else:
        users = []
    
    # Get attendance for selected date
    attendance_records = {}
    for user in users:
        record = Attendance.query.filter_by(
            user_id=user.id,
            date=selected_date
        ).first()
        attendance_records[user.id] = record
    
    return render_template('attendance/team_attendance.html',
                          users=users,
                          attendance_records=attendance_records,
                          selected_date=selected_date)


@attendance_bp.route('/attendance/manual-add', methods=['GET', 'POST'])
@login_required
def manual_add():
    """Manually add attendance record (for HR/Admin)."""
    if not current_user.is_hr():
        flash('You do not have permission to access this page.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        user_id = request.form.get('user_id', type=int)
        date_str = request.form.get('date')
        check_in_str = request.form.get('check_in')
        check_out_str = request.form.get('check_out')
        status = request.form.get('status')
        notes = request.form.get('notes')
        
        # Parse date
        try:
            record_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format.', 'danger')
            return redirect(url_for('attendance.manual_add'))
        
        # Parse times if provided
        check_in = None
        check_out = None
        if check_in_str:
            try:
                check_in = datetime.strptime(check_in_str, '%H:%M').time()
            except ValueError:
                pass
        if check_out_str:
            try:
                check_out = datetime.strptime(check_out_str, '%H:%M').time()
            except ValueError:
                pass
        
        # Check if record exists
        existing = Attendance.query.filter_by(
            user_id=user_id,
            date=record_date
        ).first()
        
        if existing:
            existing.check_in = check_in
            existing.check_out = check_out
            existing.status = status
            existing.notes = notes
        else:
            attendance = Attendance(
                user_id=user_id,
                date=record_date,
                check_in=check_in,
                check_out=check_out,
                status=status,
                notes=notes
            )
            db.session.add(attendance)
        
        # Audit log
        AuditService.log_action(
            user_id=current_user.id,
            action='Manual Add Attendance',
            entity_type='Attendance',
            entity_id=existing.id if existing else None,
            new_values={'user_id': user_id, 'date': str(record_date), 'status': status}
        )
        
        db.session.commit()
        
        flash('Attendance record added successfully!', 'success')
        return redirect(url_for('attendance.team_attendance'))
    
    users = User.query.filter_by(is_active=True).order_by(User.first_name).all()
    return render_template('attendance/manual_add.html', users=users)
