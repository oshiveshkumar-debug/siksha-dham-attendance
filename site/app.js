const STUDENTS = ["Yash", "Shivesh", "Yasir"];
const DATA_KEY = "sikshaDhamAttendanceV1";
const PASSWORD_KEY = "sikshaDhamPasswordV1";
const UNLOCK_KEY = "sikshaDhamUnlocked";

const loginView = document.querySelector("#login-view");
const appView = document.querySelector("#app-view");
const loginForm = document.querySelector("#login-form");
const loginError = document.querySelector("#login-error");
const passwordInput = document.querySelector("#password");
const passwordConfirm = document.querySelector("#password-confirm");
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

function localDate(value = new Date()) {
  const year = value.getFullYear();
  const month = String(value.getMonth() + 1).padStart(2, "0");
  const day = String(value.getDate()).padStart(2, "0");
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

function readData() {
  const saved = localStorage.getItem(DATA_KEY);
  if (!saved) return { records: {} };
  const data = JSON.parse(saved);
  if (!data || typeof data.records !== "object" || Array.isArray(data.records)) {
    throw new Error("Attendance data is damaged. Downloaded backups may help restore it.");
  }
  return data;
}

function statusFor(record, student) {
  const status = record?.[student];
  return status === "present" || status === "absent" ? status : null;
}

function saveData(data) {
  localStorage.setItem(DATA_KEY, JSON.stringify(data));
}

function base64(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)));
}

async function passwordHash(password, salt) {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(password),
    "PBKDF2",
    false,
    ["deriveBits"],
  );
  const derived = await crypto.subtle.deriveBits(
    { name: "PBKDF2", salt, iterations: 180000, hash: "SHA-256" },
    key,
    256,
  );
  return base64(derived);
}

function equalHash(left, right) {
  if (left.length !== right.length) return false;
  let difference = 0;
  for (let index = 0; index < left.length; index += 1) {
    difference |= left.charCodeAt(index) ^ right.charCodeAt(index);
  }
  return difference === 0;
}

function showLogin(message = "") {
  sessionStorage.removeItem(UNLOCK_KEY);
  appView.hidden = true;
  loginView.hidden = false;
  loginError.textContent = message;
  passwordInput.value = "";
  passwordConfirm.value = "";
  setPasswordMode();
}

function setPasswordMode() {
  const firstUse = !localStorage.getItem(PASSWORD_KEY);
  document.querySelector("#login-title").textContent = firstUse ? "Create admin password" : "Welcome back";
  document.querySelector("#login-subtitle").textContent = firstUse
    ? "Choose a password for this browser. Attendance stays on this device."
    : "Piyush Sir, sign in to manage attendance.";
  document.querySelector("#password-label").textContent = firstUse ? "Choose admin password" : "Admin password";
  document.querySelector("#confirm-wrap").hidden = !firstUse;
  document.querySelector("#login-button").textContent = firstUse ? "Save password" : "Continue";
  document.querySelector("#reset-password").hidden = false;
  document.querySelector("#reset-password").textContent = firstUse
    ? "Forgot an old password? Set a new one"
    : "Forgot password? Reset on this device";
  document.querySelector("#local-note").hidden = !firstUse;
  passwordInput.autocomplete = firstUse ? "new-password" : "current-password";
}

function resetPassword() {
  if (!localStorage.getItem(PASSWORD_KEY)) {
    loginError.textContent = "No password is saved in this browser yet. Enter your new password above.";
    passwordInput.focus();
    return;
  }
  if (!window.confirm("Reset the password for this browser? Attendance records will stay on this device.")) return;
  localStorage.removeItem(PASSWORD_KEY);
  sessionStorage.removeItem(UNLOCK_KEY);
  loginError.textContent = "Password reset. Choose your new password below.";
  setPasswordMode();
  passwordInput.focus();
}

function showApp() {
  loginView.hidden = true;
  appView.hidden = false;
  setActiveView("daily");
}

function setActiveView(view) {
  const history = view === "history";
  dailyView.hidden = history;
  historyView.hidden = !history;
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.view === view);
  });
  document.querySelector("#page-title").textContent = history ? "Previous attendance" : "Daily attendance";
  document.querySelector("#page-subtitle").textContent = history
    ? "Monthly and yearly student attendance history."
    : "Mark attendance for your students.";
  if (history) renderReport();
}

function renderStats(states) {
  const present = Object.values(states).filter((status) => status === "present").length;
  const absent = Object.values(states).filter((status) => status === "absent").length;
  const unmarked = STUDENTS.length - present - absent;
  statCards.innerHTML = [
    ["Present", present],
    ["Absent", absent],
    ["Not marked", unmarked],
  ].map(([label, amount]) => `
    <article class="panel stat-card"><span>${label}</span><strong>${amount}</strong></article>
  `).join("");
}

function loadAttendance() {
  let data;
  try {
    data = readData();
  } catch (error) {
    saveFeedback.textContent = error.message;
    return;
  }
  const states = data.records[dateInput.value] || {};
  studentRows.innerHTML = STUDENTS.map((name) => {
    const status = statusFor(states, name);
    const label = status ? status[0].toUpperCase() + status.slice(1) : "Not marked";
    return `<tr>
      <td><div class="student-cell"><span class="avatar">${name[0]}</span><span class="student-name">${name}</span></div></td>
      <td><span class="badge ${status || "unset"}">${label}</span></td>
      <td><div class="mark-actions">
        <button class="mark-button present${status === "present" ? " selected" : ""}" type="button" data-student="${name}" data-status="present">Present</button>
        <button class="mark-button absent${status === "absent" ? " selected" : ""}" type="button" data-student="${name}" data-status="absent">Absent</button>
      </div></td>
    </tr>`;
  }).join("");
  document.querySelector("#student-count").textContent = `${STUDENTS.length} students`;
  renderStats(states);
  saveFeedback.textContent = "Saved on this device";
}

function markAttendance(student, status) {
  try {
    const data = readData();
    data.records[dateInput.value] ||= {};
    data.records[dateInput.value][student] = status;
    saveData(data);
    loadAttendance();
  } catch (error) {
    saveFeedback.textContent = error.message || "Could not save attendance in this browser.";
  }
}

function studentSummary(totals) {
  return `<section class="panel report-block">
    <div class="report-heading"><h2>Student summary</h2><span class="muted">Rate from marked days</span></div>
    <div class="table-wrap"><table><thead><tr><th>Student</th><th>Present</th><th>Absent</th><th>Rate</th></tr></thead>
      <tbody>${STUDENTS.map((name) => {
        const present = totals[name].present;
        const absent = totals[name].absent;
        const marked = present + absent;
        const rate = marked ? `${Math.round((present / marked) * 100)}%` : "—";
        return `<tr><td><div class="student-cell"><span class="avatar">${name[0]}</span><span class="student-name">${name}</span></div></td>
          <td>${present}</td><td>${absent}</td><td class="rate">${rate}</td></tr>`;
      }).join("")}</tbody>
    </table></div>
  </section>`;
}

function emptyTotals() {
  return Object.fromEntries(STUDENTS.map((name) => [name, { present: 0, absent: 0 }]));
}

function renderMonthlyReport(month) {
  const data = readData();
  const dates = Object.keys(data.records)
    .filter((date) => date.startsWith(`${month}-`))
    .sort((left, right) => right.localeCompare(left));
  const totals = emptyTotals();
  for (const date of dates) {
    for (const name of STUDENTS) {
      const status = statusFor(data.records[date], name);
      if (status === "present" || status === "absent") totals[name][status] += 1;
    }
  }
  const present = Object.values(totals).reduce((sum, item) => sum + item.present, 0);
  const absent = Object.values(totals).reduce((sum, item) => sum + item.absent, 0);
  const dailyRows = dates.length
    ? dates.map((date) => `<tr><td>${escapeHtml(date)}</td>${STUDENTS.map((name) => {
      const status = statusFor(data.records[date], name);
      const label = status ? status[0].toUpperCase() + status.slice(1) : "—";
      return `<td><span class="badge ${status || "unset"}">${label}</span></td>`;
    }).join("")}</tr>`).join("")
    : '<tr><td class="empty" colspan="4">No attendance recorded for this month.</td></tr>';
  reportContent.innerHTML = `<div class="stat-grid">
      <article class="panel stat-card"><span>Days with attendance</span><strong>${dates.length}</strong></article>
      <article class="panel stat-card"><span>Present marks</span><strong>${present}</strong></article>
      <article class="panel stat-card"><span>Absent marks</span><strong>${absent}</strong></article>
    </div>
    ${studentSummary(totals)}
    <section class="panel report-block"><div class="report-heading"><h2>Attendance by day</h2><span class="muted">${dates.length} days</span></div>
      <div class="table-wrap"><table><thead><tr><th>Date</th>${STUDENTS.map((name) => `<th>${name}</th>`).join("")}</tr></thead>
      <tbody>${dailyRows}</tbody></table></div>
    </section>`;
}

function renderYearlyReport(year) {
  const data = readData();
  const dates = Object.keys(data.records).filter((date) => date.startsWith(`${year}-`));
  const totals = emptyTotals();
  const months = Array.from({ length: 12 }, (_, index) => ({
    label: new Date(Number(year), index, 1).toLocaleString("en", { month: "long" }),
    students: emptyTotals(),
  }));
  for (const date of dates) {
    const monthIndex = Number(date.slice(5, 7)) - 1;
    for (const name of STUDENTS) {
      const status = statusFor(data.records[date], name);
      if (status === "present" || status === "absent") {
        totals[name][status] += 1;
        months[monthIndex].students[name][status] += 1;
      }
    }
  }
  const present = Object.values(totals).reduce((sum, item) => sum + item.present, 0);
  const absent = Object.values(totals).reduce((sum, item) => sum + item.absent, 0);
  const monthRows = months.map((month) => {
    const monthPresent = Object.values(month.students).reduce((sum, item) => sum + item.present, 0);
    const monthAbsent = Object.values(month.students).reduce((sum, item) => sum + item.absent, 0);
    return `<tr><td>${month.label}</td>${STUDENTS.map((name) => {
      const counts = month.students[name];
      return `<td>${counts.present} P · ${counts.absent} A</td>`;
    }).join("")}<td>${monthPresent + monthAbsent}</td></tr>`;
  }).join("");
  reportContent.innerHTML = `<div class="stat-grid">
      <article class="panel stat-card"><span>Days with attendance</span><strong>${dates.length}</strong></article>
      <article class="panel stat-card"><span>Present marks</span><strong>${present}</strong></article>
      <article class="panel stat-card"><span>Absent marks</span><strong>${absent}</strong></article>
    </div>
    ${studentSummary(totals)}
    <section class="panel report-block"><div class="report-heading"><h2>Month-by-month</h2><span class="muted">${year}</span></div>
      <div class="table-wrap"><table><thead><tr><th>Month</th><th>Yash (P/A)</th><th>Shivesh (P/A)</th><th>Yasir (P/A)</th><th>Total</th></tr></thead>
      <tbody>${monthRows}</tbody></table></div>
    </section>`;
}

function renderReport() {
  try {
    if (reportPeriod.value === "month") renderMonthlyReport(periodValue.value);
    else renderYearlyReport(periodValue.value);
  } catch (error) {
    reportContent.innerHTML = `<div class="panel empty">${escapeHtml(error.message)}</div>`;
  }
}

function downloadBackup() {
  try {
    const blob = new Blob([JSON.stringify(readData(), null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `siksha-dham-attendance-${localDate()}.json`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    reportContent.innerHTML = `<div class="panel empty">${escapeHtml(error.message)}</div>`;
  }
}

async function handleLogin(event) {
  event.preventDefault();
  loginError.textContent = "";
  const password = passwordInput.value;
  const saved = localStorage.getItem(PASSWORD_KEY);
  try {
    if (!saved) {
      if (password.length < 8) throw new Error("Choose a password with at least 8 characters.");
      if (password !== passwordConfirm.value) throw new Error("Passwords do not match.");
      const salt = crypto.getRandomValues(new Uint8Array(16));
      const record = { salt: base64(salt), hash: await passwordHash(password, salt) };
      localStorage.setItem(PASSWORD_KEY, JSON.stringify(record));
    } else {
      const record = JSON.parse(saved);
      const salt = Uint8Array.from(atob(record.salt), (character) => character.charCodeAt(0));
      const enteredHash = await passwordHash(password, salt);
      if (!equalHash(enteredHash, record.hash)) throw new Error("Incorrect admin password.");
    }
    sessionStorage.setItem(UNLOCK_KEY, "yes");
    showApp();
    loadAttendance();
  } catch (error) {
    loginError.textContent = error.message || "Could not save this browser's password.";
  }
}

loginForm.addEventListener("submit", handleLogin);
document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => setActiveView(tab.dataset.view));
});
document.querySelector("#logout-button").addEventListener("click", () => showLogin());
document.querySelector("#reset-password").addEventListener("click", resetPassword);
dateInput.value = localDate();
dateInput.addEventListener("change", loadAttendance);
studentRows.addEventListener("click", (event) => {
  const button = event.target.closest("[data-student]");
  if (button) markAttendance(button.dataset.student, button.dataset.status);
});
reportPeriod.addEventListener("change", () => {
  const isMonth = reportPeriod.value === "month";
  periodValue.type = isMonth ? "month" : "number";
  periodValue.min = isMonth ? "" : "2000";
  periodValue.max = isMonth ? "" : "9998";
  periodLabel.textContent = isMonth ? "Month" : "Year";
  periodValue.value = isMonth ? localDate().slice(0, 7) : String(new Date().getFullYear());
});
periodValue.value = localDate().slice(0, 7);
document.querySelector("#load-report").addEventListener("click", renderReport);
document.querySelector("#backup-button").addEventListener("click", downloadBackup);

setPasswordMode();
if (sessionStorage.getItem(UNLOCK_KEY) === "yes" && localStorage.getItem(PASSWORD_KEY)) {
  showApp();
  loadAttendance();
}
