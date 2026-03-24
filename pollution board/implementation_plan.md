# Admin Module – Implementation Plan

## Overview

Build out the complete Admin Module for the **Smart Pollution Monitoring and Complaint Management System**. The existing codebase has a basic [admin_dashboard.html](file:///d:/project%20yash/pollution%20board/templates/admin_dashboard.html), login/register, and simple approve/resolve routes. This plan expands it into a full-featured admin panel with 6 sub-modules.

## Proposed Changes

### Database Schema Updates

#### [MODIFY] [database.sql](file:///d:/project%20yash/pollution%20board/database.sql)

Add two new tables and a `location` column to `Complaint`:

- **`Notice`** – `notice_id`, `message`, `issue_date`, `industry_id` (FK → Industry), `admin_id` (FK → Users)
- **`Report`** – `report_id`, `month`, `year`, `generated_by` (FK → Users), `file_path`
- Add `CO` and `O3` columns to `PollutionData` (user spec requires them)
- Add `location` column to `Complaint` table

A migration SQL script (`migration_admin_module.sql`) will be created for existing databases.

---

### Backend (Flask)

#### [MODIFY] [app.py](file:///d:/project%20yash/pollution%20board/app.py)

**Refactor existing routes** and add new ones:

| Route | Method | Purpose |
|---|---|---|
| `/admin/dashboard` | GET | Enhanced dashboard with 5 stat cards |
| `/admin/industries` | GET | List all industries with status |
| `/admin/approve_industry/<id>` | GET | Approve an industry |
| `/admin/reject_industry/<id>` | GET | Reject an industry |
| `/admin/complaints` | GET | List all complaints with citizen names |
| `/admin/update_complaint_status/<id>` | POST | Change complaint status |
| `/admin/pollution` | GET | Pollution monitoring dashboard |
| `/admin/issue_notice` | GET/POST | Issue notice to an industry |
| `/admin/notices` | GET | View all issued notices |
| `/admin/reports` | GET | Report generation page |
| `/admin/generate_report` | POST | Generate PDF report via ReportLab |

- Import `reportlab` for PDF generation.
- Keep existing `/admin_dashboard` route as redirect to `/admin/dashboard` for backward compatibility.
- All admin routes will check `session['role'] == 'Admin'`.

---

### Frontend (Templates)

#### [MODIFY] [admin_dashboard.html](file:///d:/project%20yash/pollution%20board/templates/admin_dashboard.html)

Complete rewrite with:
- 5 stat cards (Total Industries, Pending Approvals, Total Complaints, Resolved Complaints, Current AQI)
- Full sidebar navigation with links to all admin pages
- Quick-view tables for pending industries and recent complaints
- Professional styling with icons

#### [NEW] [manage_industries.html](file:///d:/project%20yash/pollution%20board/templates/manage_industries.html)

Full industry management table with Approve/Reject buttons, search, and status badges.

#### [NEW] [admin_complaints.html](file:///d:/project%20yash/pollution%20board/templates/admin_complaints.html)

All complaints table with citizen name, image preview, status dropdown for updates.

#### [NEW] [pollution_dashboard.html](file:///d:/project%20yash/pollution%20board/templates/pollution_dashboard.html)

AQI data cards + Chart.js line graphs for PM2.5 and PM10 trends.

#### [NEW] [issue_notice.html](file:///d:/project%20yash/pollution%20board/templates/issue_notice.html)

Form to select industry and write notice. Table of past notices below.

#### [NEW] [reports.html](file:///d:/project%20yash/pollution%20board/templates/reports.html)

Month/Year selector form. Lists previously generated reports with download links.

#### [NEW] [admin_base.html](file:///d:/project%20yash/pollution%20board/templates/admin_base.html)

A shared base template with the sidebar and navbar to avoid code duplication across all admin pages.

---

### Styling

#### [MODIFY] [style.css](file:///d:/project%20yash/pollution%20board/static/css/style.css)

Add styles for:
- Admin sidebar (active states, hover, icons)
- Stat cards with gradient backgrounds
- Status badges
- Chart containers
- Table responsive styling
- Print-friendly report styles

---

### Migration Script

#### [NEW] [migration_admin_module.sql](file:///d:/project%20yash/pollution%20board/migration_admin_module.sql)

SQL script to apply schema changes to an existing database without dropping existing data.

---

## Verification Plan

### Manual Verification (by User)

1. **Run the migration**: Execute `migration_admin_module.sql` against MySQL  
2. **Install ReportLab**: `pip install reportlab`  
3. **Start Flask**: `python app.py`  
4. **Login as Admin** (`admin@example.com` / `admin123`)  
5. **Test each page**:
   - Dashboard loads with stats → `/admin/dashboard`
   - Industry list shows all industries → `/admin/industries`
   - Approve/Reject buttons work
   - Complaints list shows all complaints → `/admin/complaints`
   - Status dropdown updates complaint status
   - Pollution dashboard shows charts → `/admin/pollution`
   - Issue notice form submits → `/admin/issue_notice`
   - Report generation downloads PDF → `/admin/reports`
6. **Sidebar navigation** works from every page
