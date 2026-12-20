import { useEffect, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Bell, CalendarDays,
  ChevronDown, ChevronLeft, ChevronRight, Clock3, ClipboardList,
  FileText, HeartPulse, LayoutDashboard, LogOut, Menu, MessageCircle,
  Pill, Plus, Search, Settings, ShieldCheck, Stethoscope, Users, X,
} from "lucide-react";
import { api, demoLogin } from "./api.js";

const roles = ["Admin", "Doctor", "Receptionist", "Patient"];
const demoUsers = [
  { role: "Admin", email: "admin@carepoint.org" },
  { role: "Doctor", email: "doctor@carepoint.org" },
  { role: "Receptionist", email: "reception@carepoint.org" },
  { role: "Patient", email: "patient@carepoint.org" },
];
const navItems = [
  ["Overview", LayoutDashboard], ["Appointments", CalendarDays], ["Patients", Users],
  ["Doctors", Stethoscope], ["Medical records", FileText], ["Billing", ClipboardList],
  ["Pharmacy", Pill],
];
const fallbackAppointments = [
  { id: 1, patient_name: "Olivia Bennett", doctor_name: "Dr. Ethan Carter", speciality: "Cardiology", date: dateISO(), time_slot: "09:30 AM", status: "confirmed" },
  { id: 2, patient_name: "Noah Williams", doctor_name: "Dr. Sophia Chen", speciality: "Neurology", date: dateISO(), time_slot: "10:30 AM", status: "checked_in" },
  { id: 3, patient_name: "Emma Thompson", doctor_name: "Dr. Ethan Carter", speciality: "Cardiology", date: dateISO(), time_slot: "11:00 AM", status: "confirmed" },
  { id: 4, patient_name: "Liam Anderson", doctor_name: "Dr. Maya Patel", speciality: "Pediatrics", date: dateISO(), time_slot: "11:30 AM", status: "pending" },
];
const fallbackDoctors = [
  { name: "Dr. Ethan Carter", speciality: "Cardiology", initials: "EC", color: "mint" },
  { name: "Dr. Sophia Chen", speciality: "Neurology", initials: "SC", color: "lilac" },
  { name: "Dr. Maya Patel", speciality: "Pediatrics", initials: "MP", color: "peach" },
];

function dateISO(offset = 0) {
  const date = new Date();
  date.setDate(date.getDate() + offset);
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 10);
}

function App() {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("carepoint_user")); } catch { return null; }
  });
  const [active, setActive] = useState("Overview");
  const [summary, setSummary] = useState(null);
  const [appointments, setAppointments] = useState(() => localStorage.getItem("carepoint_token") ? [] : fallbackAppointments);
  const [doctors, setDoctors] = useState(() => localStorage.getItem("carepoint_token") ? [] : fallbackDoctors);
  const [patients, setPatients] = useState([]);
  const [records, setRecords] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [medicines, setMedicines] = useState([]);
  const [chatOpen, setChatOpen] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const [showBooking, setShowBooking] = useState(false);
  const [bookingSource, setBookingSource] = useState("web");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!user) return;
    Promise.all([
      api("/dashboard/summary").catch(() => null),
      api("/appointments").catch(() => null),
      api("/doctors").catch(() => null),
      api("/patients").catch(() => null),
    ]).then(([stats, booked, clinicians, people]) => {
      if (stats) setSummary(stats);
      if (booked) setAppointments(booked);
      if (clinicians) setDoctors(clinicians);
      if (people) setPatients(people);
    });
  }, [user]);
  useEffect(() => {
    if (!user || active === "Overview") return;
    const path = { "Medical records": "/records", Billing: "/invoices", Pharmacy: "/medicines" }[active];
    if (!path) return;
    api(path).then((items) => {
      if (active === "Medical records") setRecords(items);
      if (active === "Billing") setInvoices(items);
      if (active === "Pharmacy") setMedicines(items);
    }).catch(() => {});
  }, [active, user]);

  const signIn = async (email, password) => {
    try {
      const result = await demoLogin(email, password);
      localStorage.setItem("carepoint_token", result.access_token);
      localStorage.setItem("carepoint_user", JSON.stringify(result.user));
      setAppointments([]);
      setDoctors([]);
      setPatients([]);
      setUser(result.user);
      setNotice("");
    } catch (error) {
      setNotice(`${error.message} Start the API and load demo accounts, or use preview mode.`);
    }
  };
  const signOut = () => {
    localStorage.removeItem("carepoint_token");
    localStorage.removeItem("carepoint_user");
    setUser(null);
    setActive("Overview");
  };

  if (!user) return <Login onLogin={signIn} onPreview={(previewUser) => { localStorage.setItem("carepoint_user", JSON.stringify(previewUser)); setAppointments(fallbackAppointments); setDoctors(fallbackDoctors); setPatients([]); setRecords([]); setInvoices([]); setMedicines([]); setSummary(null); setUser(previewUser); setNotice("Preview mode: connect the API to enable live records and bookings."); }} notice={notice} />;
  const firstName = user.name?.split(" ")[0] || user.email?.split("@")[0] || "there";
  const previewMode = !localStorage.getItem("carepoint_token");
  return (
    <div className="app-shell min-h-screen">
      {mobileNav && <button className="mobile-scrim" aria-label="Close menu" onClick={() => setMobileNav(false)} />}
      <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
        <div className="brand"><div className="brand-mark"><HeartPulse size={22} /></div><div><b>carepoint</b><span>HEALTHCARE</span></div></div>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="side-nav">
          {navItems.map(([label, Icon]) => {
            const hiddenByRole = user.role === "Patient" ? ["Patients", "Pharmacy"] : user.role === "Doctor" ? ["Billing"] : [];
            if (hiddenByRole.includes(label)) return null;
            return <button key={label} onClick={() => { setActive(label); setMobileNav(false); }} className={`nav-item ${active === label ? "active" : ""}`}><Icon size={18} /><span>{label}</span>{label === "Appointments" && <span className="nav-count">8</span>}</button>;
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card"><div className="help-icon"><ShieldCheck size={18} /></div><b>Your care, connected</b><p>Secure tools for better patient care.</p><button onClick={() => setChatOpen(true)}>Ask Carepoint <ArrowRight size={14} /></button></div>
          <button className="nav-item"><Settings size={18} /><span>Settings</span></button>
          <div className="profile-row"><div className="avatar avatar-user">{initials(user.name || user.email)}</div><div className="profile-copy"><b>{user.name || user.email.split("@")[0]}</b><span>{user.role}</span></div><button title="Sign out" className="logout" onClick={signOut}><LogOut size={17} /></button></div>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <button className="menu-toggle" onClick={() => setMobileNav(true)} aria-label="Open menu"><Menu size={21} /></button>
          <div className="crumb"><span>Workspace</span><ChevronRight size={15} /><b>{active}</b></div>
          <div className="top-actions"><div className="searchbox"><Search size={16} /><input placeholder="Search anything..." /></div><button className="icon-btn notification" aria-label="Notifications"><Bell size={19} /><i /></button><div className="top-avatar">{initials(user.name || user.email)}</div></div>
        </header>
        <div className="page-content">
          <div className="page-heading"><div><div className="eyebrow">{new Intl.DateTimeFormat("en", { weekday: "long", month: "long", day: "numeric", year: "numeric" }).format(new Date())}</div><h1>{active === "Overview" ? `Good morning, ${firstName}` : active}</h1><p>{active === "Overview" ? "Here's what's happening at your clinic today." : `Manage your ${active.toLowerCase()} and keep care moving.`}</p></div><div className="heading-actions"><button className="button button-outline" onClick={() => setActive("Appointments")}><CalendarDays size={16} /> View schedule</button><button className="button button-primary" onClick={() => { setBookingSource("web"); setShowBooking(true); }}><Plus size={17} /> New appointment</button></div></div>
          {notice && <div className="notice-bar">{notice}<button onClick={() => setNotice("")}><X size={15} /></button></div>}
          <section className="stats-grid">
            <StatCard title="Total patients" value={summary?.patients ?? (previewMode ? "2,486" : "—")} delta="+12.8%" note="vs. last month" icon={Users} tint="blue" direction="up" />
            <StatCard title="Appointments today" value={summary?.appointments_today ?? (previewMode ? "148" : "—")} delta="+8.2%" note="vs. yesterday" icon={CalendarDays} tint="green" direction="up" />
            <StatCard title="Available doctors" value={summary?.available_doctors ?? (previewMode ? "24" : "—")} delta="86%" note="of total doctors" icon={Stethoscope} tint="purple" direction="flat" />
            <StatCard title="Revenue this month" value={summary ? `$${Number(summary.revenue || 0).toLocaleString()}` : previewMode ? "$48,290" : "—"} delta="+14.6%" note="vs. last month" icon={Activity} tint="orange" direction="up" />
          </section>
          {active === "Overview" ? <div className="dashboard-grid">
            <section className="panel appointments-panel">
              <div className="panel-heading"><div><h2>Today's appointments</h2><p>You have <b>{summary?.appointments_today ?? appointments.length} appointments</b> scheduled today</p></div><button className="text-button" onClick={() => setActive("Appointments")}>View all <ArrowRight size={15} /></button></div>
              <div className="table-wrap"><table><thead><tr><th>PATIENT</th><th>DOCTOR</th><th>TIME</th><th>STATUS</th><th /></tr></thead><tbody>
                {appointments.slice(0, 5).map((appointment, index) => <tr key={appointment.id}><td><div className="person-cell"><div className={`avatar avatar-${index % 4}`}>{initials(appointment.patient_name || appointment.patient?.name || "Patient")}</div><div><b>{appointment.patient_name || appointment.patient?.name || "Patient"}</b><span>{appointment.patient_age || "Patient visit"}</span></div></div></td><td><div className="doctor-cell"><b>{appointment.doctor_name || appointment.doctor?.name || "Care team"}</b><span>{appointment.speciality || appointment.doctor?.speciality || "General"}</span></div></td><td><span className="time-cell"><Clock3 size={14} />{appointment.time_slot}</span></td><td><StatusBadge status={appointment.status} /></td><td><button className="more-btn">···</button></td></tr>)}
              </tbody></table></div>
              <div className="panel-footer"><span>Showing <b>{Math.min(appointments.length, 5)} of {appointments.length}</b> appointments</span><button className="pagination-btn"><ChevronLeft size={16} /></button><button className="pagination-btn"><ChevronRight size={16} /></button></div>
            </section>
            <section className="panel schedule-panel">
              <div className="panel-heading"><div><h2>Schedule overview</h2><p>Appointment activity this week</p></div><button className="select-button">This week <ChevronDown size={14} /></button></div>
              <div className="chart-legend"><span><i className="legend-blue" />Appointments</span><span><i className="legend-mint" />Completed</span></div>
              <div className="chart">
                <div className="chart-y"><span>60</span><span>45</span><span>30</span><span>15</span><span>0</span></div>
                <div className="chart-plot"><div className="chart-gridlines"><i /><i /><i /><i /><i /></div><div className="bars">{[["Mon", 55, 38], ["Tue", 72, 50], ["Wed", 46, 31], ["Thu", 86, 62], ["Fri", 66, 45], ["Sat", 35, 22], ["Sun", 22, 14]].map(([day, total, done]) => <div className="bar-group" key={day}><div className="bar-stack"><i style={{ height: `${total}%` }} /><i style={{ height: `${done}%` }} /></div><span>{day}</span></div>)}</div></div>
              </div><div className="chart-total"><div><b>312</b><span>Total this week</span></div><div className="chart-change"><ArrowUpRight size={15} /> 8.4%</div></div>
            </section>
            <section className="panel doctors-panel">
              <div className="panel-heading"><div><h2>Top doctors</h2><p>Your most active specialists</p></div><button className="text-button" onClick={() => setActive("Doctors")}>View all <ArrowRight size={15} /></button></div>
              <div className="doctors-list">{doctors.slice(0, 4).map((doctor, i) => <div className="doctor-row" key={doctor.id || doctor.name}><div className={`avatar doctor-avatar ${doctor.color || ["mint", "lilac", "peach"][i % 3]}`}>{doctor.initials || initials(doctor.name)}</div><div className="doctor-info"><b>{doctor.name}</b><span>{doctor.speciality}</span></div><div className="doctor-rating"><span>★</span> {doctor.rating || (4.9 - i * .1).toFixed(1)}<small> · {doctor.appointments || 32 + i * 7} visits</small></div></div>)}</div>
            </section>
            <section className="panel quick-panel">
              <div className="panel-heading"><div><h2>Quick actions</h2><p>Common tasks, one click away</p></div></div>
              <div className="quick-grid">
                <button onClick={() => { setBookingSource("web"); setShowBooking(true); }}><span className="quick-icon q-blue"><CalendarDays size={19} /></span><b>Book appointment</b><small>Schedule a patient visit</small></button>
                <button onClick={() => setActive("Patients")}><span className="quick-icon q-green"><Users size={19} /></span><b>Add new patient</b><small>Create a patient profile</small></button>
                <button onClick={() => setActive("Medical records")}><span className="quick-icon q-purple"><FileText size={19} /></span><b>Medical records</b><small>View patient histories</small></button>
                <button onClick={() => setActive("Billing")}><span className="quick-icon q-orange"><ClipboardList size={19} /></span><b>Create invoice</b><small>Manage billing & payments</small></button>
              </div>
            </section>
          </div> : <ModulePage active={active} appointments={appointments} doctors={doctors} patients={patients} records={records} invoices={invoices} medicines={medicines} onBook={() => { setBookingSource("web"); setShowBooking(true); }} />}
        </div>
      </main>
      <button className="chat-fab" onClick={() => setChatOpen(true)} aria-label="Open Carepoint assistant"><MessageCircle size={21} /><span>Carepoint AI</span><i /></button>
      {chatOpen && <ChatWidget onClose={() => setChatOpen(false)} user={user} onBook={() => { setChatOpen(false); setBookingSource("chatbot"); setShowBooking(true); }} />}
      {showBooking && <BookingModal source={bookingSource} doctors={doctors} patients={patients} onClose={() => setShowBooking(false)} onBooked={(item) => { setAppointments((old) => [item, ...old]); setShowBooking(false); }} user={user} />}
    </div>
  );
}

function initials(name = "") { return name.replace(/^Dr\.\s*/i, "").split(/[\s@.]+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join("").toUpperCase() || "CP"; }
function StatCard({ title, value, delta, note, icon: Icon, tint, direction }) {
  return <article className="stat-card"><div className="stat-top"><span>{title}</span><span className={`stat-icon ${tint}`}><Icon size={18} /></span></div><div className="stat-value">{value}</div><div className="stat-meta"><span className={`stat-delta ${direction}`}>{direction === "up" ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}{delta}</span><span>{note}</span></div><div className={`sparkline ${tint}`}><svg viewBox="0 0 120 30" preserveAspectRatio="none"><path d="M0 24 C12 20,14 23,23 17 S37 21,47 12 S61 19,72 11 S91 18,99 8 S110 12,120 3" /></svg></div></article>;
}
function StatusBadge({ status }) {
  const normalized = (status || "confirmed").toLowerCase().replace("_", " ");
  return <span className={`status-badge ${normalized.replace(" ", "-")}`}><i />{normalized.replace(/\b\w/g, (letter) => letter.toUpperCase())}</span>;
}
function ModulePage({ active, appointments, doctors, patients, records, invoices, medicines, onBook }) {
  const [query, setQuery] = useState("");
  const config = {
    Appointments: { title: "Appointment schedule", description: "Upcoming visits and booking status", columns: ["Patient", "Doctor", "Date", "Time", "Status"], rows: appointments.map((item) => [item.patient_name || item.patient?.name, item.doctor_name || item.doctor?.name, item.date, item.time_slot, item.status]) },
    Patients: { title: "Patient directory", description: "Patient profiles and contact details", columns: ["Patient", "Email", "Date of birth", "Blood group", "Allergies"], rows: patients.map((item) => [item.name, item.email, item.dob || "—", item.blood_group || "—", item.allergies || "—"]) },
    Doctors: { title: "Care team", description: "Specialists and clinic availability", columns: ["Doctor", "Speciality", "Qualifications", "Availability"], rows: doctors.map((item) => [item.name, item.speciality, item.qualification || "—", item.availability || "By appointment"]) },
    "Medical records": { title: "Medical records", description: "Clinical visit history and treatment notes", columns: ["Visit date", "Patient ID", "Diagnosis", "Prescription", "Vitals"], rows: records.map((item) => [item.visit_date, item.patient_id, item.diagnosis, item.prescription || "—", item.vitals || "—"]) },
    Billing: { title: "Invoices & payments", description: "Patient billing and payment status", columns: ["Invoice", "Patient ID", "Amount", "Status", "Created"], rows: invoices.map((item) => [`#${item.invoice_id}`, item.patient_id, `$${Number(item.amount).toFixed(2)}`, item.status, item.created_at?.slice(0, 10)]) },
    Pharmacy: { title: "Pharmacy inventory", description: "Medicine stock and unit pricing", columns: ["Medicine", "Stock", "Unit price"], rows: medicines.map((item) => [item.name, item.stock, `$${Number(item.price).toFixed(2)}`]) },
  }[active];
  const visibleRows = config?.rows.filter((row) => row.some((cell) => String(cell ?? "").toLowerCase().includes(query.toLowerCase()))) || [];
  if (!config) return <div className="panel empty-module"><ClipboardList size={23} /><h2>{active}</h2><p>This workspace area is ready for your team.</p></div>;
  return <section className="panel module-panel"><div className="panel-heading"><div><h2>{config.title}</h2><p>{config.description}</p></div><div className="module-tools">{active === "Medical records" && <label className="module-search"><Search size={14} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search visit history" /></label>}{active === "Appointments" && <button className="button button-primary" onClick={onBook}><Plus size={15} /> New appointment</button>}</div></div>{visibleRows.length ? <div className="table-wrap"><table><thead><tr>{config.columns.map((column) => <th key={column}>{column.toUpperCase()}</th>)}</tr></thead><tbody>{visibleRows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{j === row.length - 1 && active === "Appointments" ? <StatusBadge status={cell} /> : cell || "—"}</td>)}</tr>)}</tbody></table></div> : <div className="empty-state"><FileText size={23} /><b>{config.rows.length ? "No matching records" : `No ${active.toLowerCase()} to show yet`}</b><span>{config.rows.length ? "Try another search term." : "Connect the API and load demo data to view this workspace."}</span></div>}<div className="module-footer">{visibleRows.length} {active.toLowerCase()} shown</div></section>;
}

function Login({ onLogin, onPreview, notice }) {
  const [email, setEmail] = useState("admin@carepoint.org");
  const [password, setPassword] = useState("CarePointDemo!26");
  const [busy, setBusy] = useState(false);
  const preview = (role = "Admin") => {
    const account = demoUsers.find((item) => item.role === role);
    onPreview({ name: `${role} Demo`, role, email: account.email });
  };
  return <div className="login-page"><div className="login-art"><div className="brand login-brand"><div className="brand-mark"><HeartPulse size={22} /></div><div><b>carepoint</b><span>HEALTHCARE</span></div></div><div className="art-copy"><div className="eyebrow">CARE THAT CONNECTS</div><h1>Better care<br />starts <em>together.</em></h1><p>One intuitive platform for your team, your patients, and the moments that matter.</p><div className="art-stat"><div className="art-avatars"><i>EC</i><i>SC</i><i>MP</i><b>+</b></div><div><strong>2,400+</strong><span>patients cared for this month</span></div></div></div><div className="art-orb orb-one" /><div className="art-orb orb-two" /><div className="art-foot">Thoughtful technology. Exceptional care.</div></div><div className="login-form-side"><div className="login-form"><div className="mobile-login-brand brand"><div className="brand-mark"><HeartPulse size={22} /></div><div><b>carepoint</b><span>HEALTHCARE</span></div></div><div className="eyebrow">WELCOME BACK</div><h2>Sign in to your account</h2><p className="login-subtitle">Enter your details to access your workspace.</p><form onSubmit={async (event) => { event.preventDefault(); setBusy(true); await onLogin(email, password); setBusy(false); }}><label>Email address</label><input type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /><label>Password</label><input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /><div className="form-meta"><label className="remember"><input type="checkbox" defaultChecked /> Remember me</label><a href="#forgot">Forgot password?</a></div><button className="button button-primary login-submit" disabled={busy}>{busy ? "Signing in..." : "Sign in"} <ArrowRight size={17} /></button></form>{notice && <div className="notice-bar">{notice}</div>}<div className="demo-divider"><span />DEMO ACCESS<span /></div><div className="demo-roles">{roles.map((role) => <button key={role} onClick={() => preview(role)}>{role}</button>)}</div><div className="login-security"><ShieldCheck size={15} /> Your data is protected with secure encryption</div><div className="login-copyright">© 2026 Carepoint Health Systems</div></div></div></div>;
}

function BookingModal({ doctors, patients, onClose, onBooked, user, source }) {
  const [doctorId, setDoctorId] = useState(doctors[0]?.id || "");
  const [date, setDate] = useState(() => dateISO(1));
  const [time, setTime] = useState("09:00 AM");
  const [patientId, setPatientId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [slots, setSlots] = useState(["09:00 AM", "09:30 AM", "10:00 AM", "11:00 AM", "01:30 PM", "02:00 PM"]);
  useEffect(() => { if (!doctorId || !date) return; api(`/doctors/${doctorId}/availability?date=${date}`).then((res) => { if (res.slots?.length) { const available = res.slots.filter((slot) => slot.available).map((slot) => slot.time_slot); setSlots(available); setTime(available[0] || ""); } }).catch(() => {}); }, [doctorId, date]);
  const submit = async (event) => {
    event.preventDefault(); setLoading(true); setError("");
    const payload = { doctor_id: Number(doctorId), date, time_slot: time, source };
    if (user.role !== "Patient" && patientId) payload.patient_id = Number(patientId);
    try {
      const result = await api("/appointments", { method: "POST", body: JSON.stringify(payload) });
      onBooked({ ...result, patient_name: result.patient_name || user.name, doctor_name: result.doctor_name || doctors.find((doc) => doc.id === Number(doctorId))?.name, status: result.status || "confirmed" });
    } catch (e) {
      if (!localStorage.getItem("carepoint_token")) { onBooked({ ...payload, id: Date.now(), patient_name: user.name, doctor_name: doctors.find((doc) => doc.id === Number(doctorId))?.name, status: "confirmed" }); return; }
      setError(e.message);
    } finally { setLoading(false); }
  };
  return <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}><form className="booking-modal" onSubmit={submit}><div className="modal-heading"><div><div className="eyebrow">NEW VISIT</div><h2>Book an appointment</h2></div><button type="button" className="icon-btn" onClick={onClose}><X size={20} /></button></div><p className="modal-copy">Choose a specialist and a time that works for you.</p>{user.role !== "Patient" && <label>Patient<select value={patientId} onChange={(e) => setPatientId(e.target.value)}><option value="">Select a patient</option>{patients.map((p) => <option value={p.id} key={p.id}>{p.name}</option>)}</select></label>}<label>Specialist<select required value={doctorId} onChange={(e) => setDoctorId(e.target.value)}>{doctors.map((d) => <option value={d.id} key={d.id}>{d.name} · {d.speciality}</option>)}</select></label><div className="modal-fields"><label>Date<input type="date" min={dateISO()} value={date} onChange={(e) => setDate(e.target.value)} required /></label><label>Available time<select value={time} onChange={(e) => setTime(e.target.value)} required>{slots.map((slot) => <option key={slot}>{slot}</option>)}</select></label></div>{error && <div className="error-text">{error}</div>}<div className="modal-actions"><button className="button button-outline" type="button" onClick={onClose}>Cancel</button><button className="button button-primary" disabled={loading || !slots.length}>{loading ? "Booking..." : "Confirm appointment"} <ArrowRight size={16} /></button></div></form></div>;
}

function ChatWidget({ onClose, user, onBook }) {
  const [messages, setMessages] = useState([{ role: "assistant", content: "Hi! I’m Carepoint, your healthcare assistant. I can help with hospital services, finding a doctor, or booking an appointment. What can I help you with today?", disclaimer: true }]);
  const [value, setValue] = useState("");
  const [sending, setSending] = useState(false);
  const [urgent, setUrgent] = useState(false);
  const send = async (text = value) => {
    if (!text.trim() || sending) return;
    const prompt = text.trim();
    setMessages((old) => [...old, { role: "user", content: prompt }]);
    setValue(""); setSending(true);
    try {
      const result = await api("/chat", { method: "POST", body: JSON.stringify({ message: prompt }) });
      setMessages((old) => [...old, { role: "assistant", content: result.response, disclaimer: result.disclaimer, flagged_emergency: result.flagged_emergency }]);
      setUrgent(Boolean(result.flagged_emergency));
    } catch {
      const urgentCase = /chest pain|can't breathe|cannot breathe|stroke|unconscious|severe bleeding|overdose|choking|seizure|anaphylaxis/i.test(prompt);
      setUrgent(urgentCase);
      setMessages((old) => [...old, { role: "assistant", flagged_emergency: urgentCase, disclaimer: true, content: urgentCase ? "This may be an emergency. Call your local emergency number now or go to the nearest emergency department. Do not wait for an online response. If safe, have someone stay with you." : "I can help you find care. Please sign in to connect with live availability and appointment services. For urgent symptoms, contact your local emergency services or visit an emergency department." }]);
    } finally { setSending(false); }
  };
  return <aside className="chat-widget"><div className="chat-head"><div className="chat-bot-icon"><HeartPulse size={19} /></div><div><b>Carepoint assistant</b><span><i /> Here to help</span></div><button className="icon-btn" onClick={onClose}><X size={18} /></button></div>{urgent && <div className="urgent-alert"><b>Urgent care needed</b><span>If you may be in immediate danger, call your local emergency number now.</span></div>}<div className="chat-modes"><button onClick={() => send("What services does the hospital offer?")}>Hospital services</button><button onClick={() => { send("Help me find an appointment"); onBook(); }}>Book a visit</button><button onClick={() => send("Someone is choking and cannot breathe")}>Emergency help</button></div><div className="chat-messages">{messages.map((message, index) => <div className={`chat-message ${message.role}`} key={index}><div>{message.content}</div>{message.disclaimer && <small>This assistant does not replace a licensed doctor. For medical concerns, consult a healthcare professional.</small>}</div>)}{sending && <div className="typing"><i /><i /><i /></div>}</div><form className="chat-input" onSubmit={(e) => { e.preventDefault(); send(); }}><input value={value} onChange={(e) => setValue(e.target.value)} placeholder="Ask me anything..." /><button disabled={!value.trim() || sending} aria-label="Send message"><ArrowRight size={17} /></button></form><div className="chat-privacy"><ShieldCheck size={12} /> Your conversation is private and secure</div></aside>;
}

export default App;
