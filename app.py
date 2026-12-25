#!/usr/bin/env python3
import hashlib
import hmac
import html
import json
import os
import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone
from http import cookies
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server


STUDENTS = ("Yash", "Shivesh", "Yasir")
DB_PATH = os.environ.get("ATTENDANCE_DB", "attendance.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
PAGES_ORIGIN = os.environ.get("PAGES_ORIGIN", "https://oshiveshkumar-debug.github.io")
SESSION_TTL = timedelta(hours=8)
INDIA_TZ = timezone(timedelta(hours=5, minutes=30))
STATUS_TEXT = {
    204: "No Content",
    200: "OK",
    303: "See Other",
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    500: "Internal Server Error",
    503: "Service Unavailable",
}


def initialize_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS attendance (
                attendance_date TEXT NOT NULL,
                student TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('present', 'absent')),
                PRIMARY KEY (attendance_date, student)
            )"""
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                csrf_token TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )"""
        )


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def today_in_india():
    return datetime.now(INDIA_TZ).date().isoformat()


def page(title, content):
    return f"""<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f5f7fb">
  <title>{html.escape(title)} · Piyush · Siksha Dham Institute</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <style>
    :root {{ color-scheme: light; --ink:#192438; --muted:#758198; --blue:#3858d6; --line:#e6eaf1; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; min-height:100vh; background:#f5f7fb; color:var(--ink); font-family:"DM Sans",sans-serif; }}
    .topbar {{ background:#fff; border-bottom:1px solid var(--line); }}
    .topbar-inner {{ max-width:1100px; margin:auto; padding:18px 24px; display:flex; align-items:center; gap:17px; }}
    .brand-mark {{ width:66px; height:66px; flex:none; border-radius:16px; object-fit:cover; object-position:center; }}
    .brand {{ font:800 21px Manrope,sans-serif; letter-spacing:-.4px; }}
    .brand small {{ display:block; font:500 13px "DM Sans",sans-serif; color:var(--muted); letter-spacing:0; margin-top:4px; }}
    .address {{ margin-left:auto; color:var(--muted); font-size:13px; text-align:right; }}
    .wrap {{ max-width:1100px; margin:48px auto; padding:0 24px; }}
    .eyebrow {{ color:var(--blue); font-size:12px; font-weight:700; letter-spacing:1.2px; text-transform:uppercase; }}
    h1 {{ font:800 clamp(28px,4vw,38px) Manrope,sans-serif; letter-spacing:-1.3px; margin:9px 0 8px; }}
    .sub {{ margin:0; color:var(--muted); }}
    .card {{ background:#fff; border:1px solid var(--line); border-radius:18px; box-shadow:0 8px 26px #26375a0a; }}
    .login-card {{ max-width:440px; margin:52px auto; padding:34px; }}
    label {{ display:block; color:#4d5a70; font-size:13px; font-weight:700; margin:18px 0 8px; }}
    input, select {{ width:100%; min-height:46px; border:1px solid #dfe4ed; border-radius:10px; padding:0 13px; color:var(--ink); font:inherit; background:#fff; }}
    input:focus,select:focus {{ outline:3px solid #3858d625; border-color:var(--blue); }}
    button {{ border:0; border-radius:10px; min-height:44px; padding:0 17px; color:white; background:var(--blue); font:700 14px "DM Sans",sans-serif; cursor:pointer; }}
    button:hover {{ background:#2e49bb; }}
    .full {{ width:100%; margin-top:22px; }}
    .error {{ color:#a62e3b; background:#fff0f1; border-radius:9px; padding:11px 13px; margin:18px 0 0; font-size:14px; }}
    .teacher {{ background:#edf1ff; color:#3149b3; border-radius:999px; padding:9px 13px; font-size:13px; font-weight:700; }}
    .headrow {{ display:flex; justify-content:space-between; align-items:flex-start; gap:20px; margin-bottom:28px; }}
    .toolbar {{ display:flex; gap:10px; align-items:end; flex-wrap:wrap; }}
    .toolbar label {{ margin:0 0 7px; }}
    .toolbar input {{ width:190px; }}
    .page-nav {{ display:flex; gap:10px; margin:0 0 20px; }}
    .page-nav a {{ text-decoration:none; color:#53617a; background:#fff; border:1px solid var(--line); border-radius:10px; padding:10px 14px; font-weight:700; font-size:13px; }}
    .page-nav a.active {{ color:#fff; background:var(--blue); border-color:var(--blue); }}
    .stats {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin:22px 0; }}
    .stat {{ padding:19px 21px; }}
    .stat span {{ display:block; color:var(--muted); font-size:13px; }}
    .stat strong {{ display:block; font:800 26px Manrope,sans-serif; margin-top:7px; }}
    .table-card {{ overflow:hidden; }}
    .table-title {{ padding:19px 22px; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; align-items:center; }}
    .table-title h2 {{ margin:0; font:700 16px Manrope,sans-serif; }}
    table {{ width:100%; border-collapse:collapse; }}
    th,td {{ text-align:left; padding:15px 22px; border-bottom:1px solid #eff1f5; font-size:14px; }}
    th {{ color:var(--muted); font-size:12px; font-weight:700; }}
    tbody tr:last-child td {{ border-bottom:0; }}
    .student-cell {{ display:flex; align-items:center; gap:12px; }}
    .student-avatar {{ width:38px; height:38px; border-radius:12px; display:grid; place-items:center; background:#f2e7d6; color:#68451e; font:800 15px Manrope,sans-serif; }}
    .name {{ font-weight:700; font-size:15px; }}
    .badge {{ display:inline-flex; align-items:center; gap:7px; border-radius:99px; padding:6px 10px; font-size:12px; font-weight:700; }}
    .present {{ color:#16734c; background:#e9f8f0; }}
    .absent {{ color:#a5414b; background:#fff0f1; }}
    .unset {{ color:#69758a; background:#f0f2f6; }}
    .badge:before {{ content:""; width:6px; height:6px; border-radius:50%; background:currentColor; }}
    .actions {{ display:flex; align-items:center; justify-content:flex-start; gap:8px; }}
    .mark-form {{ margin:0; }}
    .mark-button {{ min-height:38px; padding:0 12px; font-size:12px; }}
    .mark-present {{ background:#e9f8f0; color:#16734c; }}
    .mark-present:hover {{ background:#d8f1e4; }}
    .mark-absent {{ background:#fff0f1; color:#a5414b; }}
    .mark-absent:hover {{ background:#ffe0e3; }}
    .mark-button.is-current {{ box-shadow:inset 0 0 0 2px currentColor; }}
    .report-summary {{ margin-top:22px; }}
    .report-table {{ margin-top:22px; }}
    .rate {{ color:#16734c; font-weight:800; }}
    .history-empty {{ text-align:center; color:var(--muted); padding:28px; }}
    .logout {{ color:#566176; background:#f0f2f6; }}
    .logout:hover {{ background:#e4e8f0; }}
    .help {{ color:var(--muted); font-size:12px; line-height:1.6; margin-top:14px; }}
    @media(max-width:650px) {{
      .wrap {{ margin:32px auto; padding:0 15px; }} .topbar-inner {{ padding:13px 16px; gap:12px; }}
      .brand-mark {{ width:54px; height:54px; }} .brand {{ font-size:17px; }} .brand small {{ font-size:11px; }}
      .address {{ max-width:110px; font-size:11px; }}
      .headrow {{ display:block; }} .teacher {{ display:inline-block; margin-top:16px; }}
      .stats {{ gap:8px; }} .stat {{ padding:14px 12px; }} .stat strong {{ font-size:22px; }}
      th,td {{ padding:13px 10px; }}
      .table-title {{ padding:16px; }} .login-card {{ margin:35px auto; padding:25px; }}
      .table-card {{ overflow-x:auto; }}
      table,tbody,tr,td {{ display:block; width:100%; }}
      thead {{ display:none; }}
      tbody tr {{ padding:8px 0; border-bottom:1px solid var(--line); }}
      tbody tr:last-child {{ border-bottom:0; }}
      th,td {{ border:0; padding:7px 16px; }}
      td:nth-child(1):before {{ content:"Student"; display:block; color:var(--muted); font-size:11px; margin-bottom:3px; }}
      td:nth-child(2):before {{ content:"Status"; display:block; color:var(--muted); font-size:11px; margin-bottom:5px; }}
      td:nth-child(3):before {{ content:"Mark attendance"; display:block; color:var(--muted); font-size:11px; margin-bottom:7px; }}
    }}
  </style>
</head>
<body>
  <header class="topbar"><div class="topbar-inner">
    <img class="brand-mark" src="/static/siksha-dham-banner.png?v=3" alt="Siksha Dham Institute logo">
    <div class="brand">Piyush · Siksha Dham Institute<small>Online Attendance · Piyush Sir</small></div>
    <div class="address">Shiv Mandir, Majhuaan</div>
  </div></header>
  {content}
</body>
</html>"""


def login_page(error=""):
    error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
    return page(
        "Admin Login",
        f"""<main class="wrap"><section class="card login-card">
          <div class="eyebrow">Admin portal</div><h1>Welcome back</h1>
          <p class="sub">Piyush Sir ke attendance dashboard mein login karein.</p>
          {error_html}
          <form method="post" action="/login">
            <label for="password">Admin password</label>
            <input id="password" name="password" type="password" autocomplete="current-password" required autofocus>
            <button class="full" type="submit">Login to attendance</button>
          </form>
          <p class="help">Admin password server par private environment setting mein rakha jata hai.</p>
        </section></main>""",
    )


def dashboard(selected_date, csrf_token, notice=""):
    with sqlite3.connect(DB_PATH) as db:
        records = dict(db.execute(
            "SELECT student, status FROM attendance WHERE attendance_date = ?",
            (selected_date,),
        ).fetchall())
    present_count = sum(records.get(student) == "present" for student in STUDENTS)
    absent_count = sum(records.get(student) == "absent" for student in STUDENTS)
    not_marked_count = len(STUDENTS) - present_count - absent_count
    rows = []
    for student in STUDENTS:
        status = records.get(student)
        label = {"present": "Present", "absent": "Absent"}.get(status, "Not marked")
        badge = status or "unset"
        mark_buttons = []
        for value, button_label, color in (
            ("present", "Present", "mark-present"),
            ("absent", "Absent", "mark-absent"),
        ):
            current = " is-current" if status == value else ""
            mark_buttons.append(f"""<form method="post" action="/attendance" class="mark-form">
              <input type="hidden" name="csrf" value="{html.escape(csrf_token)}">
              <input type="hidden" name="date" value="{html.escape(selected_date)}">
              <input type="hidden" name="student" value="{html.escape(student)}">
              <input type="hidden" name="status" value="{value}">
              <button class="mark-button {color}{current}" type="submit">{button_label}</button>
            </form>""")
        rows.append(f"""<tr><td><div class="student-cell">
          <span class="student-avatar">{html.escape(student[0])}</span>
          <span class="name">{html.escape(student)}</span></div></td>
          <td><span class="badge {badge}">{label}</span></td>
          <td><div class="actions">{''.join(mark_buttons)}</div></td></tr>""")
    message = (
        '<p class="error" style="color:#16734c;background:#e9f8f0">'
        + html.escape(notice)
        + "</p>"
        if notice
        else ""
    )
    return page(
        "Attendance",
        f"""<main class="wrap">
          <div class="headrow"><div><div class="eyebrow">Attendance management</div>
            <h1>Daily attendance</h1><p class="sub">Students ki rozana attendance yahan mark karein.</p>
          </div><span class="teacher">Class teacher · Piyush Sir</span></div>
          <nav class="page-nav"><a class="active" href="/">Mark attendance</a><a href="/reports">Previous attendance</a></nav>
          <div class="toolbar"><form method="get" action="/" class="toolbar">
            <div><label for="date">Attendance date</label><input id="date" name="date" type="date" value="{html.escape(selected_date)}" required></div>
            <button type="submit">View date</button>
          </form><form method="post" action="/logout">
            <input type="hidden" name="csrf" value="{html.escape(csrf_token)}">
            <button type="submit" class="logout">Logout</button>
          </form></div>
          {message}
          <section class="stats">
            <div class="card stat"><span>Present</span><strong>{present_count}</strong></div>
            <div class="card stat"><span>Absent</span><strong>{absent_count}</strong></div>
            <div class="card stat"><span>Not marked</span><strong>{not_marked_count}</strong></div>
          </section>
          <section class="card table-card"><div class="table-title"><h2>Student list</h2><span class="sub">{len(STUDENTS)} students</span></div>
            <table><thead><tr><th>Student</th><th>Status</th><th>Update attendance</th></tr></thead>
            <tbody>{''.join(rows)}</tbody></table>
          </section>
        </main>""",
    )


def valid_month(value):
    try:
        return datetime.strptime(value, "%Y-%m").strftime("%Y-%m") == value
    except (TypeError, ValueError):
        return False


def valid_year(value):
    return value.isdigit() and len(value) == 4 and 2000 <= int(value) <= 9998


def reports_page(period, value, csrf_token):
    if period == "month":
        start = datetime.strptime(value, "%Y-%m").date()
        if start.month == 12:
            end = date(start.year + 1, 1, 1)
        else:
            end = date(start.year, start.month + 1, 1)
        with sqlite3.connect(DB_PATH) as db:
            records = db.execute(
                """SELECT attendance_date, student, status FROM attendance
                   WHERE attendance_date >= ? AND attendance_date < ?
                   ORDER BY attendance_date DESC, student""",
                (start.isoformat(), end.isoformat()),
            ).fetchall()
        totals = {student: {"present": 0, "absent": 0} for student in STUDENTS}
        by_date = {}
        for attendance_date, student, status in records:
            totals[student][status] += 1
            by_date.setdefault(attendance_date, {})[student] = status
        present_total = sum(item["present"] for item in totals.values())
        absent_total = sum(item["absent"] for item in totals.values())
        summary_rows = []
        for student in STUDENTS:
            present = totals[student]["present"]
            absent = totals[student]["absent"]
            marked = present + absent
            rate = f"{present / marked:.0%}" if marked else "—"
            summary_rows.append(
                f"""<tr><td class="name">{html.escape(student)}</td>
                <td>{present}</td><td>{absent}</td><td class="rate">{rate}</td></tr>"""
            )
        day_rows = []
        for attendance_date, day_statuses in by_date.items():
            cells = []
            for student in STUDENTS:
                status = day_statuses.get(student)
                label = {"present": "Present", "absent": "Absent"}.get(status, "—")
                badge = status or "unset"
                cells.append(f'<td><span class="badge {badge}">{label}</span></td>')
            formatted_date = date.fromisoformat(attendance_date).strftime("%d %b %Y")
            day_rows.append(
                f'<tr><td>{formatted_date}</td>{"".join(cells)}</tr>'
            )
        if not day_rows:
            day_rows.append('<tr><td class="history-empty" colspan="4">No attendance recorded for this month.</td></tr>')
        month_label = start.strftime("%B %Y")
        selected_month = html.escape(value)
        selected_year = html.escape(value[:4])
        nav_month = f"/reports?period=month&month={selected_month}"
        nav_year = f"/reports?period=year&year={selected_year}"
        content = f"""<main class="wrap">
          <div class="headrow"><div><div class="eyebrow">Attendance history</div>
            <h1>Monthly report</h1><p class="sub">Student-wise monthly attendance aur daily record.</p>
          </div><span class="teacher">Class teacher · Piyush Sir</span></div>
          <nav class="page-nav"><a href="/">Mark attendance</a><a class="active" href="/reports">Previous attendance</a></nav>
          <div class="page-nav"><a class="active" href="{nav_month}">Monthly</a><a href="{nav_year}">Yearly</a></div>
          <form method="get" action="/reports" class="toolbar">
            <input type="hidden" name="period" value="month">
            <div><label for="month">Select month</label><input id="month" name="month" type="month" value="{selected_month}" required></div>
            <button type="submit">View month</button>
          </form>
          <section class="stats report-summary">
            <div class="card stat"><span>Days with attendance</span><strong>{len(by_date)}</strong></div>
            <div class="card stat"><span>Present marks</span><strong>{present_total}</strong></div>
            <div class="card stat"><span>Absent marks</span><strong>{absent_total}</strong></div>
          </section>
          <section class="card table-card report-table">
            <div class="table-title"><h2>Student summary · {month_label}</h2><span class="sub">Rate from marked days</span></div>
            <table><thead><tr><th>Student</th><th>Present</th><th>Absent</th><th>Attendance rate</th></tr></thead>
            <tbody>{''.join(summary_rows)}</tbody></table>
          </section>
          <section class="card table-card report-table">
            <div class="table-title"><h2>Attendance by day</h2><span class="sub">{len(by_date)} days</span></div>
            <table><thead><tr><th>Date</th>{''.join(f'<th>{html.escape(student)}</th>' for student in STUDENTS)}</tr></thead>
            <tbody>{''.join(day_rows)}</tbody></table>
          </section>
        </main>"""
        return page("Monthly report", content)

    start = date(int(value), 1, 1)
    end = date(int(value) + 1, 1, 1)
    with sqlite3.connect(DB_PATH) as db:
        records = db.execute(
            """SELECT attendance_date, student, status FROM attendance
               WHERE attendance_date >= ? AND attendance_date < ?
               ORDER BY attendance_date""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    totals = {student: {"present": 0, "absent": 0} for student in STUDENTS}
    monthly_totals = {
        month: {student: {"present": 0, "absent": 0} for student in STUDENTS}
        for month in range(1, 13)
    }
    recorded_days = set()
    for attendance_date, student, status in records:
        month = date.fromisoformat(attendance_date).month
        totals[student][status] += 1
        monthly_totals[month][student][status] += 1
        recorded_days.add(attendance_date)
    present_total = sum(item["present"] for item in totals.values())
    absent_total = sum(item["absent"] for item in totals.values())
    summary_rows = []
    for student in STUDENTS:
        present = totals[student]["present"]
        absent = totals[student]["absent"]
        marked = present + absent
        rate = f"{present / marked:.0%}" if marked else "—"
        summary_rows.append(
            f"""<tr><td class="name">{html.escape(student)}</td>
            <td>{present}</td><td>{absent}</td><td class="rate">{rate}</td></tr>"""
        )
    month_rows = []
    for month in range(1, 13):
        month_label = date(start.year, month, 1).strftime("%B")
        student_cells = []
        month_present = month_absent = 0
        for student in STUDENTS:
            present = monthly_totals[month][student]["present"]
            absent = monthly_totals[month][student]["absent"]
            month_present += present
            month_absent += absent
            student_cells.append(f"<td>{present} P · {absent} A</td>")
        month_rows.append(
            f"<tr><td>{month_label}</td>{''.join(student_cells)}"
            f"<td>{month_present + month_absent}</td></tr>"
        )
    selected_year = html.escape(value)
    selected_month = html.escape(today_in_india()[:7] if value == today_in_india()[:4] else value + "-01")
    nav_month = f"/reports?period=month&month={selected_month}"
    nav_year = f"/reports?period=year&year={selected_year}"
    content = f"""<main class="wrap">
      <div class="headrow"><div><div class="eyebrow">Attendance history</div>
        <h1>Yearly report</h1><p class="sub">Student-wise yearly totals aur month-by-month breakdown.</p>
      </div><span class="teacher">Class teacher · Piyush Sir</span></div>
      <nav class="page-nav"><a href="/">Mark attendance</a><a class="active" href="/reports">Previous attendance</a></nav>
      <div class="page-nav"><a href="{nav_month}">Monthly</a><a class="active" href="{nav_year}">Yearly</a></div>
      <form method="get" action="/reports" class="toolbar">
        <input type="hidden" name="period" value="year">
        <div><label for="year">Select year</label><input id="year" name="year" type="number" min="2000" max="9998" value="{selected_year}" required></div>
        <button type="submit">View year</button>
      </form>
      <section class="stats report-summary">
        <div class="card stat"><span>Days with attendance</span><strong>{len(recorded_days)}</strong></div>
        <div class="card stat"><span>Present marks</span><strong>{present_total}</strong></div>
        <div class="card stat"><span>Absent marks</span><strong>{absent_total}</strong></div>
      </section>
      <section class="card table-card report-table">
        <div class="table-title"><h2>Student summary · {selected_year}</h2><span class="sub">Rate from marked days</span></div>
        <table><thead><tr><th>Student</th><th>Present</th><th>Absent</th><th>Attendance rate</th></tr></thead>
        <tbody>{''.join(summary_rows)}</tbody></table>
      </section>
      <section class="card table-card report-table">
        <div class="table-title"><h2>Month-by-month</h2><span class="sub">{selected_year}</span></div>
        <table><thead><tr><th>Month</th>{''.join(f'<th>{html.escape(student)} (P/A)</th>' for student in STUDENTS)}<th>Total marks</th></tr></thead>
        <tbody>{''.join(month_rows)}</tbody></table>
      </section>
    </main>"""
    return page("Yearly report", content)


def session_token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def session_for_token(token):
    if not token:
        return None, None
    token_hash = session_token_hash(token)
    with sqlite3.connect(DB_PATH) as db:
        row = db.execute(
            "SELECT csrf_token, expires_at FROM sessions WHERE token_hash = ?",
            (token_hash,),
        ).fetchone()
        if not row:
            return None, None
        if datetime.fromisoformat(row[1]) <= datetime.now(timezone.utc):
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
            return None, None
    return token, {"csrf": row[0]}


def get_session(environ):
    jar = cookies.SimpleCookie(environ.get("HTTP_COOKIE", ""))
    morsel = jar.get("sd_session")
    return session_for_token(morsel.value if morsel else "")


def get_bearer_session(environ):
    authorization = environ.get("HTTP_AUTHORIZATION", "")
    if not authorization.startswith("Bearer "):
        return None, None
    return session_for_token(authorization[7:])


def create_session():
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + SESSION_TTL).isoformat()
    with sqlite3.connect(DB_PATH) as db:
        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (datetime.now(timezone.utc).isoformat(),))
        db.execute(
            "INSERT INTO sessions (token_hash, csrf_token, expires_at) VALUES (?, ?, ?)",
            (session_token_hash(token), csrf_token, expires_at),
        )
    return token, csrf_token


def respond(start_response, status, body=b"", content_type="text/html; charset=utf-8", headers=()):
    body_bytes = body if isinstance(body, bytes) else body.encode("utf-8")
    response_headers = [
        ("Content-Type", content_type),
        ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"),
        ("Referrer-Policy", "same-origin"),
    ]
    response_headers.extend(headers)
    start_response(f"{status} {STATUS_TEXT[status]}", response_headers)
    return [body_bytes]


def parse_form(environ):
    try:
        size = int(environ.get("CONTENT_LENGTH") or "0")
    except ValueError:
        return None
    if size < 0 or size > 10000:
        return None
    raw = environ["wsgi.input"].read(size).decode("utf-8", "replace")
    return parse_qs(raw, keep_blank_values=True)


def first(form, key):
    return form.get(key, [""])[0]


def parse_json_body(environ):
    try:
        size = int(environ.get("CONTENT_LENGTH") or "0")
    except ValueError:
        return None
    if size < 0 or size > 10000:
        return None
    try:
        value = json.loads(environ["wsgi.input"].read(size).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def api_headers(environ):
    origin = environ.get("HTTP_ORIGIN", "")
    if origin != PAGES_ORIGIN:
        return ()
    return (
        ("Access-Control-Allow-Origin", PAGES_ORIGIN),
        ("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
        ("Access-Control-Allow-Headers", "Authorization, Content-Type"),
        ("Vary", "Origin"),
    )


def api_response(start_response, environ, status, payload):
    return respond(
        start_response,
        status,
        json.dumps(payload, ensure_ascii=False),
        "application/json; charset=utf-8",
        api_headers(environ),
    )


def api_report(period, value):
    if period == "month":
        start = datetime.strptime(value, "%Y-%m").date()
        end = date(start.year + 1, 1, 1) if start.month == 12 else date(start.year, start.month + 1, 1)
        with sqlite3.connect(DB_PATH) as db:
            records = db.execute(
                """SELECT attendance_date, student, status FROM attendance
                   WHERE attendance_date >= ? AND attendance_date < ?
                   ORDER BY attendance_date DESC, student""",
                (start.isoformat(), end.isoformat()),
            ).fetchall()
        totals = {student: {"present": 0, "absent": 0} for student in STUDENTS}
        by_date = {}
        for attendance_date, student, status in records:
            totals[student][status] += 1
            by_date.setdefault(attendance_date, {})[student] = status
        days = [
            {
                "date": attendance_date,
                "students": {student: day.get(student) for student in STUDENTS},
            }
            for attendance_date, day in by_date.items()
        ]
        return {
            "period": "month",
            "value": value,
            "days_with_attendance": len(by_date),
            "totals": totals,
            "days": days,
        }

    start = date(int(value), 1, 1)
    end = date(int(value) + 1, 1, 1)
    with sqlite3.connect(DB_PATH) as db:
        records = db.execute(
            """SELECT attendance_date, student, status FROM attendance
               WHERE attendance_date >= ? AND attendance_date < ?
               ORDER BY attendance_date""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
    totals = {student: {"present": 0, "absent": 0} for student in STUDENTS}
    monthly_totals = {
        month: {student: {"present": 0, "absent": 0} for student in STUDENTS}
        for month in range(1, 13)
    }
    recorded_days = set()
    for attendance_date, student, status in records:
        month = date.fromisoformat(attendance_date).month
        totals[student][status] += 1
        monthly_totals[month][student][status] += 1
        recorded_days.add(attendance_date)
    months = []
    for month in range(1, 13):
        students = monthly_totals[month]
        months.append({
            "month": date(start.year, month, 1).strftime("%B"),
            "students": students,
            "present": sum(item["present"] for item in students.values()),
            "absent": sum(item["absent"] for item in students.values()),
        })
    return {
        "period": "year",
        "value": value,
        "days_with_attendance": len(recorded_days),
        "totals": totals,
        "months": months,
    }


def api_application(environ, start_response, method, path):
    headers = api_headers(environ)
    if method == "OPTIONS":
        if not headers:
            return api_response(start_response, environ, 403, {"error": "Origin not allowed."})
        return respond(start_response, 204, headers=headers)
    if method not in ("GET", "POST"):
        return api_response(start_response, environ, 405, {"error": "Method not allowed."})
    if len(ADMIN_PASSWORD) < 12:
        return api_response(start_response, environ, 503, {"error": "Admin password is not configured."})

    if path == "/api/login" and method == "POST":
        body = parse_json_body(environ)
        if body is None:
            return api_response(start_response, environ, 400, {"error": "Invalid JSON request."})
        password = body.get("password")
        if not isinstance(password, str) or not hmac.compare_digest(
            password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8")
        ):
            return api_response(start_response, environ, 401, {"error": "Incorrect admin password."})
        token, _ = create_session()
        return api_response(start_response, environ, 200, {"token": token})

    token, session = get_bearer_session(environ)
    if not session:
        return api_response(start_response, environ, 401, {"error": "Please log in again."})

    if path == "/api/logout" and method == "POST":
        with sqlite3.connect(DB_PATH) as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (session_token_hash(token),))
        return api_response(start_response, environ, 200, {"ok": True})

    if path == "/api/attendance" and method == "GET":
        query = parse_qs(environ.get("QUERY_STRING", ""))
        selected_date = query.get("date", [today_in_india()])[0]
        if not valid_date(selected_date):
            return api_response(start_response, environ, 400, {"error": "Invalid attendance date."})
        with sqlite3.connect(DB_PATH) as db:
            records = dict(db.execute(
                "SELECT student, status FROM attendance WHERE attendance_date = ?",
                (selected_date,),
            ).fetchall())
        return api_response(
            start_response,
            environ,
            200,
            {
                "date": selected_date,
                "students": [{"name": student, "status": records.get(student)} for student in STUDENTS],
            },
        )

    if path == "/api/attendance" and method == "POST":
        body = parse_json_body(environ)
        if body is None:
            return api_response(start_response, environ, 400, {"error": "Invalid JSON request."})
        selected_date = body.get("date")
        student = body.get("student")
        status = body.get("status")
        if not valid_date(selected_date) or student not in STUDENTS or status not in ("present", "absent"):
            return api_response(start_response, environ, 400, {"error": "Invalid attendance details."})
        with sqlite3.connect(DB_PATH) as db:
            db.execute(
                """INSERT INTO attendance (attendance_date, student, status) VALUES (?, ?, ?)
                   ON CONFLICT(attendance_date, student) DO UPDATE SET status = excluded.status""",
                (selected_date, student, status),
            )
        return api_response(start_response, environ, 200, {"ok": True})

    if path == "/api/reports" and method == "GET":
        query = parse_qs(environ.get("QUERY_STRING", ""))
        period = query.get("period", ["month"])[0]
        if period == "year":
            value = query.get("year", [today_in_india()[:4]])[0]
            if not valid_year(value):
                return api_response(start_response, environ, 400, {"error": "Invalid report year."})
        elif period == "month":
            value = query.get("month", [today_in_india()[:7]])[0]
            if not valid_month(value):
                return api_response(start_response, environ, 400, {"error": "Invalid report month."})
        else:
            return api_response(start_response, environ, 400, {"error": "Choose month or year."})
        return api_response(start_response, environ, 200, api_report(period, value))

    return api_response(start_response, environ, 404, {"error": "API route not found."})


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/")

    if path.startswith("/api/"):
        return api_application(environ, start_response, method, path)

    if method == "GET" and path == "/static/siksha-dham-banner.png":
        image_path = Path(__file__).parent / "static" / "siksha-dham-banner.png"
        try:
            image = image_path.read_bytes()
        except OSError:
            return respond(start_response, 500, page(
                "Banner unavailable",
                '<main class="wrap"><h1>Institute banner unavailable</h1></main>',
            ))
        return respond(
            start_response,
            200,
            image,
            "image/png",
            (("Cache-Control", "public, max-age=86400"),),
        )

    if len(ADMIN_PASSWORD) < 12:
        return respond(start_response, 503, page(
            "Setup required",
            '<main class="wrap"><h1>Admin password setup required</h1></main>',
        ))

    if method not in ("GET", "POST"):
        return respond(start_response, 405, page(
            "Method not allowed",
            '<main class="wrap"><h1>Method not allowed</h1></main>',
        ), headers=(("Allow", "GET, POST"),))

    if method == "GET":
        if path not in ("/", "/reports"):
            return respond(start_response, 404, page(
                "Not found",
                '<main class="wrap"><h1>Page not found</h1></main>',
            ))
        _, session = get_session(environ)
        if not session:
            return respond(start_response, 200, login_page())
        query = parse_qs(environ.get("QUERY_STRING", ""))
        if path == "/reports":
            period = query.get("period", ["month"])[0]
            if period == "year":
                selected_year = query.get("year", [today_in_india()[:4]])[0]
                if not valid_year(selected_year):
                    selected_year = today_in_india()[:4]
                return respond(
                    start_response,
                    200,
                    reports_page("year", selected_year, session["csrf"]),
                )
            selected_month = query.get("month", [today_in_india()[:7]])[0]
            if not valid_month(selected_month):
                selected_month = today_in_india()[:7]
            return respond(
                start_response,
                200,
                reports_page("month", selected_month, session["csrf"]),
            )
        selected_date = query.get("date", [today_in_india()])[0]
        if not valid_date(selected_date):
            selected_date = today_in_india()
        notice = "Attendance save ho gayi." if query.get("saved") == ["1"] else ""
        return respond(start_response, 200, dashboard(selected_date, session["csrf"], notice))

    form = parse_form(environ)
    if form is None:
        return respond(start_response, 400, page(
            "Bad request",
            '<main class="wrap"><h1>Invalid request</h1></main>',
        ))

    if path == "/login":
        provided = first(form, "password").encode("utf-8")
        expected = ADMIN_PASSWORD.encode("utf-8")
        if not hmac.compare_digest(provided, expected):
            return respond(start_response, 200, login_page("Password galat hai. Dobara koshish karein."))
        token, _ = create_session()
        secure = "; Secure" if os.environ.get("COOKIE_SECURE") == "1" else ""
        return respond(
            start_response,
            303,
            headers=(
                ("Location", "/"),
                ("Set-Cookie", f"sd_session={token}; HttpOnly; SameSite=Strict; Path=/{secure}"),
            ),
        )

    token, session = get_session(environ)
    if not session:
        return respond(start_response, 401, page(
            "Session expired",
            '<main class="wrap"><h1>Please log in again</h1><a href="/">Go to login</a></main>',
        ))
    if not hmac.compare_digest(first(form, "csrf"), session["csrf"]):
        return respond(start_response, 403, page(
            "Invalid request",
            '<main class="wrap"><h1>Request could not be verified</h1></main>',
        ))
    if path == "/logout":
        with sqlite3.connect(DB_PATH) as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (session_token_hash(token),))
        secure = "; Secure" if os.environ.get("COOKIE_SECURE") == "1" else ""
        return respond(
            start_response,
            303,
            headers=(
                ("Location", "/"),
                ("Set-Cookie", f"sd_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0{secure}"),
            ),
        )
    if path != "/attendance":
        return respond(start_response, 404, page(
            "Not found",
            '<main class="wrap"><h1>Page not found</h1></main>',
        ))

    selected_date = first(form, "date")
    student = first(form, "student")
    status = first(form, "status")
    if not valid_date(selected_date) or student not in STUDENTS or status not in ("present", "absent"):
        return respond(start_response, 400, page(
            "Invalid attendance",
            '<main class="wrap"><h1>Attendance details are invalid</h1></main>',
        ))
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """INSERT INTO attendance (attendance_date, student, status) VALUES (?, ?, ?)
               ON CONFLICT(attendance_date, student) DO UPDATE SET status = excluded.status""",
            (selected_date, student, status),
        )
    return respond(
        start_response,
        303,
        headers=(("Location", f"/?date={selected_date}&saved=1"),),
    )


def main():
    if len(ADMIN_PASSWORD) < 12:
        raise SystemExit("Set ADMIN_PASSWORD to a password at least 12 characters long.")
    initialize_db()
    port = int(os.environ.get("PORT", "8000"))
    with make_server("0.0.0.0", port, application) as server:
        print(f"Attendance app is listening on port {port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
