# Piyush · Siksha Dham Institute — Online Attendance

A small web-based attendance register for Piyush Sir. It starts with Yash,
Shivesh, and Yasir; attendance is saved by date in a local SQLite database.
The supplied institute image is shown in the site banner, with the address
**Shiv Mandir, Majhuaan**. Previous records can be reviewed in monthly and
yearly student-wise reports. The static GitHub Pages interface uses a separate
Python API so the admin password and attendance database are not published.

## Run it

Requires Python 3.10 or later; there are no third-party packages.

```sh
export ADMIN_PASSWORD='set-a-unique-password-of-at-least-12-characters'
python app.py
```

Open `http://localhost:8000`. Set a different strong `ADMIN_PASSWORD` before
sharing or deploying the site. Attendance is stored in `attendance.db` in the
working directory; set `ATTENDANCE_DB` to choose another persistent location.
Set `PORT` if the host provides a port. Behind an HTTPS reverse proxy, set
`COOKIE_SECURE=1` so the admin session cookie is sent only over HTTPS.

The admin password is intentionally not included in the repository. Keep the
database file and deployment secrets private. The app binds to all interfaces;
for public hosting, use a host that provides HTTPS and persistent disk storage.
Admin sessions are kept in the SQLite database and expire after eight hours.

## GitHub Pages + PythonAnywhere deployment

GitHub Pages publishes the interface at
`https://oshiveshkumar-debug.github.io/siksha-dham-attendance/` from `main`
branch root. The attendance API runs separately on PythonAnywhere, which supplies a URL like
`https://YOUR_USERNAME.pythonanywhere.com` and persistent home-directory storage.

1. The repository must be public for GitHub Pages on the free GitHub plan.
   In **Settings → Pages**, select branch `main` and folder `/ (root)`.
2. Create a PythonAnywhere account and a Python 3.10+ web app. In its Bash
   console, clone this repository.
3. Copy `pythonanywhere_wsgi.py` into the app's WSGI configuration file. Set
   `ADMIN_PASSWORD` there to a new private 12+ character password. Do not put
   the password in GitHub; the one shared in chat should not be reused publicly.
4. Save and press **Reload** in PythonAnywhere. The API origin is restricted
   to this GitHub Pages site, and attendance is stored in `~/attendance.db`.
5. Confirm `site/config.js` points at the PythonAnywhere username you chose.

The GitHub Pages site can open before the API is ready, but login and attendance
will work only after the PythonAnywhere app is deployed and reloaded. Keep a
backup of `~/attendance.db`; it contains the attendance record and admin sessions.

## Attendance

1. Sign in with the admin password.
2. Choose the attendance date.
3. Tap Present or Absent for each student; the change is saved immediately.
4. Use Logout when finished.

Use **Previous attendance** to review daily records for a selected month or
student totals and month-by-month counts for a selected year. Earlier records
remain in SQLite when attendance is updated for a different date.

## Run tests

```sh
python -m unittest
```
