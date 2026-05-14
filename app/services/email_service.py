import httpx
import base64
from app.core.config import Settings

RESEND_API_URL = "https://api.resend.com/emails"

async def send_email(to: str, subject: str, text: str, attachment_path: str = None):
    """
    Send an email using Resend API.
    Optionally attach a file (given its path).
    """
    if not Settings.RESEND_API_KEY:
        raise ValueError("RESEND_API_KEY is not set")
    
    headers = {
        "Authorization": f"Bearer {Settings.RESEND_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Prepare attachments list
    attachments = []
    if attachment_path:
        with open(attachment_path, "rb") as f:
            file_data = f.read()
            encoded = base64.b64encode(file_data).decode("utf-8")
            attachments.append({
                "filename": f.name.split("/")[-1],  # just the file name
                "content": encoded,
                "content_type": "text/plain"
            })
    
    payload = {
        "from": "BookGen <onboarding@resend.dev>",
        "to": [to],
        "subject": subject,
        "html": f"""
        <html>
        <body>
            <p>{text}</p>
            <p>If you did not request this, please ignore this email.</p>
        </body>
        </html>
        """,
        "attachments": attachments
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(RESEND_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()