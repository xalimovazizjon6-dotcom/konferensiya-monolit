import smtplib
import ssl
from email.message import EmailMessage
from typing import Tuple

from app.config import settings


def send_real_email(to_email: str, subject: str, plain_text: str, html_body: str) -> Tuple[bool, str]:
    """
    Gmail SMTP (SSL 465 / STARTTLS 587) orqali haqiqiy email yuboradi.
    Agar SMTP_USER yoki SMTP_PASS sozlanmagan bo'lsa, xato bermasdan 'not_configured' qaytaradi.
    """
    if not settings.SMTP_USER or not settings.SMTP_PASS:
        return False, "SMTP_NOT_CONFIGURED"

    from_email = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{from_email}>"
    msg["To"] = to_email
    msg.set_content(plain_text)
    msg.add_alternative(html_body, subtype="html")

    try:
        context = ssl.create_default_context()
        if settings.SMTP_PORT == 465:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, context=context, timeout=15) as server:
                server.login(settings.SMTP_USER, settings.SMTP_PASS)
                server.send_message(msg)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.starttls(context=context)
                server.login(settings.SMTP_USER, settings.SMTP_PASS)
                server.send_message(msg)
        return True, "SENT"
    except Exception as exc:
        return False, f"SMTP_ERROR: {exc}"


def send_credentials_email(full_name: str, to_email: str, username: str, password: str) -> Tuple[bool, str]:
    subject = "SciConf Uzbekistan 2026 — Kirish ma’lumotlaringiz (Login va Parol)"
    plain_text = (
        f"Assalomu alaykum, {full_name}!\n\n"
        f"Siz SciConf Uzbekistan 2026 ilmiy konferensiya portalidan muvaffaqiyatli ro‘yxatdan o‘tdingiz.\n\n"
        f"Kirish ma’lumotlaringiz:\n"
        f"  Login: {username}\n"
        f"  Email: {to_email}\n"
        f"  Parol: {password}\n\n"
        f"Tizimga kirib ilmiy maqolalaringizni topshirishingiz va ularning holatini kuzatishingiz mumkin.\n\n"
        f"Hurmat bilan,\nSciConf Uzbekistan 2026 Tashkiliy Qo‘mitasi"
    )
    html_body = f"""
    <div style="font-family: 'Segoe UI', Arial, sans-serif; max-width: 560px; margin: 0 auto; background: #0f172a; color: #f8fafc; padding: 28px; border-radius: 16px; border: 1px solid #334155;">
      <div style="font-size: 22px; font-weight: 800; color: #38bdf8; margin-bottom: 6px;">⚛️ SciConf Uzbekistan 2026</div>
      <div style="font-size: 13px; color: #94a3b8; margin-bottom: 20px;">Xalqaro ilmiy konferensiya maqolalar portali</div>
      <p style="font-size: 15px; line-height: 1.6;">Assalomu alaykum, <strong>{full_name}</strong>!</p>
      <p style="font-size: 14px; color: #cbd5e1; line-height: 1.6;">
        Ro‘yxatdan o‘tganingiz bilan tabriklaymiz! Quyida tizimga kirish uchun shaxsiy login va parolingiz keltirilgan:
      </p>
      <div style="background: #1e293b; border: 1px solid #38bdf8; border-radius: 12px; padding: 16px 20px; margin: 18px 0;">
        <div style="margin-bottom: 8px; font-size: 14px;"><span style="color:#94a3b8;">Login:</span> <strong style="color:#34d399; font-size: 16px;">{username}</strong></div>
        <div style="margin-bottom: 8px; font-size: 14px;"><span style="color:#94a3b8;">Email:</span> <strong style="color:#f8fafc;">{to_email}</strong></div>
        <div style="font-size: 14px;"><span style="color:#94a3b8;">Parol:</span> <strong style="color:#fbbf24; font-size: 16px;">{password}</strong></div>
      </div>
      <p style="font-size: 13px; color: #94a3b8;">
        Ushbu ma’lumotlarni xavfsiz saqlang. Tizimga kirib yangi maqola yuborishingiz va taqriz natijalarini kuzatishingiz mumkin.
      </p>
    </div>
    """
    return send_real_email(to_email, subject, plain_text, html_body)
