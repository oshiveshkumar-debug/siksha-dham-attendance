# Siksha Dham Institute — Online Attendance

A small web-based attendance register for Piyush Sir. It starts with Yash,
Shivesh, and Yasir; attendance is saved by date in a local SQLite database.
The supplied institute image is shown in the site banner, with the address
**Shiv Mandir, Majhuaan**. Previous records can be reviewed in monthly and
yearly student-wise reports.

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

## PythonAnywhere free deployment

PythonAnywhere supplies a URL in the form
`https://YOUR_USERNAME.pythonanywhere.com` and persistent home-directory storage.
You must create your own free account; a live URL cannot exist until the account
has a username and the web app is reloaded.

1. In a PythonAnywhere Bash console, clone this private repository. GitHub may
   ask for your username and a personal access token; enter those only in the
   console, never in chat or in a committed file.
2. Create a Python 3.10+ web app and open its WSGI configuration file.
3. Copy the contents of `pythonanywhere_wsgi.py` into that WSGI file. Set
   `ADMIN_PASSWORD` there to a new private password of at least 12 characters.
   The password previously shared in chat should not be reused on a public site.
4. Save the WSGI file and press **Reload** in the PythonAnywhere web app page.
   Attendance is stored at `~/attendance.db`, outside the cloned project.

After reload, open `https://YOUR_USERNAME.pythonanywhere.com`. Keep a backup of
`~/attendance.db`; it contains the attendance record and admin sessions.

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
