#!/usr/bin/env python3
import hmac
import html
import os
import secrets
import sqlite3
from datetime import date, datetime, timedelta, timezone
from http import cookies
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


STUDENTS = ("Yash", "Shivesh", "Yasir")
DB_PATH = os.environ.get("ATTENDANCE_DB", "attendance.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
SESSIONS = {}
SESSION_TTL = timedelta(hours=8)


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


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def page(title, content):
    return f"""<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f5f7fb">
  <title>{html.escape(title)} · Siksha Dham Institute</title>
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
    .name {{ font-weight:700; }}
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
    .roster-preview {{ margin:20px 0 6px; padding:14px; border-radius:12px; background:#f6f7fb; }}
    .roster-preview span {{ display:block; color:var(--muted); font-size:12px; font-weight:700; margin-bottom:7px; }}
    .roster-preview strong {{ font-size:14px; }}
    .logout {{ color:#566176; background:#f0f2f6; }}
    .logout:hover {{ background:#e4e8f0; }}
    .empty {{ text-align:center; color:var(--muted); padding:28px; }}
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
    <img class="brand-mark" src="/static/siksha-dham-banner.png" alt="Siksha Dham Institute logo">
    <div class="brand">Siksha Dham Institute<small>Online Attendance · Piyush Sir</small></div>
    <div class="address">Shiv Mandir, Majhuaan</div>
  </div></header>
  {content}
</body>
</html>"""


class AttendanceHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"{self.address_string()} - {fmt % args}")

    def send_page(self, body, status=200, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        if headers:
            for name, value in headers:
                self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body.encode("utf-8"))

    def read_form(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if size < 0 or size > 10000:
            return None
        raw = self.rfile.read(size).decode("utf-8", "replace")
        return parse_qs(raw, keep_blank_values=True)

    def session(self):
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        morsel = jar.get("sd_session")
        token = morsel.value if morsel else ""
        session = SESSIONS.get(token)
        if session and session["expires"] > datetime.now(timezone.utc):
            return token, session
        if session:
            SESSIONS.pop(token, None)
        return None, None

    def login_page(self, error=""):
        error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
        students = " · ".join(html.escape(student) for student in STUDENTS)
        content = f"""<main class="wrap"><section class="card login-card">
          <div class="eyebrow">Admin portal</div><h1>Welcome back</h1>
          <p class="sub">Piyush Sir ke attendance dashboard mein login karein.</p>
          <div class="roster-preview"><span>Student list</span><strong>{students}</strong></div>
          {error_html}
          <form method="post" action="/login">
            <label for="password">Admin password</label>
            <input id="password" name="password" type="password" autocomplete="current-password" required autofocus>
            <button class="full" type="submit">Login to attendance</button>
          </form>
          <p class="help">Admin password server par environment variable ke roop mein set hona chahiye.</p>
        </section></main>"""
        self.send_page(page("Admin Login", content))

    def dashboard(self, selected_date, token, session, notice=""):
        records = {}
        with sqlite3.connect(DB_PATH) as db:
            records.update(db.execute(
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
                  <input type="hidden" name="csrf" value="{html.escape(session['csrf'])}">
                  <input type="hidden" name="date" value="{html.escape(selected_date)}">
                  <input type="hidden" name="student" value="{html.escape(student)}">
                  <input type="hidden" name="status" value="{value}">
                  <button class="mark-button {color}{current}" type="submit">{button_label}</button>
                </form>""")
            rows.append(f"""<tr><td class="name">{html.escape(student)}</td>
              <td><span class="badge {badge}">{label}</span></td>
              <td><div class="actions">{''.join(mark_buttons)}</div></td></tr>""")
        message = '<p class="error" style="color:#16734c;background:#e9f8f0">' + html.escape(notice) + '</p>' if notice else ""
        content = f"""<main class="wrap">
          <div class="headrow"><div><div class="eyebrow">Attendance management</div>
            <h1>Daily attendance</h1><p class="sub">Students ki rozana attendance yahan mark karein.</p>
          </div><span class="teacher">Class teacher · Piyush Sir</span></div>
          <div class="toolbar"><form method="get" action="/" class="toolbar">
            <div><label for="date">Attendance date</label><input id="date" name="date" type="date" value="{html.escape(selected_date)}" required></div>
            <button type="submit">View date</button>
          </form><form method="post" action="/logout"><input type="hidden" name="csrf" value="{html.escape(session['csrf'])}"><button type="submit" class="logout">Logout</button></form></div>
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
        </main>"""
        self.send_page(page("Attendance", content))

    def do_GET(self):
        path = urlparse(self.path)
        if path.path == "/static/siksha-dham-banner.png":
            image_path = Path(__file__).parent / "static" / "siksha-dham-banner.png"
            try:
                image = image_path.read_bytes()
            except OSError:
                self.send_page(page("Banner unavailable", '<main class="wrap"><h1>Institute banner unavailable</h1></main>'), 500)
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(image)
            return
        if path.path != "/":
            self.send_page(page("Not found", '<main class="wrap"><h1>Page not found</h1></main>'), 404)
            return
        token, session = self.session()
        if not session:
            self.login_page()
            return
        selected_date = parse_qs(path.query).get("date", [date.today().isoformat()])[0]
        if not valid_date(selected_date):
            selected_date = date.today().isoformat()
        notice = "Attendance save ho gayi." if parse_qs(path.query).get("saved") == ["1"] else ""
        self.dashboard(selected_date, token, session, notice)

    def do_POST(self):
        path = urlparse(self.path).path
        form = self.read_form()
        if form is None:
            self.send_page(page("Bad request", '<main class="wrap"><h1>Invalid request</h1></main>'), 400)
            return
        if path == "/login":
            provided = form.get("password", [""])[0].encode()
            expected = ADMIN_PASSWORD.encode()
            if not hmac.compare_digest(provided, expected):
                self.login_page("Password galat hai. Dobara koshish karein.")
                return
            token = secrets.token_urlsafe(32)
            SESSIONS[token] = {
                "csrf": secrets.token_urlsafe(32),
                "expires": datetime.now(timezone.utc) + SESSION_TTL,
            }
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Cache-Control", "no-store")
            secure = "; Secure" if os.environ.get("COOKIE_SECURE") == "1" else ""
            self.send_header("Set-Cookie", f"sd_session={token}; HttpOnly; SameSite=Strict; Path=/{secure}")
            self.end_headers()
            return
        token, session = self.session()
        if not session:
            self.send_page(page("Session expired", '<main class="wrap"><h1>Please log in again</h1><a href="/">Go to login</a></main>'), 401)
            return
        csrf = form.get("csrf", [""])[0]
        if not hmac.compare_digest(csrf, session["csrf"]):
            self.send_page(page("Invalid request", '<main class="wrap"><h1>Request could not be verified</h1></main>'), 403)
            return
        if path == "/logout":
            SESSIONS.pop(token, None)
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Set-Cookie", "sd_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0")
            self.end_headers()
            return
        if path != "/attendance":
            self.send_page(page("Not found", '<main class="wrap"><h1>Page not found</h1></main>'), 404)
            return
        selected_date = form.get("date", [""])[0]
        student = form.get("student", [""])[0]
        status = form.get("status", [""])[0]
        if not valid_date(selected_date) or student not in STUDENTS or status not in ("present", "absent"):
            self.send_page(page("Invalid attendance", '<main class="wrap"><h1>Attendance details are invalid</h1></main>'), 400)
            return
        with sqlite3.connect(DB_PATH) as db:
            db.execute(
                """INSERT INTO attendance (attendance_date, student, status) VALUES (?, ?, ?)
                   ON CONFLICT(attendance_date, student) DO UPDATE SET status = excluded.status""",
                (selected_date, student, status),
            )
        self.send_response(303)
        self.send_header("Location", f"/?date={selected_date}&saved=1")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()


def main():
    if len(ADMIN_PASSWORD) < 12:
        raise SystemExit("Set ADMIN_PASSWORD to a password at least 12 characters long.")
    initialize_db()
    server = HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), AttendanceHandler)
    print(f"Attendance app is listening on port {server.server_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
