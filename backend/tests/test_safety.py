import asyncio
import pytest

from app.schemas import LoginInput
from app.services import DISCLAIMER, assistant_reply, emergency_detected


def test_emergency_terms_are_flagged():
    assert emergency_detected("I have chest pain and cannot breathe")
    assert not emergency_detected("I would like to book a cardiology visit")


def test_emergency_response_includes_urgent_direction_and_disclaimer():
    response, flagged = asyncio.run(assistant_reply("Someone is choking"))

    assert flagged is True
    assert "emergency" in response.lower()
    assert DISCLAIMER in response


def test_general_response_keeps_non_diagnostic_disclaimer():
    response, flagged = asyncio.run(assistant_reply("What clinic services are available?"))

    assert flagged is False
    assert DISCLAIMER in response


def test_fever_guidance_is_conservative_and_disclaimed():
    response, flagged = asyncio.run(assistant_reply("What can I do for a fever?"))

    assert flagged is False
    assert "fluids" in response.lower()
    assert DISCLAIMER in response


def test_login_rejects_passwords_beyond_bcrypt_byte_limit():
    with pytest.raises(ValueError):
        LoginInput(email="user@example.org", password="x" * 73)
