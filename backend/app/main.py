from datetime import date, datetime, timedelta
from pathlib import Path
import secrets
import smtplib
import httpx
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from . import models, schemas
from .config import settings
from .database import Base, engine, get_db
from .security import current_user, hash_password, issue_token, require_roles, verify_password
from .services import assistant_reply, send_email

app = FastAPI(title="CarePoint HMS API", version="1.0.0", description="Role-aware hospital management REST API")
app.add_middleware(CORSMiddleware, allow_origins=[origin.strip() for origin in settings.frontend_origins.split(",")], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
VALID_SLOTS = {"09:00 AM", "09:30 AM", "10:00 AM", "10:30 AM", "11:00 AM", "11:30 AM", "01:00 PM", "01:30 PM", "02:00 PM", "02:30 PM", "03:00 PM"}


@app.on_event("startup")
def startup():
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)


def audit(db: Session, user: models.User, action: str, entity: str):
    db.add(models.AuditLog(user_id=user.id, action=action, entity=entity))


def patient_for_user(db: Session, user: models.User) -> models.Patient:
    patient = db.query(models.Patient).filter_by(user_id=user.id).first()
    if not patient:
        raise HTTPException(403, "Patient profile is not available.")
    return patient


def appointment_json(item: models.Appointment, db: Session):
    patient = db.get(models.Patient, item.patient_id)
    doctor = db.get(models.Doctor, item.doctor_id)
    return {"id": item.id, "patient_id": item.patient_id, "patient_name": patient.user.name if patient else "Patient",
            "doctor_id": item.doctor_id, "doctor_name": doctor.user.name if doctor else "Doctor",
            "speciality": doctor.speciality if doctor else "", "date": item.date.isoformat(),
            "time_slot": item.time_slot, "status": item.status, "source": item.source}


def visible_patient_query(db: Session, user: models.User):
    query = db.query(models.Patient)
    if user.role == "patient":
        query = query.filter(models.Patient.user_id == user.id)
    elif user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        if not doctor:
            return query.filter(False)
        query = query.join(models.Appointment, models.Appointment.patient_id == models.Patient.id).filter(models.Appointment.doctor_id == doctor.id).distinct()
    return query


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/auth/login")
def login(payload: schemas.LoginInput, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(func.lower(models.User.email) == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    return {"access_token": issue_token(user), "token_type": "bearer", "user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role.title()}}


@app.post("/api/auth/register", status_code=201)
def register(payload: schemas.PatientRegister, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(models.User).filter(func.lower(models.User.email) == email).first():
        raise HTTPException(409, "An account with this email already exists.")
    user = models.User(name=payload.name, email=email, password_hash=hash_password(payload.password), role="patient")
    db.add(user)
    db.flush()
    patient = models.Patient(user_id=user.id)
    db.add(patient)
    db.commit()
    return {"id": patient.id, "name": user.name, "email": user.email, "role": "Patient"}


@app.get("/api/auth/me")
def me(user: models.User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role.title()}


@app.get("/api/dashboard/summary")
def dashboard(user: models.User = Depends(current_user), db: Session = Depends(get_db)):
    today = date.today()
    appts = db.query(models.Appointment)
    if user.role == "patient":
        patient = patient_for_user(db, user)
        appts = appts.filter(models.Appointment.patient_id == patient.id)
    elif user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        appts = appts.filter(models.Appointment.doctor_id == doctor.id if doctor else False)
    patients_count = db.query(func.count(models.Patient.id)).scalar() if user.role in ("admin", "receptionist") else 1
    next_month = date(today.year + 1, 1, 1) if today.month == 12 else date(today.year, today.month + 1, 1)
    month_start = datetime.combine(date(today.year, today.month, 1), datetime.min.time())
    month_end = datetime.combine(next_month, datetime.min.time())
    revenue = db.query(func.coalesce(func.sum(models.Invoice.amount), 0)).filter(models.Invoice.status == "paid", models.Invoice.created_at >= month_start, models.Invoice.created_at < month_end).scalar() if user.role in ("admin", "receptionist") else 0
    return {"patients": patients_count, "appointments_today": appts.filter(models.Appointment.date == today, models.Appointment.status != "cancelled").count(),
            "available_doctors": db.query(func.count(models.Doctor.id)).scalar(), "revenue": float(revenue or 0)}


@app.get("/api/admin/users")
def admin_users(db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin"))):
    return [{"id": account.id, "name": account.name, "email": account.email, "role": account.role, "created_at": account.created_at.isoformat()} for account in db.query(models.User).order_by(models.User.created_at.desc()).all()]


@app.patch("/api/admin/users/{user_id}")
def update_user(user_id: int, payload: schemas.UserUpdate, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin"))):
    account = db.get(models.User, user_id)
    if not account:
        raise HTTPException(404, "User not found.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(422, "Provide valid user fields to update.")
    if account.id == user.id and changes.get("role", account.role) != "admin":
        raise HTTPException(422, "You cannot remove your own administrator role.")
    for key, value in changes.items():
        setattr(account, key, value)
    if account.role == "patient" and not db.query(models.Patient).filter_by(user_id=account.id).first():
        db.add(models.Patient(user_id=account.id))
    if account.role == "doctor" and not db.query(models.Doctor).filter_by(user_id=account.id).first():
        db.add(models.Doctor(user_id=account.id, speciality="General Medicine"))
    audit(db, user, "update", "user")
    db.commit()
    return {"id": account.id, "name": account.name, "email": account.email, "role": account.role}


@app.get("/api/admin/audit-logs")
def admin_audit_logs(db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin"))):
    logs = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).limit(200).all()
    return [{"id": item.id, "user_id": item.user_id, "action": item.action, "entity": item.entity, "timestamp": item.timestamp.isoformat()} for item in logs]


@app.get("/api/admin/chat-logs")
def admin_chat_logs(db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "doctor"))):
    query = db.query(models.ChatLog)
    if user.role == "doctor":
        query = query.filter(models.ChatLog.flagged_emergency.is_(True))
    logs = query.order_by(models.ChatLog.timestamp.desc()).limit(200).all()
    return [{"id": item.id, "user_id": item.user_id, "message": item.message, "response": item.response, "timestamp": item.timestamp.isoformat(), "flagged_emergency": item.flagged_emergency} for item in logs]


@app.get("/api/doctors")
def doctors(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    return [{"id": d.id, "user_id": d.user_id, "name": d.user.name, "speciality": d.speciality, "qualification": d.qualification, "availability": d.availability} for d in db.query(models.Doctor).all()]


@app.get("/api/doctors/{doctor_id}/availability")
def availability(doctor_id: int, date: date, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    doctor = db.get(models.Doctor, doctor_id)
    if not doctor:
        raise HTTPException(404, "Doctor not found.")
    booked = {row[0] for row in db.query(models.Appointment.time_slot).filter_by(doctor_id=doctor_id, date=date).filter(models.Appointment.status != "cancelled").all()}
    slots = ["09:00 AM", "09:30 AM", "10:00 AM", "10:30 AM", "11:00 AM", "11:30 AM", "01:00 PM", "01:30 PM", "02:00 PM", "02:30 PM", "03:00 PM"]
    return {"doctor_id": doctor_id, "date": date.isoformat(), "slots": [{"time_slot": slot, "available": slot not in booked} for slot in slots]}


@app.get("/api/patients")
def list_patients(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    patients = visible_patient_query(db, user).all()
    return [{"id": p.id, "user_id": p.user_id, "name": p.user.name, "email": p.user.email, "dob": p.dob.isoformat() if p.dob else None, "gender": p.gender, "blood_group": p.blood_group, "allergies": p.allergies, "emergency_contact": p.emergency_contact} for p in patients]


@app.post("/api/patients", status_code=201)
def create_patient(payload: schemas.PatientCreate, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "receptionist"))):
    if db.query(models.User).filter_by(email=payload.email.lower()).first():
        raise HTTPException(409, "An account with this email already exists.")
    account = models.User(name=payload.name, email=payload.email.lower(), password_hash=hash_password(payload.password), role="patient")
    db.add(account)
    db.flush()
    patient = models.Patient(user_id=account.id, dob=payload.dob, gender=payload.gender, blood_group=payload.blood_group, allergies=payload.allergies, emergency_contact=payload.emergency_contact)
    db.add(patient)
    audit(db, user, "create", "patient")
    db.commit()
    return {"id": patient.id, "name": account.name, "email": account.email}


@app.get("/api/appointments")
def list_appointments(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    query = db.query(models.Appointment)
    if user.role == "patient":
        query = query.filter_by(patient_id=patient_for_user(db, user).id)
    elif user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        query = query.filter_by(doctor_id=doctor.id if doctor else 0)
    return [appointment_json(row, db) for row in query.order_by(models.Appointment.date, models.Appointment.time_slot).all()]


def create_appointment(payload: schemas.AppointmentInput, db: Session, user: models.User, forced_patient_id: int | None = None, notify: bool = True):
    patient_id = forced_patient_id
    if user.role == "patient":
        patient_id = patient_for_user(db, user).id
    elif patient_id is None:
        patient_id = payload.patient_id
    if not patient_id or not db.get(models.Patient, patient_id):
        raise HTTPException(400, "A valid patient profile is required.")
    if not db.get(models.Doctor, payload.doctor_id):
        raise HTTPException(404, "Doctor not found.")
    if payload.time_slot not in VALID_SLOTS:
        raise HTTPException(422, "Choose a time from the doctor's published appointment slots.")
    if payload.date < date.today():
        raise HTTPException(422, "Appointment date must be today or later.")
    if db.query(models.Appointment).filter_by(doctor_id=payload.doctor_id, date=payload.date, time_slot=payload.time_slot).filter(models.Appointment.status != "cancelled").first():
        raise HTTPException(409, "That doctor’s time slot is already booked.")
    item = models.Appointment(patient_id=patient_id, doctor_id=payload.doctor_id, date=payload.date, time_slot=payload.time_slot, source=payload.source)
    db.add(item)
    try:
        db.flush()
        audit(db, user, "create", "appointment")
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That doctor’s time slot is already booked.")
    db.refresh(item)
    result = appointment_json(item, db)
    notification_sent = False
    if notify and settings.smtp_host:
        patient_user = db.get(models.User, db.get(models.Patient, patient_id).user_id)
        try:
            notification_sent = send_email(patient_user.email, "Carepoint appointment confirmed", f"Hello {patient_user.name},\n\nYour appointment is booked for {payload.date} at {payload.time_slot}.\n\nCarepoint")
        except (OSError, smtplib.SMTPException) as exc:
            raise HTTPException(502, "The appointment was booked, but confirmation email could not be sent.") from exc
    result["email_notification_sent"] = notification_sent
    return result


@app.post("/api/appointments", status_code=201)
def book_appointment(payload: schemas.AppointmentInput, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "doctor", "receptionist", "patient"))):
    if payload.source == "email":
        raise HTTPException(422, "Email-sourced bookings must use the authenticated email webhook.")
    if user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        if not doctor or payload.doctor_id != doctor.id:
            raise HTTPException(403, "Doctors can only schedule appointments on their own calendar.")
    return create_appointment(payload, db, user)


@app.patch("/api/appointments/{appointment_id}")
def update_appointment(appointment_id: int, payload: schemas.AppointmentUpdate, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    item = db.get(models.Appointment, appointment_id)
    if not item:
        raise HTTPException(404, "Appointment not found.")
    if user.role == "patient" and item.patient_id != patient_for_user(db, user).id:
        raise HTTPException(403, "You can only manage your own appointments.")
    if user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        if not doctor or item.doctor_id != doctor.id:
            raise HTTPException(403, "You can only manage your own schedule.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(422, "Provide valid appointment fields to update.")
    if user.role == "patient" and changes.get("status") not in (None, "cancelled"):
        raise HTTPException(403, "Patients may only cancel their own appointments.")
    if user.role == "patient" and changes.get("status") == "cancelled" and item.status not in ("pending", "confirmed"):
        raise HTTPException(409, "This appointment can no longer be cancelled.")
    if item.status in ("cancelled", "completed") and changes:
        raise HTTPException(409, "Cancelled or completed appointments cannot be changed.")
    if "date" in changes and changes["date"] < date.today():
        raise HTTPException(422, "Appointment date must be today or later.")
    new_date, new_slot = changes.get("date", item.date), changes.get("time_slot", item.time_slot)
    if new_slot not in VALID_SLOTS:
        raise HTTPException(422, "Choose a time from the doctor's published appointment slots.")
    if (new_date, new_slot) != (item.date, item.time_slot) and db.query(models.Appointment).filter(models.Appointment.doctor_id == item.doctor_id, models.Appointment.date == new_date, models.Appointment.time_slot == new_slot, models.Appointment.id != item.id, models.Appointment.status != "cancelled").first():
        raise HTTPException(409, "That doctor’s time slot is already booked.")
    for key, value in changes.items():
        setattr(item, key, value)
    audit(db, user, "update", "appointment")
    db.commit()
    return appointment_json(item, db)


@app.get("/api/records")
def list_records(patient_id: int | None = None, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    query = db.query(models.MedicalRecord)
    if user.role == "patient":
        query = query.filter_by(patient_id=patient_for_user(db, user).id)
    elif user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        query = query.filter_by(doctor_id=doctor.id if doctor else 0)
    elif patient_id:
        query = query.filter_by(patient_id=patient_id)
    return [{"id": r.id, "patient_id": r.patient_id, "doctor_id": r.doctor_id, "diagnosis": r.diagnosis, "prescription": r.prescription, "lab_report": r.lab_report, "vitals": r.vitals, "treatment_notes": r.treatment_notes, "visit_date": r.visit_date.isoformat()} for r in query.order_by(models.MedicalRecord.visit_date.desc()).all()]


@app.post("/api/records", status_code=201)
def create_record(payload: schemas.RecordInput, db: Session = Depends(get_db), user: models.User = Depends(require_roles("doctor", "admin"))):
    doctor = db.query(models.Doctor).filter_by(user_id=user.id).first() if user.role == "doctor" else db.get(models.Doctor, payload.doctor_id) if payload.doctor_id else None
    if not doctor:
        raise HTTPException(400, "Choose a clinician profile to author this record.")
    if not db.get(models.Patient, payload.patient_id):
        raise HTTPException(404, "Patient not found.")
    if user.role == "doctor" and not db.query(models.Appointment).filter_by(patient_id=payload.patient_id, doctor_id=doctor.id).first():
        raise HTTPException(403, "You can only author records for patients on your schedule.")
    record = models.MedicalRecord(patient_id=payload.patient_id, doctor_id=doctor.id, **payload.model_dump(exclude={"patient_id", "doctor_id"}))
    db.add(record)
    audit(db, user, "create", "medical_record")
    db.commit()
    db.refresh(record)
    return {"id": record.id, "patient_id": record.patient_id, "diagnosis": record.diagnosis, "visit_date": record.visit_date.isoformat()}


@app.post("/api/records/{record_id}/upload")
async def upload_lab_report(record_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), user: models.User = Depends(require_roles("doctor", "admin", "receptionist"))):
    record = db.get(models.MedicalRecord, record_id)
    if not record:
        raise HTTPException(404, "Medical record not found.")
    if user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        if not doctor or record.doctor_id != doctor.id:
            raise HTTPException(403, "You can only upload reports to your own clinical records.")
    allowed = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}
    extension = allowed.get(file.content_type or "")
    if not extension:
        raise HTTPException(415, "Only PDF, JPEG, and PNG reports are accepted.")
    content = await file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, "Report files must be 10 MB or smaller.")
    signatures = {".pdf": content.startswith(b"%PDF-"), ".jpg": content.startswith(b"\xff\xd8\xff"), ".png": content.startswith(b"\x89PNG\r\n\x1a\n")}
    if not signatures[extension]:
        raise HTTPException(415, "The uploaded file content does not match its declared type.")
    directory = Path(settings.upload_dir).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"record-{record.id}-{secrets.token_hex(12)}{extension}"
    target = directory / filename
    target.write_bytes(content)
    record.lab_report = filename
    audit(db, user, "upload", "medical_record")
    db.commit()
    return {"filename": filename, "size": len(content)}


@app.get("/api/records/{record_id}/upload")
def download_lab_report(record_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    record = db.get(models.MedicalRecord, record_id)
    if not record or not record.lab_report:
        raise HTTPException(404, "Lab report not found.")
    if user.role == "patient" and record.patient_id != patient_for_user(db, user).id:
        raise HTTPException(403, "You can only access your own lab reports.")
    if user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        if not doctor or record.doctor_id != doctor.id:
            raise HTTPException(403, "You can only access reports for your own clinical records.")
    target = (Path(settings.upload_dir).resolve() / record.lab_report).resolve()
    if target.parent != Path(settings.upload_dir).resolve() or not target.is_file():
        raise HTTPException(404, "Lab report file is unavailable.")
    media_type = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".png": "image/png"}.get(target.suffix.lower())
    return FileResponse(target, media_type=media_type, filename=target.name)


@app.get("/api/invoices")
def list_invoices(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    query = db.query(models.Invoice)
    if user.role == "patient":
        query = query.filter_by(patient_id=patient_for_user(db, user).id)
    elif user.role not in ("admin", "receptionist"):
        raise HTTPException(403, "You do not have permission to view invoices.")
    return [{"invoice_id": item.id, "patient_id": item.patient_id, "amount": item.amount, "status": item.status, "created_at": item.created_at.isoformat()} for item in query.order_by(models.Invoice.created_at.desc()).all()]


@app.post("/api/invoices", status_code=201)
def create_invoice(payload: schemas.InvoiceInput, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "receptionist"))):
    if not db.get(models.Patient, payload.patient_id):
        raise HTTPException(404, "Patient not found.")
    invoice = models.Invoice(**payload.model_dump())
    db.add(invoice)
    audit(db, user, "create", "invoice")
    db.commit()
    db.refresh(invoice)
    return {"invoice_id": invoice.id, "patient_id": invoice.patient_id, "amount": invoice.amount, "status": invoice.status}


@app.patch("/api/invoices/{invoice_id}")
def update_invoice(invoice_id: int, payload: schemas.InvoiceUpdate, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "receptionist"))):
    invoice = db.get(models.Invoice, invoice_id)
    if not invoice:
        raise HTTPException(404, "Invoice not found.")
    invoice.status = payload.status
    audit(db, user, "update", "invoice")
    db.commit()
    return {"invoice_id": invoice.id, "patient_id": invoice.patient_id, "amount": invoice.amount, "status": invoice.status}


@app.get("/api/medicines")
def list_medicines(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    return [{"medicine_id": med.id, "name": med.name, "stock": med.stock, "price": med.price} for med in db.query(models.Medicine).all()]


@app.post("/api/medicines", status_code=201)
def create_medicine(payload: schemas.MedicineInput, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "receptionist"))):
    medicine = models.Medicine(**payload.model_dump())
    db.add(medicine)
    audit(db, user, "create", "medicine")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A medicine with this name already exists.")
    db.refresh(medicine)
    return {"medicine_id": medicine.id, "name": medicine.name, "stock": medicine.stock, "price": medicine.price}


@app.patch("/api/medicines/{medicine_id}")
def update_medicine(medicine_id: int, payload: schemas.MedicineUpdate, db: Session = Depends(get_db), user: models.User = Depends(require_roles("admin", "receptionist"))):
    medicine = db.get(models.Medicine, medicine_id)
    if not medicine:
        raise HTTPException(404, "Medicine not found.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(422, "Provide valid medicine fields to update.")
    for key, value in changes.items():
        setattr(medicine, key, value)
    audit(db, user, "update", "medicine")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A medicine with this name already exists.")
    return {"medicine_id": medicine.id, "name": medicine.name, "stock": medicine.stock, "price": medicine.price}


@app.post("/api/dispensing", status_code=201)
def dispense(payload: schemas.DispensingInput, db: Session = Depends(get_db), user: models.User = Depends(require_roles("doctor", "receptionist", "admin"))):
    medicine = db.get(models.Medicine, payload.medicine_id)
    if not medicine or not db.get(models.Patient, payload.patient_id):
        raise HTTPException(404, "Medicine or patient not found.")
    if medicine.stock < payload.quantity:
        raise HTTPException(409, "Insufficient stock.")
    medicine.stock -= payload.quantity
    record = models.DispensingRecord(**payload.model_dump())
    db.add(record)
    audit(db, user, "dispense", "medicine")
    db.commit()
    return {"id": record.id, "medicine_id": medicine.id, "remaining_stock": medicine.stock}


@app.get("/api/dispensing")
def list_dispensing(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    query = db.query(models.DispensingRecord)
    if user.role == "patient":
        query = query.filter(models.DispensingRecord.patient_id == patient_for_user(db, user).id)
    elif user.role == "doctor":
        doctor = db.query(models.Doctor).filter_by(user_id=user.id).first()
        if doctor:
            patient_ids = db.query(models.Appointment.patient_id).filter_by(doctor_id=doctor.id).subquery()
            query = query.filter(models.DispensingRecord.patient_id.in_(patient_ids))
        else:
            query = query.filter(False)
    return [{"id": item.id, "patient_id": item.patient_id, "medicine_id": item.medicine_id, "medicine_name": db.get(models.Medicine, item.medicine_id).name, "quantity": item.quantity, "dispensed_at": item.dispensed_at.isoformat()} for item in query.order_by(models.DispensingRecord.dispensed_at.desc()).all()]


@app.post("/api/chat")
async def chat(payload: schemas.ChatInput, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    try:
        response, flagged = await assistant_reply(payload.message)
    except httpx.HTTPError as exc:
        raise HTTPException(502, "The assistant service is temporarily unavailable.") from exc
    log = models.ChatLog(user_id=user.id, message=payload.message, response=response, flagged_emergency=flagged)
    db.add(log)
    if flagged:
        audit(db, user, "emergency_flag", "chat_log")
    db.commit()
    return {"response": response, "disclaimer": True, "flagged_emergency": flagged, "chat_log_id": log.id}


@app.post("/api/email/appointments", status_code=201)
def email_booking(payload: schemas.EmailBookingInput, x_webhook_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    expected = settings.email_webhook_secret
    if not expected or not x_webhook_secret or not secrets.compare_digest(x_webhook_secret, expected):
        raise HTTPException(401, "Valid email booking webhook credentials are required.")
    if not settings.smtp_host:
        raise HTTPException(503, "SMTP is not configured; email bookings cannot be confirmed.")
    patient = db.query(models.Patient).join(models.User).filter(func.lower(models.User.email) == payload.patient_email.lower()).first()
    if not patient:
        raise HTTPException(404, "No patient account matches the booking email.")
    actor = db.query(models.User).filter_by(id=patient.user_id).first()
    booking = schemas.AppointmentInput(doctor_id=payload.doctor_id, patient_id=patient.id, date=payload.date, time_slot=payload.time_slot, source="email")
    item = create_appointment(booking, db, actor, forced_patient_id=patient.id, notify=False)
    try:
        sent = send_email(payload.patient_email, "Carepoint appointment confirmed", f"Hello {payload.patient_name},\n\nYour appointment is booked for {payload.date} at {payload.time_slot}.\n\nCarepoint")
    except (OSError, smtplib.SMTPException) as exc:
        raise HTTPException(502, "The appointment was booked, but confirmation email could not be sent.") from exc
    if not sent:
        raise HTTPException(502, "The appointment was booked, but confirmation email could not be sent.")
    item["email_notification_sent"] = sent
    return item


@app.post("/api/email/reminders")
def send_appointment_reminders(x_webhook_secret: str | None = Header(default=None), db: Session = Depends(get_db)):
    expected = settings.email_webhook_secret
    if not expected or not x_webhook_secret or not secrets.compare_digest(x_webhook_secret, expected):
        raise HTTPException(401, "Valid email reminder webhook credentials are required.")
    if not settings.smtp_host:
        raise HTTPException(503, "SMTP is not configured; appointment reminders cannot be sent.")
    tomorrow = date.today() + timedelta(days=1)
    appointments = db.query(models.Appointment).filter(models.Appointment.date == tomorrow, models.Appointment.status.in_(("pending", "confirmed")), models.Appointment.reminder_sent_at.is_(None)).all()
    sent = 0
    for item in appointments:
        patient = db.get(models.Patient, item.patient_id)
        account = db.get(models.User, patient.user_id) if patient else None
        if account and send_email(account.email, "Carepoint appointment reminder", f"Hello {account.name},\n\nReminder: your appointment is tomorrow, {item.date}, at {item.time_slot}.\n\nCarepoint"):
            item.reminder_sent_at = datetime.utcnow()
            db.commit()
            sent += 1
    return {"appointments_due": len(appointments), "reminders_sent": sent}
