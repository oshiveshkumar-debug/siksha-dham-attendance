import json
import re
import secrets
import tempfile
import threading
import unittest
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from wsgiref.simple_server import make_server

import app


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, new_url):
        return None


class AttendanceSiteTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        app.DB_PATH = f"{self.temporary_directory.name}/attendance.db"
        app.ADMIN_PASSWORD = "test-" + secrets.token_urlsafe(18)
        app.initialize_db()
        self.server = make_server("127.0.0.1", 0, app.application)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.opener = build_opener(NoRedirect)

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.temporary_directory.cleanup()

    def request(self, path, data=None, cookie=None, json_body=None, token=None, origin=None, method=None):
        headers = {}
        if json_body is not None:
            headers["Content-Type"] = "application/json"
        elif data is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if cookie:
            headers["Cookie"] = cookie
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if origin:
            headers["Origin"] = origin
        request = Request(
            self.base_url + path,
            data=(
                json.dumps(json_body).encode()
                if json_body is not None
                else urlencode(data).encode() if data is not None else None
            ),
            headers=headers,
            method=method,
        )
        try:
            response = self.opener.open(request)
        except HTTPError as error:
            response = error
        body = response.read()
        result = SimpleNamespace(
            status=response.status,
            headers=response.headers,
            read=lambda: body,
        )
        response.close()
        return result

    def login(self):
        response = self.request("/login", {"password": app.ADMIN_PASSWORD})
        self.assertEqual(response.status, 303)
        return response.headers["Set-Cookie"].split(";", 1)[0]

    def test_banner_is_served_and_has_institute_identity(self):
        response = self.request("/")
        page = response.read()
        self.assertIn(b"Siksha Dham Institute", page)
        for student in app.STUDENTS:
            self.assertNotIn(student.encode(), page)
        banner = self.request("/static/siksha-dham-banner.png")
        self.assertEqual(banner.headers["Content-Type"], "image/png")
        self.assertTrue(banner.read().startswith(b"\x89PNG"))

    def test_only_admin_can_save_attendance_and_date_is_persisted(self):
        unauthorized = self.request(
            "/attendance",
            {"date": "2026-12-25", "student": "Yash", "status": "present"},
        )
        self.assertEqual(unauthorized.status, 401)

        cookie = self.login()
        dashboard = self.request("/", cookie=cookie).read().decode()
        csrf = re.search(r'name="csrf" value="([^"]+)"', dashboard).group(1)
        for student in app.STUDENTS:
            self.assertIn(student, dashboard)
        self.assertIn('class="student-avatar"', dashboard)
        self.assertIn('name="status" value="present"', dashboard)
        self.assertIn('name="status" value="absent"', dashboard)
        saved = self.request(
            "/attendance",
            {
                "csrf": csrf,
                "date": "2026-12-25",
                "student": "Yash",
                "status": "present",
            },
            cookie,
        )
        self.assertEqual(saved.status, 303)
        page = self.request("/?date=2026-12-25", cookie=cookie).read().decode()
        notice = self.request(saved.headers["Location"], cookie=cookie).read().decode()
        self.assertIn("Attendance save ho gayi.", notice)
        self.assertIn("Yash", page)
        self.assertIn("Present", page)
        self.assertIn(">2</strong>", page)

        monthly = self.request(
            "/reports?period=month&month=2026-12",
            cookie=cookie,
        ).read().decode()
        self.assertIn("Monthly report", monthly)
        self.assertIn("25 Dec 2026", monthly)
        self.assertIn("Yash", monthly)

        yearly = self.request(
            "/reports?period=year&year=2026",
            cookie=cookie,
        ).read().decode()
        self.assertIn("Yearly report", yearly)
        self.assertIn("December", yearly)
        self.assertIn("1 P · 0 A", yearly)

    def test_api_uses_bearer_auth_cors_and_returns_monthly_yearly_history(self):
        origin = app.PAGES_ORIGIN
        preflight = self.request(
            "/api/attendance",
            origin=origin,
            method="OPTIONS",
        )
        self.assertEqual(preflight.status, 204)
        self.assertEqual(preflight.headers["Access-Control-Allow-Origin"], origin)

        login = self.request(
            "/api/login",
            json_body={"password": app.ADMIN_PASSWORD},
            origin=origin,
        )
        self.assertEqual(login.status, 200)
        token = json.loads(login.read())["token"]

        saved = self.request(
            "/api/attendance",
            json_body={"date": "2026-11-12", "student": "Shivesh", "status": "present"},
            token=token,
            origin=origin,
        )
        self.assertEqual(saved.status, 200)
        monthly = self.request(
            "/api/reports?period=month&month=2026-11",
            token=token,
            origin=origin,
        )
        self.assertEqual(json.loads(monthly.read())["totals"]["Shivesh"]["present"], 1)
        yearly = self.request(
            "/api/reports?period=year&year=2026",
            token=token,
            origin=origin,
        )
        self.assertEqual(json.loads(yearly.read())["months"][10]["students"]["Shivesh"]["present"], 1)

    def test_login_rejects_wrong_password_and_attendance_rejects_unknown_student(self):
        denied = self.request("/login", {"password": "wrong"})
        self.assertIn("Password galat hai", denied.read().decode())
        cookie = self.login()
        dashboard = self.request("/", cookie=cookie).read().decode()
        csrf = re.search(r'name="csrf" value="([^"]+)"', dashboard).group(1)
        invalid = self.request(
            "/attendance",
            {
                "csrf": csrf,
                "date": "2026-12-25",
                "student": "Someone else",
                "status": "present",
            },
            cookie,
        )
        self.assertEqual(invalid.status, 400)


if __name__ == "__main__":
    unittest.main()
