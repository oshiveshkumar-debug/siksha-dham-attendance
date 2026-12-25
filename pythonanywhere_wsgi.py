import os
import sys
from pathlib import Path


project_home = Path.home() / "siksha-dham-attendance"
sys.path.insert(0, str(project_home))

os.environ["ADMIN_PASSWORD"] = "REPLACE_WITH_A_PRIVATE_PASSWORD_OF_12_OR_MORE_CHARACTERS"
os.environ["ATTENDANCE_DB"] = str(Path.home() / "attendance.db")
os.environ["COOKIE_SECURE"] = "1"
os.environ["PAGES_ORIGIN"] = "https://oshiveshkumar-debug.github.io"

from app import application
import app

app.initialize_db()
