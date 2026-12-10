from typing import Optional
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Notification, Paper
from app.services.email_service import send_real_email


def build_acceptance_message(paper: Paper, custom_note: Optional[str] = None) -> tuple[str, str]:
    """Maqola qabul qilinganligi haqida rasmiy va ilhomlantiruvchi xabarnoma matnini yaratadi."""
    avg_score = None
    if paper.reviews:
        avg_score = round(sum(r.score for r in paper.reviews) / len(paper.reviews), 2)

    score_line = (
        f"Ekspertlar kengashining o‘rtacha bahosi: {avg_score}/10.\n"
        if avg_score is not None
        else ""
    )
    doi_line = f"Biriktirilgan DOI: {paper.doi}\n" if paper.doi else ""
    note_line = f"\nQo‘shimcha eslatma: {custom_note}\n" if custom_note else ""

    subject = f"Tabriklaymiz! Maqolangiz qabul qilindi — «{paper.title}»"
    message = (
        f"Hurmatli {paper.author.full_name} ({paper.author.academic_title}),\n\n"
        f"Sizning «{paper.title}» nomli ilmiy maqolangiz «{paper.track}» sho‘basi bo‘yicha "
        f"SciConf Uzbekistan 2026 xalqaro ilmiy konferensiyasiga muvaffaqiyatli QABUL QILINDI!\n\n"
        f"{score_line}"
        f"{doi_line}"
        f"Keyingi qadam: yakuniy camera-ready nusxani va taqdimot slaydlarini konferensiya portaliga yuklang."
        f"{note_line}\n"
        f"Ilmiy faoliyatingizda ulkan zafarlar tilaymiz!\n"
        f"— SciConf Uzbekistan 2026 Tashkiliy Qo‘mitasi"
    )
    return subject, message


def send_paper_acceptance_notification(
    db: Session,
    paper: Paper,
    channel: str = "email",
    custom_note: Optional[str] = None,
    event_type: str = "paper_accepted",
) -> Notification:
    """
    1-bosqich (Monolit): Xabarnomani bevosita shu jarayon ichida yaratadi va bazaga yozadi.
    3-bosqichda ushbu funksiya alohida Microservice / Serverless REST API ga o‘tkaziladi.
    """
    subject, message = build_acceptance_message(paper, custom_note=custom_note)

    delivery_status = "sent" if settings.NOTIFICATION_MODE == "monolith" else "queued"
    if channel == "email" and settings.SMTP_USER and settings.SMTP_PASS:
        html_msg = (
            f"<div style='font-family:Segoe UI,Arial,sans-serif;max-width:580px;margin:0 auto;"
            f"background:#0f172a;color:#f8fafc;padding:24px;border-radius:14px;'>"
            f"<h2 style='color:#34d399;margin-top:0;'>🏆 {subject}</h2>"
            f"<pre style='white-space:pre-wrap;font-family:inherit;font-size:14px;color:#e2e8f0;line-height:1.6;'>{message}</pre>"
            f"</div>"
        )
        ok, _ = send_real_email(paper.author.email, subject, message, html_msg)
        delivery_status = "sent_email" if ok else "sent"

    notif = Notification(
        paper_id=paper.id,
        recipient_name=paper.author.full_name,
        recipient_email=paper.author.email,
        event_type=event_type,
        subject=subject,
        message=message,
        channel=channel,
        delivery_status=delivery_status,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif
