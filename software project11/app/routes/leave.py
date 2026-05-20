from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import LeaveApplication, LeaveBalance, LeaveType, User
from app.services import LeaveService, AuditService
from datetime import datetime, date, timedelta
import os

leave_bp = Blueprint('leave', __name__)


def manager_required(f):
    """Decorator to require manager role."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_manager():
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated_function


@leave_bp.route('/leave/apply', methods=['GET', 'POST'])
@login_required
def apply():
    """Apply for leave route."""
    if request.method == 'POST':
        leave_type_id = request.form.get('leave_type_id', type=int)
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        reason = request.form.get('reason')
        
        # Parse dates
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format.', 'danger')
            return redirect(url_for('leave.apply'))
        
        # Validate dates
        if end_date < start_date:
            flash('End date cannot be before start date.', 'danger')
            return redirect(url_for('leave.apply'))
        
        # Calculate working days
        total_days = LeaveService.calculate_leave_days(start_date, end_date)
        if total_days == 0:
            flash('No working days in selected range (weekends/holidays only).', 'danger')
            return redirect(url_for('leave.apply'))
        
        # Get leave type
        leave_type = LeaveType.query.get(leave_type_id)
        if not leave_type:
            flash('Invalid leave type.', 'danger')
            return redirect(url_for('leave.apply'))
        
        # Check leave balance
        is_valid, message = LeaveService.check_leave_balance(
            current_user.id, leave_type_id, total_days
        )
        if not is_valid:
            flash(message, 'warning')
            return redirect(url_for('leave.apply'))
        
        # Handle file upload for supporting documents
        supporting_document = None
        if 'supporting_document' in request.files:
            file = request.files['supporting_document']
            if file and file.filename:
                # Save file
                upload_folder = os.path.join(os.getcwd(), 'uploads')
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)
                
                filename = f"{current_user.id}_{datetime.now().timestamp()}_{file.filename}"
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                supporting_document = file_path
        
        # Get or create leave balance for current year
        year = start_date.year
        balance = LeaveBalance.query.filter_by(
            user_id=current_user.id,
            leave_type_id=leave_type_id,
            year=year
        ).first()
        
        if not balance:
            # Create new balance
            balance = LeaveBalance(
                user_id=current_user.id,
                leave_type_id=leave_type_id,
                year=year,
                allocated_days=leave_type.max_days_per_year
            )
            db.session.add(balance)
            db.session.commit()
        
        # Create leave application
        application = LeaveApplication(
            user_id=current_user.id,
            leave_type_id=leave_type_id,
            balance_id=balance.id,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            reason=reason,
            supporting_document=supporting_document,
            status=LeaveApplication.STATUS_PENDING
        )
        
        db.session.add(application)
        
        # Audit log
        AuditService.log_action(
            user_id=current_user.id,
            action='Apply Leave',
            entity_type='LeaveApplication',
            entity_id=None,
            new_values={
                'leave_type': leave_type.name,
                'start_date': str(start_date),
                'end_date': str(end_date),
                'total_days': total_days
            }
        )
        
        db.session.commit()
        
        flash('Leave application submitted successfully!', 'success')
        return redirect(url_for('leave.my_applications'))
    
    # Get leave balances
    leave_balances = LeaveBalance.query.filter_by(user_id=current_user.id).all()
    leave_types = LeaveType.query.filter_by(is_active=True).all()
    
    return render_template('leave/apply.html', 
                          leave_balances=leave_balances,
                          leave_types=leave_types)


@leave_bp.route('/leave/my-applications')
@login_required
def my_applications():
    """View my leave applications route."""
    status = request.args.get('status')
    year = request.args.get('year', type=int, default=date.today().year)
    
    query = LeaveApplication.query.filter_by(user_id=current_user.id)
    
    if status:
        query = query.filter_by(status=status)
    else:
        query = query.filter(LeaveApplication.status.in_([
            LeaveApplication.STATUS_PENDING,
            LeaveApplication.STATUS_APPROVED,
            LeaveApplication.STATUS_REJECTED
        ]))
    
    if year:
        query = query.filter(db.extract('year', LeaveApplication.start_date) == year)
    
    applications = query.order_by(LeaveApplication.created_at.desc()).all()
    
    return render_template('leave/my_applications.html', 
                          applications=applications,
                          current_status=status,
                          current_year=year)


@leave_bp.route('/leave/view/<int:application_id>')
@login_required
def view_application(application_id):
    """View leave application details."""
    application = LeaveApplication.query.get_or_404(application_id)
    
    # Check ownership
    if application.user_id != current_user.id and not current_user.is_manager():
        flash('You do not have permission to view this application.', 'danger')
        return redirect(url_for('leave.my_applications'))
    
    return render_template('leave/view_application.html', application=application)


@leave_bp.route('/leave/cancel/<int:application_id>', methods=['POST'])
@login_required
def cancel_application(application_id):
    """Cancel leave application (only pending)."""
    application = LeaveApplication.query.get_or_404(application_id)
    
    if application.user_id != current_user.id:
        flash('You do not have permission to cancel this application.', 'danger')
        return redirect(url_for('leave.my_applications'))
    
    if application.status != LeaveApplication.STATUS_PENDING:
        flash('Only pending applications can be cancelled.', 'warning')
        return redirect(url_for('leave.view_application', application_id=application_id))
    
    application.status = LeaveApplication.STATUS_CANCELLED
    db.session.commit()
    
    flash('Leave application cancelled.', 'info')
    return redirect(url_for('leave.my_applications'))


@leave_bp.route('/leave/approve/<int:application_id>', methods=['GET', 'POST'])
@login_required
@manager_required
def approve_application(application_id):
    """Approve or reject leave application."""
    application = LeaveApplication.query.get_or_404(application_id)
    
    # Check if manager can approve (not their own leave)
    if application.user_id == current_user.id:
        flash('You cannot approve your own leave application.', 'danger')
        return redirect(url_for('leave.pending_approvals'))
    
    if request.method == 'POST':
        action = request.form.get('action')
        comment = request.form.get('comment')
        
        if action == 'approve':
            application.status = LeaveApplication.STATUS_APPROVED
            application.approver_id = current_user.id
            application.approval_date = datetime.utcnow()
            application.approval_comment = comment
            
            # Update leave balance
            LeaveService.update_leave_balance(application.id, approved=True)
            
            flash('Leave application approved.', 'success')
        else:
            application.status = LeaveApplication.STATUS_REJECTED
            application.approver_id = current_user.id
            application.approval_date = datetime.utcnow()
            application.approval_comment = comment
            
            flash('Leave application rejected.', 'info')
        
        # Audit log
        AuditService.log_action(
            user_id=current_user.id,
            action=f'{action.capitalize()} Leave',
            entity_type='LeaveApplication',
            entity_id=application.id,
            new_values={'status': application.status, 'comment': comment}
        )
        
        db.session.commit()
        return redirect(url_for('leave.pending_approvals'))
    
    return render_template('leave/approve.html', application=application)


@leave_bp.route('/leave/pending-approvals')
@login_required
@manager_required
def pending_approvals():
    """View pending leave approvals (for managers)."""
    status = request.args.get('status', 'Pending')
    
    if current_user.is_manager():
        applications = LeaveApplication.query.filter_by(
            status=status
        ).order_by(LeaveApplication.created_at.desc()).all()
    else:
        applications = []
    
    return render_template('leave/pending_approvals.html', 
                          applications=applications,
                          current_status=status)


@leave_bp.route('/leave/balance')
@login_required
def my_balance():
    """View my leave balance."""
    year = request.args.get('year', type=int, default=date.today().year)
    
    # Get balances for current year, or all if none exist
    balances = LeaveBalance.query.filter_by(
        user_id=current_user.id,
        year=year
    ).all()
    
    # If no balances for current year, get all balances for user
    if not balances:
        balances = LeaveBalance.query.filter_by(
            user_id=current_user.id
        ).order_by(LeaveBalance.year.desc()).all()
    
    # Get leave types for display
    leave_types = LeaveType.query.filter_by(is_active=True).all()
    
    return render_template('leave/my_balance.html', 
                        balances=balances,
                        leave_types=leave_types,
                        year=year)
