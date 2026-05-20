from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from app import db
from app.models import LeaveApplication, Attendance, User, Department, LeaveBalance, LeaveType
from app.services import LeaveService, AttendanceService, ReportService
from datetime import datetime, date
import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill

reports_bp = Blueprint('reports', __name__)


def hr_required(f):
    """Decorator to require HR role."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_hr():
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('main.dashboard'))
        return f(*args, **kwargs)
    return decorated_function


@reports_bp.route('/reports/leave')
@login_required
@hr_required
def leave_report():
    """Leave report route."""
    department_id = request.args.get('department_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    status = request.args.get('status')
    
    # Parse dates
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    # Build query
    query = LeaveApplication.query
    
    if department_id:
        query = query.join(User).filter(User.department_id == department_id)
    
    if start_date:
        query = query.filter(LeaveApplication.start_date >= start_date)
    
    if end_date:
        query = query.filter(LeaveApplication.end_date <= end_date)
    
    if status:
        query = query.filter(LeaveApplication.status == status)
    
    applications = query.order_by(LeaveApplication.created_at.desc()).all()
    
    # Get departments for filter
    departments = Department.query.all()
    
    # Calculate summary
    summary = {
        'total': len(applications),
        'pending': 0,
        'approved': 0,
        'rejected': 0,
        'cancelled': 0,
        'total_days': 0,
        'approved_days': 0
    }
    
    for app in applications:
        summary['total_days'] += app.total_days
        if app.status == 'Pending':
            summary['pending'] += 1
        elif app.status == 'Approved':
            summary['approved'] += 1
            summary['approved_days'] += app.total_days
        elif app.status == 'Rejected':
            summary['rejected'] += 1
        elif app.status == 'Cancelled':
            summary['cancelled'] += 1
    
    return render_template('reports/leave_report.html',
                          applications=applications,
                          departments=departments,
                          summary=summary,
                          selected_department=department_id,
                          selected_status=status,
                          start_date=start_date,
                          end_date=end_date)


@reports_bp.route('/reports/attendance')
@login_required
@hr_required
def attendance_report():
    """Attendance report route."""
    department_id = request.args.get('department_id', type=int)
    month = request.args.get('month', type=int, default=date.today().month)
    year = request.args.get('year', type=int, default=date.today().year)
    
    # Get all users based on department filter
    query = User.query.filter_by(is_active=True)
    
    if department_id:
        query = query.filter_by(department_id=department_id)
    
    users = query.all()
    
    # Get attendance for each user
    user_attendance = {}
    for user in users:
        summary = AttendanceService.get_attendance_summary(user.id, month, year)
        user_attendance[user.id] = summary
    
    # Get departments for filter
    departments = Department.query.all()
    
    return render_template('reports/attendance_report.html',
                          users=users,
                          user_attendance=user_attendance,
                          departments=departments,
                          selected_department=department_id,
                          month=month,
                          year=year)


@reports_bp.route('/reports/leave-balance')
@login_required
@hr_required
def leave_balance_report():
    """Leave balance report route."""
    department_id = request.args.get('department_id', type=int)
    year = request.args.get('year', type=int, default=date.today().year)
    
    # Build query
    query = LeaveBalance.query.filter_by(year=year)
    
    if department_id:
        query = query.join(User).filter(User.department_id == department_id)
    
    balances = query.all()
    
    # Get departments
    departments = Department.query.all()
    
    return render_template('reports/leave_balance_report.html',
                          balances=balances,
                          departments=departments,
                          selected_department=department_id,
                          year=year)


@reports_bp.route('/reports/export/leave-pdf')
@login_required
@hr_required
def export_leave_pdf():
    """Export leave report to PDF."""
    department_id = request.args.get('department_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    applications = ReportService.generate_leave_report(department_id, start_date, end_date)
    
    # Create PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=14,
        spaceAfter=12
    )
    
    # Title
    elements.append(Paragraph('Leave Report', title_style))
    elements.append(Spacer(1, 12))
    
    # Table data
    data = [['Employee', 'Leave Type', 'Start Date', 'End Date', 'Days', 'Status']]
    
    for app in applications:
        user = User.query.get(app.user_id)
        data.append([
            user.full_name,
            app.leave_type.name,
            app.start_date.strftime('%Y-%m-%d'),
            app.end_date.strftime('%Y-%m-%d'),
            str(app.total_days),
            app.status
        ])
    
    # Create table
    table = Table(data, colWidths=[1.5*inch, 1*inch, 1*inch, 1*inch, 0.7*inch, 0.8*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    elements.append(table)
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f'leave_report_{date.today()}.pdf'
    )


@reports_bp.route('/reports/export/leave-excel')
@login_required
@hr_required
def export_leave_excel():
    """Export leave report to Excel."""
    department_id = request.args.get('department_id', type=int)
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if start_date:
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    applications = ReportService.generate_leave_report(department_id, start_date, end_date)
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Leave Report"
    
    # Header style
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    # Headers
    headers = ['Employee', 'Employee #', 'Leave Type', 'Start Date', 'End Date', 'Days', 'Status', 'Applied Date']
    ws.append(headers)
    
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
    
    # Data
    for app in applications:
        user = User.query.get(app.user_id)
        ws.append([
            user.full_name,
            user.employee_number,
            app.leave_type.name,
            app.start_date.strftime('%Y-%m-%d'),
            app.end_date.strftime('%Y-%m-%d'),
            app.total_days,
            app.status,
            app.created_at.strftime('%Y-%m-%d %H:%M')
        ])
    
    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'leave_report_{date.today()}.xlsx'
    )


@reports_bp.route('/reports/export/attendance-excel')
@login_required
@hr_required
def export_attendance_excel():
    """Export attendance report to Excel."""
    department_id = request.args.get('department_id', type=int)
    month = request.args.get('month', type=int, default=date.today().month)
    year = request.args.get('year', type=int, default=date.today().year)
    
    # Get all users based on department filter
    query = User.query.filter_by(is_active=True)
    
    if department_id:
        query = query.filter_by(department_id=department_id)
    
    users = query.all()
    
    # Create workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Attendance Report"
    
    # Headers
    headers = ['Employee', 'Employee #', 'Present', 'Late', 'Absent', 'On Leave', 'Total']
    ws.append(headers)
    
    # Header style
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')
    
    # Data
    for user in users:
        summary = AttendanceService.get_attendance_summary(user.id, month, year)
        ws.append([
            user.full_name,
            user.employee_number,
            summary['present'],
            summary['late'],
            summary['absent'],
            summary['on_leave'],
            summary['total']
        ])
    
    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    
    return send_file(
        buffer,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'attendance_report_{year}_{month}.xlsx'
    )
