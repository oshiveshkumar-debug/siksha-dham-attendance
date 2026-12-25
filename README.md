# Siksha Dham Institute — Online Attendance

A small web-based attendance register for Piyush Sir. It starts with Yash,
Shivesh, and Yasir; attendance is saved by date in a local SQLite database.
The supplied institute image is shown in the site banner, with the address
**Shiv Mandir, Majhuaan**.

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
The in-memory admin session is cleared when the app restarts.

## Attendance

1. Sign in with the admin password.
2. Choose the attendance date.
3. Set each student's status to Present or Absent and press Save.
4. Use Logout when finished.

## Run tests

```sh
python -m unittest
```
