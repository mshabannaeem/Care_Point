-- Apply after 001_initial.sql on a fresh demo database.
-- All demo accounts use CarePointDemo!26 (bcrypt hash, work factor 12).
USE hms;

INSERT IGNORE INTO users (id, name, email, password_hash, role) VALUES
  (1, 'Alex Morgan', 'admin@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7yY9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'admin'),
  (2, 'Ethan Carter', 'doctor@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7yY9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'doctor'),
  (3, 'Taylor Brooks', 'reception@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7yY9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'receptionist'),
  (4, 'Olivia Bennett', 'patient@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7y9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'patient'),
  (5, 'Sophia Chen', 'sophia@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7y9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'doctor'),
  (6, 'Maya Patel', 'maya@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7y9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'doctor'),
  (7, 'Noah Williams', 'noah@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7y9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'patient'),
  (8, 'Emma Thompson', 'emma@carepoint.org', '$2b$12$korBx3l2WMm/Jpbv7y9Iu1tMEiuxWESriUinDzs/KAE8iS9nIXU6', 'patient');

INSERT IGNORE INTO patients (id, user_id, dob, gender, blood_group, allergies, emergency_contact) VALUES
  (1, 4, '1990-04-12', 'Female', 'O+', 'Penicillin', 'Jordan Bennett - 555-0101'),
  (2, 7, '1995-05-12', 'Male', 'A+', 'None known', 'Avery Williams - 555-0102'),
  (3, 8, '2000-06-12', 'Female', 'B+', 'Latex', 'Sam Thompson - 555-0103');

INSERT IGNORE INTO doctors (id, user_id, speciality, qualification, availability) VALUES
  (1, 2, 'Cardiology', 'MD, FACC', 'Mon-Fri 09:00-17:00'),
  (2, 5, 'Neurology', 'MD, PhD', 'Mon-Thu 09:00-16:00'),
  (3, 6, 'Pediatrics', 'MD, FAAP', 'Mon-Fri 08:00-16:00');

INSERT IGNORE INTO appointments (id, patient_id, doctor_id, `date`, time_slot, status, source) VALUES
  (1, 1, 1, CURRENT_DATE, '09:30 AM', 'confirmed', 'web'),
  (2, 2, 2, CURRENT_DATE, '10:30 AM', 'confirmed', 'chatbot'),
  (3, 3, 3, CURRENT_DATE, '11:00 AM', 'confirmed', 'email');

INSERT INTO medical_records (patient_id, doctor_id, diagnosis, prescription, vitals, treatment_notes, visit_date)
SELECT 1, 1, 'Routine cardiovascular follow-up', 'Continue current medication as prescribed', 'BP 120/80 · HR 72', 'Follow-up planned; patient questions addressed.', DATE_SUB(CURRENT_DATE, INTERVAL 14 DAY)
WHERE NOT EXISTS (SELECT 1 FROM medical_records WHERE patient_id = 1 AND doctor_id = 1);
INSERT INTO medical_records (patient_id, doctor_id, diagnosis, prescription, vitals, treatment_notes, visit_date)
SELECT 2, 2, 'Migraine follow-up', 'Review treatment plan with clinician', 'BP 116/76 · HR 70', 'Follow-up planned; patient questions addressed.', DATE_SUB(CURRENT_DATE, INTERVAL 22 DAY)
WHERE NOT EXISTS (SELECT 1 FROM medical_records WHERE patient_id = 2 AND doctor_id = 2);
INSERT INTO medical_records (patient_id, doctor_id, diagnosis, prescription, vitals, treatment_notes, visit_date)
SELECT 3, 3, 'Annual pediatric wellness visit', 'No prescription recorded', 'BP 108/68 · HR 82', 'Follow-up planned; patient questions addressed.', DATE_SUB(CURRENT_DATE, INTERVAL 30 DAY)
WHERE NOT EXISTS (SELECT 1 FROM medical_records WHERE patient_id = 3 AND doctor_id = 3);

INSERT IGNORE INTO invoices (invoice_id, patient_id, amount, status) VALUES
  (1, 1, 180.00, 'paid'),
  (2, 2, 240.00, 'pending'),
  (3, 3, 125.00, 'paid');

INSERT IGNORE INTO medicines (medicine_id, name, stock, price) VALUES
  (1, 'Acetaminophen 500mg', 240, 4.50),
  (2, 'Amoxicillin 250mg', 85, 12.25),
  (3, 'Cetirizine 10mg', 130, 6.75),
  (4, 'Ibuprofen 200mg', 190, 5.20);
