"""Gateway WhatsApp memakai API Fonnte."""

import requests

from app.config import settings


def send_whatsapp_message(message: str, target: str = None) -> dict:
    """Kirim pesan WhatsApp lewat Fonnte API."""
    destination = target or settings.FONNTE_TARGET_PHONE
    token = settings.FONNTE_API_TOKEN
    if not token or not destination:
        print("Fonnte API Token or Target Phone is not configured.")
        return {"status": False, "reason": "Fonnte credentials not configured"}

    headers = {"Authorization": token}
    payload = {
        "target": destination,
        "message": message,
        "countryCode": "62",  # Default Indonesia
    }

    try:
        response = requests.post(settings.FONNTE_API_URL, headers=headers, data=payload, timeout=30)
        return response.json()
    except Exception as e:
        print(f"Error sending WhatsApp via Fonnte: {e}")
        return {"status": False, "reason": str(e)}
