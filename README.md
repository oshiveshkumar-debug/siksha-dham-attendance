# Siksha Dham · Attendance Studio

A no-server attendance register for Yash, Shivesh, and Yasir, with daily
marking, monthly/yearly summaries, and a downloadable JSON backup. The
institute banner and address (**Shiv Mandir, Majhuaan**) are included.

## Open the website

The GitHub Pages site is:

<https://piyushcoaching.github.io/siksha-dham-attendance/>

On first use, create an admin password in the browser. The password verifier
and attendance records are saved in that browser's local storage. The password
is not included in this repository.

## Important storage and security limits

- Attendance does not sync to another phone, browser, or computer.
- Clearing this site's browser data can remove the password and attendance.
  Download a backup regularly and keep it somewhere safe.
- This static-site password is only a local convenience lock, not secure
  authentication. Anyone with access to the browser or page source can bypass
  it; do not store sensitive student information here.
- HTTPS is provided by GitHub Pages. No separate server or account setup is
  needed.

## Use

1. Open the website and create a password of at least 8 characters.
2. Select a date and mark each student's attendance.
3. Use **Previous attendance** to review monthly or yearly records.
4. Choose **Download backup** regularly to save your records.

If you forget the password, choose **Forgot password? Reset on this device**
on the login screen, confirm the reset, and create a new password. Attendance
records stay on the device. Since this is only a local convenience lock, it is
not suitable for protecting sensitive data.

The backup is a JSON file and contains attendance data, not the password
verifier. The old Python/SQLite backend files in this repository are not used
by the GitHub Pages site.
