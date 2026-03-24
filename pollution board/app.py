"""
app.py - Main Flask Application
Smart Pollution Monitoring & Complaint Management System

This file contains all routes for:
- Home page (public)
- Login / Register / Logout
- Admin Dashboard & Admin Module (Industry, Complaints, Pollution, Notices, Reports)
- Industry Dashboard (for industry users)
- Citizen Dashboard (for citizen users)
"""

import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from flask_bcrypt import Bcrypt
import mysql.connector
from datetime import datetime
import re

app = Flask(__name__)
bcrypt = Bcrypt(app)
app.secret_key = 'smart_pollution_monitoring_secret'


# ==============================================================
# DATABASE CONNECTION
# ==============================================================
def get_db_connection():
    """Create and return a MySQL database connection."""
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='D@ta12Crud',
        database='pollution_monitoring'
    )


# ==============================================================
# HOME PAGE (Public)
# ==============================================================
@app.route('/')
def home():
    """Public home page showing AQI overview and recent complaints."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get overall average AQI
    cursor.execute("SELECT AVG(AQI) as avg_aqi FROM PollutionData")
    result = cursor.fetchone()
    avg_aqi = round(result['avg_aqi'] or 0, 2)

    # Determine pollution status text
    if avg_aqi <= 50:
        pollution_status = "Good"
    elif avg_aqi <= 100:
        pollution_status = "Moderate"
    else:
        pollution_status = "Poor"

    # Get recent pollution data for charts (grouped by date)
    cursor.execute("""
        SELECT date, AVG(PM2_5) as avg_pm25, AVG(PM10) as avg_pm10 
        FROM PollutionData GROUP BY date ORDER BY date ASC LIMIT 7
    """)
    chart_data = cursor.fetchall()

    dates = [str(row['date']) for row in chart_data] if chart_data else []
    pm25_data = [round(row['avg_pm25'], 2) for row in chart_data] if chart_data else []
    pm10_data = [round(row['avg_pm10'], 2) for row in chart_data] if chart_data else []

    # Get recent complaints for public view
    cursor.execute("SELECT * FROM Complaint ORDER BY created_at DESC LIMIT 5")
    recent_complaints = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('home.html',
                           avg_aqi=avg_aqi,
                           pollution_status=pollution_status,
                           dates=dates,
                           pm25_data=pm25_data,
                           pm10_data=pm10_data,
                           recent_complaints=recent_complaints)


# ==============================================================
# AUTHENTICATION ROUTES
# ==============================================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login with role-based redirection."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', '')

        # Validate all fields are filled
        if not email or not password or not role:
            flash("All fields are required.", "danger")
            return redirect(url_for('login'))

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Users WHERE email=%s AND role=%s", (email, role))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if not user:
            flash("Account does not exist.", "danger")
            return redirect(url_for('login'))

        # Verify password (bcrypt with plain-text fallback for migration)
        password_matches = False
        try:
            password_matches = bcrypt.check_password_hash(user['password'], password)
        except ValueError:
            # Fallback for plain-text passwords before migration
            if user['password'] == password:
                password_matches = True

        if password_matches:
            # Store user info in session
            session['user_id'] = user['user_id']
            session['name'] = user['name']
            session['role'] = user['role']

            # Role-based redirect
            if role == 'Admin':
                return redirect(url_for('admin_dashboard'))
            elif role == 'Industry':
                return redirect(url_for('industry_dashboard'))
            else:
                return redirect(url_for('citizen_dashboard'))
        else:
            flash("Invalid password.", "danger")
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handle new user registration."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        contact = request.form.get('contact', '').strip()
        role = request.form.get('role', '')

        # Check required fields
        if not name or not email or not password or not confirm_password or not role:
            flash("All fields are required.", "danger")
            return redirect(url_for('register'))

        # Validate email format
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        if not re.match(email_regex, email):
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for('register'))

        # Validate password strength
        if (len(password) < 8 or not re.search(r'[A-Z]', password) or
                not re.search(r'[a-z]', password) or not re.search(r'[0-9]', password) or
                not re.search(r'[!@#\$%\^&\*]', password)):
            flash("Password must contain uppercase, lowercase, number and special character and be at least 8 characters long.", "danger")
            return redirect(url_for('register'))

        # Check passwords match
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for('register'))

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if email already exists
        cursor.execute("SELECT * FROM Users WHERE email=%s", (email,))
        if cursor.fetchone():
            flash("Email already registered!", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for('register'))

        # Hash password and insert user
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        cursor.execute(
            "INSERT INTO Users (name, email, password, contact, role) VALUES (%s, %s, %s, %s, %s)",
            (name, email, hashed_password, contact, role)
        )
        conn.commit()

        # If Industry user, create a pending industry record
        if role == 'Industry':
            cursor.execute(
                "INSERT INTO Industry (name, category, location, status, user_id) VALUES (%s, %s, %s, %s, %s)",
                (name, 'General', 'Location Pending', 'Pending', cursor.lastrowid)
            )
            conn.commit()

        cursor.close()
        conn.close()
        flash("Registration successful. Please login.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    """Clear session and redirect to login."""
    session.clear()
    return redirect(url_for('login'))


# ==============================================================
# ADMIN MODULE ROUTES
# ==============================================================

# --- Admin Dashboard ---
@app.route('/admin/dashboard')
@app.route('/admin_dashboard')
def admin_dashboard():
    """
    Admin Dashboard - Shows overview statistics:
    Total Industries, Pending Approvals, Total Complaints,
    Resolved Complaints, and Current AQI.
    """
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Total industries count
    cursor.execute("SELECT COUNT(*) as count FROM Industry")
    total_industries = cursor.fetchone()['count']

    # Pending industry approvals
    cursor.execute("SELECT COUNT(*) as count FROM Industry WHERE status='Pending'")
    pending_approvals = cursor.fetchone()['count']

    # Total complaints
    cursor.execute("SELECT COUNT(*) as count FROM Complaint")
    total_complaints = cursor.fetchone()['count']

    # Resolved complaints
    cursor.execute("SELECT COUNT(*) as count FROM Complaint WHERE status='Resolved'")
    resolved_complaints = cursor.fetchone()['count']

    # Average AQI (current)
    cursor.execute("SELECT AVG(AQI) as avg_aqi FROM PollutionData")
    avg_aqi = round(cursor.fetchone()['avg_aqi'] or 0, 2)

    # Recent complaints (last 5)
    cursor.execute("SELECT * FROM Complaint ORDER BY created_at DESC LIMIT 5")
    recent_complaints = cursor.fetchall()

    # Pending industries for quick-view table
    cursor.execute("SELECT * FROM Industry WHERE status='Pending'")
    pending_industries = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('admin_dashboard.html',
                           active_page='dashboard',
                           total_industries=total_industries,
                           pending_approvals=pending_approvals,
                           total_complaints=total_complaints,
                           resolved_complaints=resolved_complaints,
                           avg_aqi=avg_aqi,
                           recent_complaints=recent_complaints,
                           pending_industries=pending_industries)


# --- Industry Management ---
@app.route('/admin/industries')
def admin_industries():
    """Show all industries in a table with approve/reject actions."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Industry ORDER BY industry_id DESC")
    industries = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('manage_industries.html',
                           active_page='industries',
                           industries=industries)


@app.route('/admin/approve_industry/<int:industry_id>')
def admin_approve_industry(industry_id):
    """Approve a pending industry registration."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Industry SET status='Approved' WHERE industry_id=%s", (industry_id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash("Industry approved successfully.", "success")
    return redirect(url_for('admin_industries'))


@app.route('/admin/reject_industry/<int:industry_id>')
def admin_reject_industry(industry_id):
    """Reject a pending industry registration."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Industry SET status='Rejected' WHERE industry_id=%s", (industry_id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash("Industry rejected.", "warning")
    return redirect(url_for('admin_industries'))


# --- Complaint Management ---
@app.route('/admin/complaints')
def admin_complaints():
    """Show all complaints with citizen names and status controls."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Join with Users table to get citizen name
    cursor.execute("""
        SELECT c.*, u.name as citizen_name 
        FROM Complaint c 
        LEFT JOIN Users u ON c.user_id = u.user_id 
        ORDER BY c.created_at DESC
    """)
    complaints = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin_complaints.html',
                           active_page='complaints',
                           complaints=complaints)


@app.route('/admin/update_complaint_status/<int:complaint_id>', methods=['POST'])
def admin_update_complaint_status(complaint_id):
    """Update the status of a complaint (Pending, Under Review, Resolved, Rejected)."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    new_status = request.form.get('status', '')

    # Only allow valid statuses
    if new_status not in ['Pending', 'Under Review', 'Resolved', 'Rejected']:
        flash("Invalid status.", "danger")
        return redirect(url_for('admin_complaints'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Complaint SET status=%s WHERE complaint_id=%s", (new_status, complaint_id))
    conn.commit()
    cursor.close()
    conn.close()

    flash(f"Complaint #{complaint_id} status updated to '{new_status}'.", "success")
    return redirect(url_for('admin_complaints'))


# --- Pollution Monitoring ---
@app.route('/admin/pollution')
def admin_pollution():
    """
    Pollution Monitoring Dashboard.
    Shows AQI summary, PM2.5, PM10, CO, O3 averages and trend charts.
    """
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get average values for summary cards
    cursor.execute("""
        SELECT 
            ROUND(AVG(AQI), 2) as avg_aqi,
            ROUND(AVG(PM2_5), 2) as avg_pm25,
            ROUND(AVG(PM10), 2) as avg_pm10,
            ROUND(AVG(CO), 2) as avg_co,
            ROUND(AVG(O3), 2) as avg_o3
        FROM PollutionData
    """)
    averages = cursor.fetchone()

    # Get trend data grouped by date (for Chart.js)
    cursor.execute("""
        SELECT date, 
               ROUND(AVG(PM2_5), 2) as avg_pm25, 
               ROUND(AVG(PM10), 2) as avg_pm10
        FROM PollutionData 
        GROUP BY date 
        ORDER BY date ASC 
        LIMIT 30
    """)
    chart_data = cursor.fetchall()

    dates = [str(row['date']) for row in chart_data] if chart_data else []
    pm25_data = [row['avg_pm25'] for row in chart_data] if chart_data else []
    pm10_data = [row['avg_pm10'] for row in chart_data] if chart_data else []

    # Get recent pollution data for table
    cursor.execute("SELECT * FROM PollutionData ORDER BY date DESC LIMIT 20")
    pollution_data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('pollution_dashboard.html',
                           active_page='pollution',
                           avg_aqi=averages['avg_aqi'] or 0,
                           avg_pm25=averages['avg_pm25'] or 0,
                           avg_pm10=averages['avg_pm10'] or 0,
                           avg_co=averages['avg_co'] or 0,
                           avg_o3=averages['avg_o3'] or 0,
                           dates=dates,
                           pm25_data=pm25_data,
                           pm10_data=pm10_data,
                           pollution_data=pollution_data)


# --- Issue Notice ---
@app.route('/admin/issue_notice', methods=['GET', 'POST'])
def admin_issue_notice():
    """Issue a notice to an industry. Shows form and list of past notices."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        # Get form data
        industry_id = request.form.get('industry_id')
        message = request.form.get('message', '').strip()
        issue_date = request.form.get('issue_date')

        if not industry_id or not message or not issue_date:
            flash("All fields are required.", "danger")
        else:
            # Insert notice into database
            cursor.execute(
                "INSERT INTO Notice (message, issue_date, industry_id, admin_id) VALUES (%s, %s, %s, %s)",
                (message, issue_date, industry_id, session['user_id'])
            )
            conn.commit()
            flash("Notice issued successfully.", "success")

    # Get list of industries for the dropdown
    cursor.execute("SELECT industry_id, name, location FROM Industry WHERE status='Approved' ORDER BY name")
    industries = cursor.fetchall()

    # Get all notices with industry names
    cursor.execute("""
        SELECT n.*, i.name as industry_name 
        FROM Notice n 
        LEFT JOIN Industry i ON n.industry_id = i.industry_id 
        ORDER BY n.created_at DESC
    """)
    notices = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('issue_notice.html',
                           active_page='notices',
                           industries=industries,
                           notices=notices)


# --- Reports ---
@app.route('/admin/reports')
def admin_reports():
    """Show report generation form and list of past reports."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Report ORDER BY created_at DESC")
    reports = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('reports.html',
                           active_page='reports',
                           reports=reports)


@app.route('/admin/generate_report', methods=['POST'])
def admin_generate_report():
    """
    Generate a monthly PDF pollution report using ReportLab.
    Includes: AQI summary, pollution trends, complaint stats, industry violations.
    """
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    month = int(request.form.get('month', 1))
    year = int(request.form.get('year', 2026))

    # Month names for display
    month_names = ['', 'January', 'February', 'March', 'April', 'May', 'June',
                   'July', 'August', 'September', 'October', 'November', 'December']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # --- Gather Report Data ---

    # 1. AQI summary for the month
    cursor.execute("""
        SELECT 
            ROUND(AVG(AQI), 2) as avg_aqi,
            ROUND(MAX(AQI), 2) as max_aqi,
            ROUND(MIN(AQI), 2) as min_aqi,
            ROUND(AVG(PM2_5), 2) as avg_pm25,
            ROUND(AVG(PM10), 2) as avg_pm10,
            ROUND(AVG(CO), 2) as avg_co,
            ROUND(AVG(O3), 2) as avg_o3
        FROM PollutionData 
        WHERE MONTH(date) = %s AND YEAR(date) = %s
    """, (month, year))
    aqi_data = cursor.fetchone()

    # 2. Complaint statistics for the month
    cursor.execute("""
        SELECT status, COUNT(*) as count 
        FROM Complaint 
        WHERE MONTH(created_at) = %s AND YEAR(created_at) = %s 
        GROUP BY status
    """, (month, year))
    complaint_stats = cursor.fetchall()

    total_complaints = sum([c['count'] for c in complaint_stats]) if complaint_stats else 0

    # 3. Industry violation count (industries with notices this month)
    cursor.execute("""
        SELECT i.name, COUNT(n.notice_id) as notice_count 
        FROM Notice n 
        JOIN Industry i ON n.industry_id = i.industry_id 
        WHERE MONTH(n.issue_date) = %s AND YEAR(n.issue_date) = %s 
        GROUP BY i.name
    """, (month, year))
    violations = cursor.fetchall()

    # --- Generate PDF using ReportLab ---
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.units import inch

        # Create reports directory
        reports_dir = os.path.join('static', 'reports')
        os.makedirs(reports_dir, exist_ok=True)

        # PDF file path
        filename = f"pollution_report_{year}_{month:02d}.pdf"
        filepath = os.path.join(reports_dir, filename)

        # Build PDF
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        # Title
        title_style = ParagraphStyle('Title', parent=styles['Title'], fontSize=18, textColor=colors.HexColor('#0b3d91'))
        elements.append(Paragraph(f"Monthly Pollution Report", title_style))
        elements.append(Paragraph(f"{month_names[month]} {year}", styles['Heading2']))
        elements.append(Spacer(1, 0.3 * inch))

        # Section 1: AQI Summary
        elements.append(Paragraph("1. AQI Summary", styles['Heading3']))
        if aqi_data and aqi_data['avg_aqi']:
            aqi_table_data = [
                ['Metric', 'Value'],
                ['Average AQI', str(aqi_data['avg_aqi'] or 'N/A')],
                ['Maximum AQI', str(aqi_data['max_aqi'] or 'N/A')],
                ['Minimum AQI', str(aqi_data['min_aqi'] or 'N/A')],
                ['Avg PM2.5', str(aqi_data['avg_pm25'] or 'N/A')],
                ['Avg PM10', str(aqi_data['avg_pm10'] or 'N/A')],
                ['Avg CO', str(aqi_data['avg_co'] or 'N/A')],
                ['Avg O3', str(aqi_data['avg_o3'] or 'N/A')],
            ]
            t = Table(aqi_table_data, colWidths=[2.5 * inch, 2.5 * inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3d91')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]))
            elements.append(t)
        else:
            elements.append(Paragraph("No pollution data available for this month.", styles['Normal']))
        elements.append(Spacer(1, 0.3 * inch))

        # Section 2: Complaint Statistics
        elements.append(Paragraph("2. Complaint Statistics", styles['Heading3']))
        elements.append(Paragraph(f"Total Complaints: {total_complaints}", styles['Normal']))
        if complaint_stats:
            comp_table_data = [['Status', 'Count']]
            for cs in complaint_stats:
                comp_table_data.append([cs['status'], str(cs['count'])])
            t2 = Table(comp_table_data, colWidths=[2.5 * inch, 2.5 * inch])
            t2.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#6f42c1')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]))
            elements.append(t2)
        elements.append(Spacer(1, 0.3 * inch))

        # Section 3: Industry Violations
        elements.append(Paragraph("3. Industry Violations (Notices Issued)", styles['Heading3']))
        if violations:
            viol_table_data = [['Industry Name', 'Notices Issued']]
            for v in violations:
                viol_table_data.append([v['name'], str(v['notice_count'])])
            t3 = Table(viol_table_data, colWidths=[3 * inch, 2 * inch])
            t3.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dc3545')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
            ]))
            elements.append(t3)
        else:
            elements.append(Paragraph("No industry violations recorded this month.", styles['Normal']))

        # Footer
        elements.append(Spacer(1, 0.5 * inch))
        elements.append(Paragraph(f"Generated on: {datetime.now().strftime('%d %B %Y, %I:%M %p')}", styles['Normal']))
        elements.append(Paragraph("Smart Pollution Monitoring & Complaint Management System", styles['Normal']))

        # Build the PDF
        doc.build(elements)

        # Save report record in database
        relative_path = f"reports/{filename}"
        cursor.execute(
            "INSERT INTO Report (month, year, generated_by, file_path) VALUES (%s, %s, %s, %s)",
            (month, year, session['user_id'], relative_path)
        )
        conn.commit()
        cursor.close()
        conn.close()

        flash(f"Report for {month_names[month]} {year} generated successfully.", "success")
        return redirect(url_for('admin_reports'))

    except ImportError:
        cursor.close()
        conn.close()
        flash("ReportLab is not installed. Run: pip install reportlab", "danger")
        return redirect(url_for('admin_reports'))
    except Exception as e:
        cursor.close()
        conn.close()
        flash(f"Error generating report: {str(e)}", "danger")
        return redirect(url_for('admin_reports'))


# Keep old routes for backward compatibility
@app.route('/approve_industry/<int:industry_id>')
def approve_industry(industry_id):
    """Legacy route - redirects to new admin route."""
    return redirect(url_for('admin_approve_industry', industry_id=industry_id))


@app.route('/resolve_complaint/<int:complaint_id>')
def resolve_complaint(complaint_id):
    """Legacy route - marks complaint as resolved."""
    if 'role' not in session or session['role'] != 'Admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Complaint SET status='Resolved' WHERE complaint_id=%s", (complaint_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Complaint marked as resolved.", "success")
    return redirect(url_for('admin_dashboard'))


# ==============================================================
# INDUSTRY DASHBOARD
# ==============================================================
@app.route('/industry_dashboard', methods=['GET', 'POST'])
def industry_dashboard():
    """Industry user dashboard - view details and upload pollution data."""
    if 'role' not in session or session['role'] != 'Industry':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get user's industry details
    cursor.execute("SELECT * FROM Industry WHERE user_id=%s", (session['user_id'],))
    industry = cursor.fetchone()

    if request.method == 'POST' and industry:
        # Handle pollution data upload
        date = request.form['date']
        pm25 = float(request.form['pm25'])
        pm10 = float(request.form['pm10'])
        so2_val = request.form.get('so2', '')
        nox_val = request.form.get('nox', '')
        so2 = float(so2_val) if so2_val else 0.0
        nox = float(nox_val) if nox_val else 0.0

        # Simple AQI calculation for demonstration
        aqi = max(pm25 * 1.5, pm10 * 1.2)

        cursor.execute(
            "INSERT INTO PollutionData (date, PM2_5, PM10, SO2, NOx, AQI, industry_id) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (date, pm25, pm10, so2, nox, aqi, industry['industry_id'])
        )
        conn.commit()
        flash("Pollution data reported successfully.", "success")

    # Get history
    history = []
    if industry:
        cursor.execute("SELECT * FROM PollutionData WHERE industry_id=%s ORDER BY date DESC LIMIT 10",
                        (industry['industry_id'],))
        history = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('industry_dashboard.html', industry=industry, history=history)


# ==============================================================
# CITIZEN DASHBOARD
# ==============================================================
@app.route('/citizen_dashboard', methods=['GET', 'POST'])
def citizen_dashboard():
    """Citizen user dashboard - file complaints and view status."""
    if 'role' not in session or session['role'] != 'Citizen':
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        description = request.form['description']
        location = request.form.get('location', '').strip()

        # Handle file upload
        image_path = None
        if 'image' in request.files:
            file = request.files['image']
            if file.filename != '':
                filename = f"user_{session['user_id']}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
                filepath = os.path.join('static', 'images', 'complaints')
                if not os.path.exists(filepath):
                    os.makedirs(filepath)
                file.save(os.path.join(filepath, filename))
                image_path = f"images/complaints/{filename}"

        cursor.execute(
            "INSERT INTO Complaint (description, location, image_path, user_id) VALUES (%s, %s, %s, %s)",
            (description, location or None, image_path, session['user_id'])
        )
        conn.commit()
        flash("Complaint submitted successfully.", "success")

    # Get user's complaints
    cursor.execute("SELECT * FROM Complaint WHERE user_id=%s ORDER BY created_at DESC", (session['user_id'],))
    complaints = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('citizen_dashboard.html', complaints=complaints)


# ==============================================================
# RUN THE APP
# ==============================================================
if __name__ == "__main__":
    # Ensure required directories exist
    os.makedirs(os.path.join('static', 'images', 'complaints'), exist_ok=True)
    os.makedirs(os.path.join('static', 'reports'), exist_ok=True)
    app.run(debug=True)