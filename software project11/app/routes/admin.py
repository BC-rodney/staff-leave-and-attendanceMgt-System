from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app import db
from app.models import User, Role, Department, LeaveType, LeaveBalance, Holiday
from datetime import datetime, date

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator to require Admin role."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/admin/users')
@login_required
@admin_required
def users():
    """Manage users route."""
    search = request.args.get('search')
    role_filter = request.args.get('role')
    department_filter = request.args.get('department')
    
    query = User.query
    
    if search:
        query = query.filter(
            db.or_(
                User.first_name.ilike(f'%{search}%'),
                User.last_name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.employee_number.ilike(f'%{search}%')
            )
        )
    
    if role_filter:
        query = query.filter_by(role_id=role_filter)
    
    if department_filter:
        query = query.filter_by(department_id=department_filter)
    
    users = query.order_by(User.created_at.desc()).all()
    roles = Role.query.all()
    departments = Department.query.all()
    
    return render_template('admin/users.html',
                          users=users,
                          roles=roles,
                          departments=departments)


@admin_bp.route('/admin/users/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_user():
    """Add new user route."""
    if request.method == 'POST':
        employee_number = request.form.get('employee_number')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        password = request.form.get('password')
        role_id = request.form.get('role_id', type=int)
        department_id = request.form.get('department_id', type=int)
        phone = request.form.get('phone')
        
        # Check if user exists
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('admin.add_user'))
        
        if User.query.filter_by(employee_number=employee_number).first():
            flash('Employee number already registered.', 'danger')
            return redirect(url_for('admin.add_user'))
        
        # Create user
        user = User(
            employee_number=employee_number,
            first_name=first_name,
            last_name=last_name,
            email=email,
            role_id=role_id,
            department_id=department_id,
            phone=phone
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Create leave balances for the year
        leave_types = LeaveType.query.filter_by(is_active=True).all()
        year = date.today().year
        
        for leave_type in leave_types:
            balance = LeaveBalance(
                user_id=user.id,
                leave_type_id=leave_type.id,
                year=year,
                allocated_days=leave_type.max_days_per_year
            )
            db.session.add(balance)
        
        db.session.commit()
        
        flash(f'User {user.full_name} added successfully!', 'success')
        return redirect(url_for('admin.users'))
    
    roles = Role.query.all()
    departments = Department.query.all()
    return render_template('admin/add_user.html', roles=roles, departments=departments)


@admin_bp.route('/admin/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    """Edit user route."""
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.first_name = request.form.get('first_name')
        user.last_name = request.form.get('last_name')
        user.email = request.form.get('email')
        user.role_id = request.form.get('role_id', type=int)
        user.department_id = request.form.get('department_id', type=int)
        user.phone = request.form.get('phone')
        
        new_password = request.form.get('new_password')
        if new_password:
            user.set_password(new_password)
        
        is_active = request.form.get('is_active')
        user.is_active = is_active == 'on'
        
        db.session.commit()
        
        flash('User updated successfully!', 'success')
        return redirect(url_for('admin.users'))
    
    roles = Role.query.all()
    departments = Department.query.all()
    return render_template('admin/edit_user.html', user=user, roles=roles, departments=departments)


@admin_bp.route('/admin/users/delete/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """Delete user route."""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('You cannot delete yourself.', 'danger')
        return redirect(url_for('admin.users'))
    
    user.is_active = False
    db.session.commit()
    
    flash('User deactivated successfully!', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/admin/roles')
@login_required
@admin_required
def roles():
    """Manage roles route."""
    roles = Role.query.all()
    return render_template('admin/roles.html', roles=roles)


@admin_bp.route('/admin/roles/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_role():
    """Add new role route."""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        
        if Role.query.filter_by(name=name).first():
            flash('Role already exists.', 'danger')
            return redirect(url_for('admin.add_role'))
        
        role = Role(name=name, description=description)
        db.session.add(role)
        db.session.commit()
        
        flash('Role added successfully!', 'success')
        return redirect(url_for('admin.roles'))
    
    return render_template('admin/add_role.html')


@admin_bp.route('/admin/departments')
@login_required
@admin_required
def departments():
    """Manage departments route."""
    departments = Department.query.all()
    return render_template('admin/departments.html', departments=departments)


@admin_bp.route('/admin/departments/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_department():
    """Add new department route."""
    if request.method == 'POST':
        name = request.form.get('name')
        code = request.form.get('code')
        description = request.form.get('description')
        
        if Department.query.filter_by(name=name).first():
            flash('Department already exists.', 'danger')
            return redirect(url_for('admin.add_department'))
        
        department = Department(name=name, code=code, description=description)
        db.session.add(department)
        db.session.commit()
        
        flash('Department added successfully!', 'success')
        return redirect(url_for('admin.departments'))
    
    return render_template('admin/add_department.html')


@admin_bp.route('/admin/leave-types')
@login_required
@admin_required
def leave_types():
    """Manage leave types route."""
    leave_types = LeaveType.query.all()
    return render_template('admin/leave_types.html', leave_types=leave_types)


@admin_bp.route('/admin/leave-types/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_leave_type():
    """Add new leave type route."""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        max_days_per_year = request.form.get('max_days_per_year', type=int, default=0)
        requires_proof = request.form.get('requires_proof') == 'on'
        proof_days_threshold = request.form.get('proof_days_threshold', type=int, default=3)
        carry_forward = request.form.get('carry_forward') == 'on'
        
        leave_type = LeaveType(
            name=name,
            description=description,
            max_days_per_year=max_days_per_year,
            requires_proof=requires_proof,
            proof_days_threshold=proof_days_threshold,
            carry_forward=carry_forward
        )
        db.session.add(leave_type)
        db.session.commit()
        
        flash('Leave type added successfully!', 'success')
        return redirect(url_for('admin.leave_types'))
    
    return render_template('admin/add_leave_type.html')


@admin_bp.route('/admin/leave-types/edit/<int:leave_type_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_leave_type(leave_type_id):
    """Edit leave type route."""
    leave_type = LeaveType.query.get_or_404(leave_type_id)
    
    if request.method == 'POST':
        leave_type.name = request.form.get('name')
        leave_type.description = request.form.get('description')
        leave_type.max_days_per_year = request.form.get('max_days_per_year', type=int, default=0)
        leave_type.requires_proof = request.form.get('requires_proof') == 'on'
        leave_type.proof_days_threshold = request.form.get('proof_days_threshold', type=int, default=3)
        leave_type.carry_forward = request.form.get('carry_forward') == 'on'
        leave_type.is_active = request.form.get('is_active') == 'on'
        
        db.session.commit()
        
        flash('Leave type updated successfully!', 'success')
        return redirect(url_for('admin.leave_types'))
    
    return render_template('admin/edit_leave_type.html', leave_type=leave_type)


@admin_bp.route('/admin/holidays')
@login_required
@admin_required
def holidays():
    """Manage holidays route."""
    holidays = Holiday.query.order_by(Holiday.date).all()
    return render_template('admin/holidays.html', holidays=holidays)


@admin_bp.route('/admin/holidays/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_holiday():
    """Add new holiday route."""
    if request.method == 'POST':
        name = request.form.get('name')
        date_str = request.form.get('date')
        is_recurring = request.form.get('is_recurring') == 'on'
        
        holiday_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        holiday = Holiday(
            name=name,
            date=holiday_date,
            is_recurring=is_recurring
        )
        db.session.add(holiday)
        db.session.commit()
        
        flash('Holiday added successfully!', 'success')
        return redirect(url_for('admin.holidays'))
    
    return render_template('admin/add_holiday.html')


@admin_bp.route('/admin/balances/init', methods=['POST'])
@login_required
@admin_required
def init_balances():
    """Initialize leave balances for all users."""
    year = request.form.get('year', type=int, default=date.today().year)
    
    users = User.query.filter_by(is_active=True).all()
    leave_types = LeaveType.query.filter_by(is_active=True).all()
    
    for user in users:
        for leave_type in leave_types:
            # Check if balance exists
            existing = LeaveBalance.query.filter_by(
                user_id=user.id,
                leave_type_id=leave_type.id,
                year=year
            ).first()
            
            if not existing:
                balance = LeaveBalance(
                    user_id=user.id,
                    leave_type_id=leave_type.id,
                    year=year,
                    allocated_days=leave_type.max_days_per_year
                )
                db.session.add(balance)
    
    db.session.commit()
    
    flash(f'Leave balances initialized for {year}!', 'success')
    return redirect(url_for('admin.leave_types'))
