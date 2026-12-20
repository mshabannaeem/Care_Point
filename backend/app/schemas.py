from datetime import date as Date
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("password")
    @classmethod
    def bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be 72 UTF-8 bytes or fewer.")
        return value


class ChatInput(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class AppointmentInput(BaseModel):
    doctor_id: int = Field(gt=0)
    patient_id: int | None = Field(default=None, gt=0)
    date: Date
    time_slot: str = Field(min_length=4, max_length=20)
    source: Literal["web", "chatbot", "email"] = "web"


class AppointmentUpdate(BaseModel):
    status: Literal["pending", "confirmed", "checked_in", "completed", "cancelled"] | None = None
    date: Date | None = None
    time_slot: str | None = Field(default=None, min_length=4, max_length=20)


class PatientCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    dob: Date | None = None
    gender: str | None = Field(default=None, max_length=30)
    blood_group: str | None = Field(default=None, max_length=5)
    allergies: str | None = Field(default=None, max_length=2000)
    emergency_contact: str | None = Field(default=None, max_length=120)

    @field_validator("password")
    @classmethod
    def bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be 72 UTF-8 bytes or fewer.")
        return value


class PatientRegister(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

    @field_validator("password")
    @classmethod
    def bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be 72 UTF-8 bytes or fewer.")
        return value


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    role: Literal["admin", "doctor", "receptionist", "patient"] | None = None


class RecordInput(BaseModel):
    patient_id: int = Field(gt=0)
    doctor_id: int | None = Field(default=None, gt=0)
    diagnosis: str = Field(min_length=2, max_length=5000)
    prescription: str | None = Field(default=None, max_length=5000)
    vitals: str | None = Field(default=None, max_length=255)
    treatment_notes: str | None = Field(default=None, max_length=5000)


class InvoiceInput(BaseModel):
    patient_id: int = Field(gt=0)
    amount: float = Field(gt=0, le=1000000)
    status: Literal["pending", "paid", "overdue"] = "pending"


class InvoiceUpdate(BaseModel):
    status: Literal["pending", "paid", "overdue"]


class MedicineInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    stock: int = Field(ge=0, le=1000000)
    price: float = Field(ge=0, le=1000000)


class MedicineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    stock: int | None = Field(default=None, ge=0, le=1000000)
    price: float | None = Field(default=None, ge=0, le=1000000)


class DispensingInput(BaseModel):
    patient_id: int = Field(gt=0)
    medicine_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=10000)


class EmailBookingInput(AppointmentInput):
    patient_email: EmailStr
    patient_name: str = Field(min_length=2, max_length=120)


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
