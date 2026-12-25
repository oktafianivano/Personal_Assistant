import os
import requests
from dotenv import load_dotenv

load_dotenv()

FONNTE_API_TOKEN = os.getenv("FONNTE_API_TOKEN", "")
FONNTE_TARGET_PHONE = os.getenv("FONNTE_TARGET_PHONE", "")

def send_whatsapp_message(message: str, target: str = None) -> dict:
    """
    Send WhatsApp message using Fonnte API.
    """
    destination = target or FONNTE_TARGET_PHONE
    if not FONNTE_API_TOKEN or not destination:
        print("Fonnte API Token or Target Phone is not configured.")
        return {"status": False, "reason": "Fonnte credentials not configured"}

    url = "https://api.fonnte.com/send"
    headers = {
        "Authorization": FONNTE_API_TOKEN
    }
    payload = {
        "target": destination,
        "message": message,
        "countryCode": "62",  # Default Indonesia
    }

    try:
        response = requests.post(url, headers=headers, data=payload, timeout=30)
        result = response.json()
        return result
    except Exception as e:
        print(f"Error sending WhatsApp via Fonnte: {e}")
        return {"status": False, "reason": str(e)}
