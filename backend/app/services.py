import smtplib
from email.message import EmailMessage
from datetime import date
import httpx
from .config import settings

DISCLAIMER = "This assistant does not replace a licensed doctor and cannot diagnose or prescribe. Please consult a qualified healthcare professional for medical advice."
EMERGENCY_TERMS = (
    "chest pain", "can't breathe", "cannot breathe", "difficulty breathing", "shortness of breath",
    "stroke", "face drooping", "unconscious", "not breathing", "severe bleeding", "choking",
    "overdose", "suicidal", "suicide", "seizure", "anaphylaxis", "swelling tongue",
    "blue lips", "fever and stiff neck", "fever with confusion", "newborn fever",
)


def emergency_detected(message: str) -> bool:
    lower = message.lower()
    return any(term in lower for term in EMERGENCY_TERMS)


def first_aid_reply(message: str) -> str:
    lower = message.lower()
    if "chok" in lower:
        return "If the person cannot cough, speak, or breathe, call emergency services now. For an adult or child over 1 year, give 5 firm back blows followed by 5 abdominal thrusts; repeat until help arrives. Do not perform blind finger sweeps. For an infant, use 5 back blows and 5 chest thrusts. If they become unresponsive, begin CPR if trained."
    if "burn" in lower:
        return "Cool the burn under clean, cool running water for 20 minutes. Remove nearby jewelry or clothing unless stuck to the skin. Do not use ice, butter, or creams; cover loosely with a clean dressing. Seek urgent care for large, deep, facial, hand, genital, electrical, or chemical burns."
    if "bleed" in lower:
        return "Call emergency services for heavy bleeding. Apply firm, continuous direct pressure with clean cloth or gauze; add layers if it soaks through. Do not remove embedded objects. If safe, have the person lie down and keep them warm while help is coming."
    if "fever" in lower:
        return "For a mild fever, encourage rest, fluids, and light clothing; avoid ice baths and alcohol rubs. Follow medicine labels and ask a pharmacist or clinician before giving medicine to a child. Seek urgent medical care for a baby under 3 months with a fever, trouble breathing, confusion, a stiff neck, a seizure, or signs of dehydration."
    return "Move to a safe place and contact your local emergency service or urgent-care provider for personalized instructions. Do not delay care if symptoms worsen."


async def assistant_reply(message: str) -> tuple[str, bool]:
    emergency = emergency_detected(message)
    if emergency:
        content = first_aid_reply(message) + " This may be an emergency: call your local emergency number now or go to the nearest emergency department."
    elif settings.llm_api_key:
        system = ("You are Carepoint, a healthcare navigation assistant, not a clinician. Do not diagnose, prescribe, or give individualized treatment. "
                  "For emergencies, tell the user to contact local emergency services immediately. Help with hospital services and booking. "
                  f"Append this exact disclaimer to every response: {DISCLAIMER}")
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers={
                "x-api-key": settings.llm_api_key, "anthropic-version": "2023-06-01", "content-type": "application/json",
            }, json={"model": settings.llm_model, "max_tokens": 400, "system": system, "messages": [{"role": "user", "content": message}]})
            response.raise_for_status()
            content = "".join(part.get("text", "") for part in response.json().get("content", []))
    else:
        lower = message.lower()
        if any(word in lower for word in ("appointment", "available", "book", "schedule")):
            content = "I can help you find a clinician. Share a specialty and preferred date, or use the appointment form to see live openings."
        elif any(word in lower for word in ("service", "department", "hours", "timing", "hospital")):
            content = "Carepoint offers primary care, cardiology, neurology, pediatrics, and pharmacy services. Clinic hours are Monday–Friday, 8:00 AM–6:00 PM. Ask me to help find a specialist or book a visit."
        elif any(word in lower for word in ("burn", "bleed", "chok", "fever")):
            content = first_aid_reply(message)
        else:
            content = "I can help with hospital services, finding a specialist, and appointment booking. For symptoms or medicine questions, please contact a licensed healthcare professional."
    if DISCLAIMER.lower() not in content.lower():
        content = f"{content.rstrip()} {DISCLAIMER}"
    return content, emergency


def send_email(to: str, subject: str, body: str) -> bool:
    if not settings.smtp_host:
        return False
    message = EmailMessage()
    message["Subject"], message["From"], message["To"] = subject, settings.smtp_from, to
    message.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_username:
            smtp.login(settings.smtp_username, settings.smtp_password)
        smtp.send_message(message)
    return True
