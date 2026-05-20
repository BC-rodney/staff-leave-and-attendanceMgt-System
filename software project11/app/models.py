from datetime import datetime
from flask_login import UserMixin
from app import db, login_manager, bcrypt


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Role(db.Model):
    """Role model for user roles."""
    __tablename__ = 'roles'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255))
    
    # Relationships
    users = db.relationship('User', backref='role', lazy='dynamic')
    
    def __repr__(self):
        return f'<Role {self.name}>'


class Department(db.Model):
    """Department model for organizational structure."""
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(255))
    
    # Relationships - specify foreign_keys explicitly
    users = db.relationship('User', backref='department', lazy='dynamic', foreign_keys='User.department_id')
    
    def __repr__(self):
        return f'<Department {self.name}>'


class User(UserMixin, db.Model):
    """User model for all system users."""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    employee_number = db.Column(db.String(20), unique=True, nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Foreign Keys
    role_id = db.Column(db.Integer, db.ForeignKey('roles.id'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'))
    
# Relationships - specify foreign_keys explicitly
    leave_balances = db.relationship('LeaveBalance', backref='user', lazy='dynamic', cascade='all, delete-orphan', foreign_keys='LeaveBalance.user_id')
    leave_applications = db.relationship('LeaveApplication', backref='user', lazy='dynamic', cascade='all, delete-orphan', foreign_keys='LeaveApplication.user_id')
    attendance_records = db.relationship('Attendance', backref='user', lazy='dynamic', cascade='all, delete-orphan', foreign_keys='Attendance.user_id')
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role.name == 'Admin'
    
    def is_hr(self):
        return self.role.name in ['Admin', 'HR']
    
    def is_manager(self):
        return self.role.name in ['Admin', 'HR', 'Manager']
    
    def __repr__(self):
        return f'<User {self.email}>'


class LeaveType(db.Model):
    """Leave type model defining different leave categories."""
    __tablename__ = 'leave_types'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(255))
    max_days_per_year = db.Column(db.Integer, default=0)
    requires_proof = db.Column(db.Boolean, default=False)
    proof_days_threshold = db.Column(db.Integer, default=0)  # Days after which proof is required
    is_active = db.Column(db.Boolean, default=True)
    carry_forward = db.Column(db.Boolean, default=False)
    
    # Relationships
    leave_balances = db.relationship('LeaveBalance', backref='leave_type', lazy='dynamic')
    leave_applications = db.relationship('LeaveApplication', backref='leave_type', lazy='dynamic')
    
    def __repr__(self):
        return f'<LeaveType {self.name}>'


class LeaveBalance(db.Model):
    """Leave balance model tracking available leave days."""
    __tablename__ = 'leave_balances'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    leave_type_id = db.Column(db.Integer, db.ForeignKey('leave_types.id'), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    allocated_days = db.Column(db.Integer, default=0)
    used_days = db.Column(db.Integer, default=0)
    carried_forward_days = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    leave_applications = db.relationship('LeaveApplication', backref='balance', lazy='dynamic')
    
    @property
    def available_days(self):
        return self.allocated_days + self.carried_forward_days - self.used_days
    
    def __repr__(self):
        return f'<LeaveBalance User:{self.user_id} Type:{self.leave_type_id} Year:{self.year}>'


class LeaveApplication(db.Model):
    """Leave application model for leave requests."""
    __tablename__ = 'leave_applications'
    
    # Status constants
    STATUS_PENDING = 'Pending'
    STATUS_APPROVED = 'Approved'
    STATUS_REJECTED = 'Rejected'
    STATUS_CANCELLED = 'Cancelled'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    leave_type_id = db.Column(db.Integer, db.ForeignKey('leave_types.id'), nullable=False)
    balance_id = db.Column(db.Integer, db.ForeignKey('leave_balances.id'), nullable=False)
    
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    total_days = db.Column(db.Integer, nullable=False)
    
    reason = db.Column(db.Text)
    supporting_document = db.Column(db.String(255))  # File path
    
    status = db.Column(db.String(20), default=STATUS_PENDING)
    
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    approval_date = db.Column(db.DateTime)
    approval_comment = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    approver = db.relationship('User', foreign_keys=[approver_id])
    approvals = db.relationship('Approval', backref='leave_application', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<LeaveApplication User:{self.user_id} Type:{self.leave_type_id} Status:{self.status}>'


class Approval(db.Model):
    """Approval model for multi-level approval workflow."""
    __tablename__ = 'approvals'
    
    id = db.Column(db.Integer, primary_key=True)
    leave_application_id = db.Column(db.Integer, db.ForeignKey('leave_applications.id'), nullable=False)
    approver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    status = db.Column(db.String(20), nullable=False)  # Approved/Rejected
    comment = db.Column(db.Text)
    level = db.Column(db.Integer, default=1)  # Approval level
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    approver = db.relationship('User', foreign_keys=[approver_id])
    
    def __repr__(self):
        return f'<Approval Leave:{self.leave_application_id} Approver:{self.approver_id}>'


class Attendance(db.Model):
    """Attendance model for daily attendance tracking."""
    __tablename__ = 'attendance'
    
    # Status constants
    STATUS_PRESENT = 'Present'
    STATUS_LATE = 'Late'
    STATUS_ABSENT = 'Absent'
    STATUS_ON_LEAVE = 'On Leave'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    check_in = db.Column(db.Time)
    check_out = db.Column(db.Time)
    status = db.Column(db.String(20), default=STATUS_ABSENT)
    
    late_minutes = db.Column(db.Integer, default=0)
    notes = db.Column(db.String(255))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Unique constraint - one record per user per day
    __table_args__ = (
        db.UniqueConstraint('user_id', 'date', name='unique_user_date'),
    )
    
    def __repr__(self):
        return f'<Attendance User:{self.user_id} Date:{self.date} Status:{self.status}>'


class Holiday(db.Model):
    """Holiday model for organizing holidays."""
    __tablename__ = 'holidays'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    is_recurring = db.Column(db.Boolean, default=True)  # Recurring annually
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Holiday {self.name} on {self.date}>'


class AuditLog(db.Model):
    """Audit log model for tracking all system actions."""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(100), nullable=False)
    entity_type = db.Column(db.String(50))  # e.g., 'User', 'LeaveApplication'
    entity_id = db.Column(db.Integer)
    old_values = db.Column(db.Text)  # JSON string
    new_values = db.Column(db.Text)  # JSON string
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    
    def __repr__(self):
        return f'<AuditLog User:{self.user_id} Action:{self.action}>'
