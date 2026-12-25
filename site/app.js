const API_BASE = (window.ATTENDANCE_API_BASE || "").replace(/\/+$/, "");
const TOKEN_KEY = "sikshaDhamSession";
const loginView = document.querySelector("#login-view");
const appView = document.querySelector("#app-view");
const loginError = document.querySelector("#login-error");
const loginForm = document.querySelector("#login-form");
const dateInput = document.querySelector("#attendance-date");
const studentRows = document.querySelector("#student-rows");
const statCards = document.querySelector("#stat-cards");
const saveFeedback = document.querySelector("#save-feedback");
const dailyView = document.querySelector("#daily-view");
const historyView = document.querySelector("#history-view");
const reportPeriod = document.querySelector("#report-period");
const periodValue = document.querySelector("#period-value");
const periodLabel = document.querySelector("#period-label");
const reportContent = document.querySelector("#report-content");

function localDate(date = new Date()) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}

async function request(path, { method = "GET", body, authenticated = true } = {}) {
  if (!API_BASE) throw new Error("Attendance server address is not configured.");
  const headers = {};
  const token = sessionStorage.getItem(TOKEN_KEY);
  if (authenticated && token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Attendance server is not connected yet. Please try again later.");
  }
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && authenticated) {
      sessionStorage.removeItem(TOKEN_KEY);
      showLogin("Session expired. Please sign in again.");
    }
    throw new Error(result.error || "Request could not be completed.");
  }
  return result;
}

function showLogin(message = "") {
  sessionStorage.removeItem(TOKEN_KEY);
  appView.hidden = true;
  loginView.hidden = false;
  loginError.textContent = message;
  document.querySelector("#password").value = "";
}

function showApp() {
  loginView.hidden = true;
  appView.hidden = false;
}

function setActiveView(view) {
  const isHistory = view === "history";
  dailyView.hidden = isHistory;
  historyView.hidden = !isHistory;
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.view === view);
  });
  document.querySelector("#page-title").textContent = isHistory ? "Previous attendance" : "Daily attendance";
  document.querySelector("#page-subtitle").textContent = isHistory
    ? "Monthly and yearly student attendance history."
    : "Mark attendance for your students.";
  if (isHistory) loadReport();
}

function renderStats(students) {
  const present = students.filter((student) => student.status === "present").length;
  const absent = students.filter((student) => student.status === "absent").length;
  const unmarked = students.length - present - absent;
  const values = [
    ["Present", present],
    ["Absent", absent],
    ["Not marked", unmarked],
  ];
  statCards.innerHTML = values.map(([label, count]) => `
    <article class="panel stat-card"><span>${label}</span><strong>${count}</strong></article>
  `).join("");
}

function renderStudents(students) {
  document.querySelector("#student-count").textContent = `${students.length} students`;
  studentRows.innerHTML = students.map((student) => {
    const status = student.status || "unset";
    const label = student.status ? student.status[0].toUpperCase() + student.status.slice(1) : "Not marked";
    const selectedPresent = student.status === "present" ? " selected" : "";
    const selectedAbsent = student.status === "absent" ? " selected" : "";
    const name = escapeHtml(student.name);
    return `<tr>
      <td><div class="student-cell"><span class="avatar">${escapeHtml(student.name[0])}</span><span class="student-name">${name}</span></div></td>
      <td><span class="badge ${status}">${label}</span></td>
      <td><div class="mark-actions">
        <button class="mark-button present${selectedPresent}" type="button" data-student="${name}" data-status="present">Present</button>
        <button class="mark-button absent${selectedAbsent}" type="button" data-student="${name}" data-status="absent">Absent</button>
      </div></td>
    </tr>`;
  }).join("");
  renderStats(students);
}

async function loadAttendance() {
  const selectedDate = dateInput.value || localDate();
  saveFeedback.textContent = "Loading attendance…";
  try {
    const data = await request(`/api/attendance?date=${encodeURIComponent(selectedDate)}`);
    renderStudents(data.students);
    saveFeedback.textContent = "";
  } catch (error) {
    saveFeedback.textContent = error.message;
  }
}

async function markAttendance(student, status) {
  saveFeedback.textContent = "Saving…";
  try {
    await request("/api/attendance", {
      method: "POST",
      body: { date: dateInput.value || localDate(), student, status },
    });
    saveFeedback.textContent = "Attendance saved.";
    await loadAttendance();
    saveFeedback.textContent = "Attendance saved.";
  } catch (error) {
    saveFeedback.textContent = error.message;
  }
}

function renderStudentSummary(totals) {
  return `<section class="panel report-block">
    <div class="report-heading"><h2>Student summary</h2><span class="muted">Attendance rate from marked days</span></div>
    <div class="table-wrap"><table><thead><tr><th>Student</th><th>Present</th><th>Absent</th><th>Rate</th></tr></thead>
      <tbody>${Object.entries(totals).map(([name, count]) => {
        const marked = count.present + count.absent;
        const rate = marked ? `${Math.round((count.present / marked) * 100)}%` : "—";
        return `<tr><td><div class="student-cell"><span class="avatar">${escapeHtml(name[0])}</span><span class="student-name">${escapeHtml(name)}</span></div></td>
          <td>${count.present}</td><td>${count.absent}</td><td class="rate">${rate}</td></tr>`;
      }).join("")}</tbody>
    </table></div>
  </section>`;
}

function renderMonthlyReport(data) {
  const days = data.days.length
    ? data.days.map((day) => `<tr><td>${escapeHtml(day.date)}</td>${Object.values(day.students).map((status) => {
      const label = status ? status[0].toUpperCase() + status.slice(1) : "—";
      return `<td><span class="badge ${status || "unset"}">${label}</span></td>`;
    }).join("")}</tr>`).join("")
    : '<tr><td class="empty" colspan="4">No attendance recorded for this month.</td></tr>';
  return `<div class="stat-grid">
      <article class="panel stat-card"><span>Days with attendance</span><strong>${data.days_with_attendance}</strong></article>
      <article class="panel stat-card"><span>Present marks</span><strong>${Object.values(data.totals).reduce((sum, item) => sum + item.present, 0)}</strong></article>
      <article class="panel stat-card"><span>Absent marks</span><strong>${Object.values(data.totals).reduce((sum, item) => sum + item.absent, 0)}</strong></article>
    </div>
    ${renderStudentSummary(data.totals)}
    <section class="panel report-block">
      <div class="report-heading"><h2>Attendance by day</h2><span class="muted">${data.days.length} days</span></div>
      <div class="table-wrap"><table><thead><tr><th>Date</th>${Object.keys(data.totals).map((name) => `<th>${escapeHtml(name)}</th>`).join("")}</tr></thead>
        <tbody>${days}</tbody></table></div>
    </section>`;
}

function renderYearlyReport(data) {
  const monthRows = data.months.map((month) => `<tr><td>${escapeHtml(month.month)}</td>
    ${Object.values(month.students).map((count) => `<td>${count.present} P · ${count.absent} A</td>`).join("")}
    <td>${month.present + month.absent}</td></tr>`).join("");
  return `<div class="stat-grid">
      <article class="panel stat-card"><span>Days with attendance</span><strong>${data.days_with_attendance}</strong></article>
      <article class="panel stat-card"><span>Present marks</span><strong>${Object.values(data.totals).reduce((sum, item) => sum + item.present, 0)}</strong></article>
      <article class="panel stat-card"><span>Absent marks</span><strong>${Object.values(data.totals).reduce((sum, item) => sum + item.absent, 0)}</strong></article>
    </div>
    ${renderStudentSummary(data.totals)}
    <section class="panel report-block">
      <div class="report-heading"><h2>Month-by-month</h2><span class="muted">${escapeHtml(data.value)}</span></div>
      <div class="table-wrap"><table><thead><tr><th>Month</th><th>Yash</th><th>Shivesh</th><th>Yasir</th><th>Total marks</th></tr></thead>
        <tbody>${monthRows}</tbody></table></div>
    </section>`;
}

async function loadReport() {
  const period = reportPeriod.value;
  const value = periodValue.value;
  if (!value) return;
  const query = new URLSearchParams({ period });
  query.set(period === "month" ? "month" : "year", value);
  reportContent.innerHTML = '<div class="panel empty">Loading report…</div>';
  try {
    const data = await request(`/api/reports?${query.toString()}`);
    reportContent.innerHTML = period === "month" ? renderMonthlyReport(data) : renderYearlyReport(data);
  } catch (error) {
    reportContent.innerHTML = `<div class="panel empty">${escapeHtml(error.message)}</div>`;
  }
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginError.textContent = "";
  const button = loginForm.querySelector("button");
  button.disabled = true;
  try {
    const result = await request("/api/login", {
      method: "POST",
      body: { password: document.querySelector("#password").value },
      authenticated: false,
    });
    sessionStorage.setItem(TOKEN_KEY, result.token);
    showApp();
    await loadAttendance();
  } catch (error) {
    loginError.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => setActiveView(tab.dataset.view));
});

dateInput.value = localDate();
dateInput.addEventListener("change", loadAttendance);
studentRows.addEventListener("click", (event) => {
  const button = event.target.closest("[data-student]");
  if (button) markAttendance(button.dataset.student, button.dataset.status);
});
reportPeriod.addEventListener("change", () => {
  const isMonth = reportPeriod.value === "month";
  periodValue.type = isMonth ? "month" : "number";
  periodLabel.textContent = isMonth ? "Month" : "Year";
  periodValue.min = isMonth ? "" : "2000";
  periodValue.max = isMonth ? "" : "9998";
  periodValue.value = isMonth ? localDate().slice(0, 7) : String(new Date().getFullYear());
});
periodValue.value = localDate().slice(0, 7);
document.querySelector("#load-report").addEventListener("click", loadReport);
document.querySelector("#logout-button").addEventListener("click", async () => {
  let message = "";
  try {
    await request("/api/logout", { method: "POST" });
  } catch (error) {
    message = `Signed out on this device. ${error.message}`;
  }
  showLogin(message);
});

if (sessionStorage.getItem(TOKEN_KEY)) {
  showApp();
  loadAttendance();
}
