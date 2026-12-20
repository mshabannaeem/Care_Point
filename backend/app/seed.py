from datetime import date, timedelta
from sqlalchemy import text
from .database import Base, SessionLocal, engine
from .models import User, Patient, Doctor, Appointment, MedicalRecord, Invoice, Medicine, DispensingRecord
from .security import hash_password


def seed():
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.query(User).count():
            print("Database already contains users; demo seed skipped.")
            return
        password = hash_password("CarePointDemo!26")
        users = [
            User(name="Alex Morgan", email="admin@carepoint.org", password_hash=password, role="admin"),
            User(name="Ethan Carter", email="doctor@carepoint.org", password_hash=password, role="doctor"),
            User(name="Taylor Brooks", email="reception@carepoint.org", password_hash=password, role="receptionist"),
            User(name="Olivia Bennett", email="patient@carepoint.org", password_hash=password, role="patient"),
            User(name="Sophia Chen", email="sophia@carepoint.org", password_hash=password, role="doctor"),
            User(name="Maya Patel", email="maya@carepoint.org", password_hash=password, role="doctor"),
            User(name="Noah Williams", email="noah@carepoint.org", password_hash=password, role="patient"),
            User(name="Emma Thompson", email="emma@carepoint.org", password_hash=password, role="patient"),
        ]
        db.add_all(users)
        db.flush()
        patient_users = [users[3], users[6], users[7]]
        patients = [Patient(user_id=u.id, dob=date(1990 + i * 5, 4 + i, 12), gender=["Female", "Male", "Female"][i], blood_group=["O+", "A+", "B+"][i], allergies=["Penicillin", "None known", "Latex"][i], emergency_contact=["Jordan Bennett - 555-0101", "Avery Williams - 555-0102", "Sam Thompson - 555-0103"][i]) for i, u in enumerate(patient_users)]
        doctors = [Doctor(user_id=users[1].id, speciality="Cardiology", qualification="MD, FACC", availability="Mon-Fri 09:00-17:00"), Doctor(user_id=users[4].id, speciality="Neurology", qualification="MD, PhD", availability="Mon-Thu 09:00-16:00"), Doctor(user_id=users[5].id, speciality="Pediatrics", qualification="MD, FAAP", availability="Mon-Fri 08:00-16:00")]
        db.add_all(patients + doctors)
        db.flush()
        for i in range(3):
            db.add(MedicalRecord(patient_id=patients[i].id, doctor_id=doctors[i].id, diagnosis=["Routine cardiovascular follow-up", "Migraine follow-up", "Annual pediatric wellness visit"][i], prescription=["Continue current medication as prescribed", "Review treatment plan with clinician", "No prescription recorded"][i], vitals=["BP 120/80 · HR 72", "BP 116/76 · HR 70", "BP 108/68 · HR 82"][i], treatment_notes="Follow-up planned; patient questions addressed.", visit_date=date.today() - timedelta(days=14 + i * 8)))
            db.add(Invoice(patient_id=patients[i].id, amount=[180.0, 240.0, 125.0][i], status=["paid", "pending", "paid"][i]))
        for patient, doctor, slot in [(patients[0], doctors[0], "09:30 AM"), (patients[1], doctors[1], "10:30 AM"), (patients[2], doctors[2], "11:00 AM")]:
            db.add(Appointment(patient_id=patient.id, doctor_id=doctor.id, date=date.today(), time_slot=slot, status="confirmed", source="web"))
        db.add_all([Medicine(name="Acetaminophen 500mg", stock=240, price=4.50), Medicine(name="Amoxicillin 250mg", stock=85, price=12.25), Medicine(name="Cetirizine 10mg", stock=130, price=6.75), Medicine(name="Ibuprofen 200mg", stock=190, price=5.20)])
        db.commit()
        print("Demo users and hospital data created. Password: CarePointDemo!26")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
