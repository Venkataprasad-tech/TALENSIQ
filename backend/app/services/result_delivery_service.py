from __future__ import annotations

import asyncio
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from html import escape
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.admin import Admin
from app.models.candidate import Candidate
from app.models.evaluation import InterviewEvaluation
from app.models.interview import Interview
from app.models.result_delivery import CandidateReport, ResultEmailDelivery
from app.services.report_pdf_service import (
    build_report_pdf,
    performance_level,
    report_pdf_filename,
)

TEMPLATE_VERSION = "stage-11-v2-pdf"
# Name shown as the sender in the candidate's inbox. Fixed to the brand name so an
# old SMTP_FROM_NAME value in .env can never show the previous product name.
EMAIL_SENDER_NAME = "TALENSIQ"


def validate_release(interview: Interview, evaluation: InterviewEvaluation | None) -> None:
    if interview.status != "completed":
        raise HTTPException(status_code=409, detail="Only completed interviews can be released.")
    if evaluation is None or evaluation.status != "COMPLETED" or evaluation.overall_score is None:
        raise HTTPException(
            status_code=409,
            detail="A complete Stage 10 evaluation is required before releasing results.",
        )


def build_snapshot(interview: Interview, candidate: Candidate, evaluation: InterviewEvaluation) -> dict:
    """Use saved evaluation columns only. Deliberately excludes transcript/internal notes."""
    validate_release(interview, evaluation)
    dimensions = {
        "answer_correctness": evaluation.answer_correctness_score,
        "technical_knowledge": evaluation.technical_knowledge_score,
        "problem_solving_and_reasoning": evaluation.reasoning_score,
        "communication_clarity": evaluation.communication_score,
        "skill_and_role_alignment": evaluation.role_alignment_score,
    }
    return {
        "candidate_name": candidate.full_name,
        "job_role": interview.role,
        "interview_date": (interview.completed_at or interview.started_at or interview.created_at).isoformat(),
        "interview_status": interview.status,
        "evaluation_completion_status": evaluation.status,
        "overall_score": evaluation.overall_score,
        "skill_assessment": {key: score for key, score in dimensions.items() if score is not None},
        "strengths": list(evaluation.strengths or []),
        "improvement_areas": list(evaluation.suggested_improvements or []),
        "evaluation_summary": evaluation.summary,
    }


def report_response(report: CandidateReport) -> dict:
    return {
        "id": str(report.id), "interview_id": str(report.interview_id), "version": report.version,
        "approved_at": report.approved_at, "released_at": report.released_at, "report": report.snapshot,
    }


def delivery_response(delivery: ResultEmailDelivery | None) -> dict:
    if delivery is None:
        return {"status": "NOT_SENT"}
    return {
        "id": str(delivery.id), "status": delivery.status, "recipient_email": delivery.recipient_email,
        "template_version": delivery.template_version, "attempt_number": delivery.attempt_number,
        "sent_at": delivery.sent_at, "requested_at": delivery.requested_at,
        "provider_message_id": delivery.provider_message_id, "error_detail": delivery.error_detail,
    }


def result_pdf(report: CandidateReport) -> tuple[str, bytes]:
    """Render the approved report snapshot as a PDF. Returns (filename, bytes)."""
    pdf = build_report_pdf(report.snapshot, report_id=str(report.id), version=report.version)
    return report_pdf_filename(report.snapshot), pdf


def _email_content(report: CandidateReport) -> tuple[str, str, str]:
    snapshot = report.snapshot
    score = snapshot.get("overall_score")
    level, _ = performance_level(score)
    score_line = f"Overall score: {score:g}/100  |  Level: {level}" if isinstance(score, (int, float)) else ""
    subject = "Your TALENSIQ Interview Results Are Available"
    text = (
        f"Hello {snapshot['candidate_name']},\n\nYour interview results for {snapshot['job_role']} are ready.\n\n"
        + (f"{score_line}\n\n" if score_line else "")
        + "Your score report is attached to this email as a PDF. It shows your level, your skill-wise scores, "
        "your strengths and the areas to work on, so you can see where you stand and what to improve next.\n\n"
        "TALENSIQ Team\nUnderstand Talent. Evaluate Potential."
    )
    score_html = (
        f"<p style=\"margin:0 0 14px;padding:12px 14px;background:#fff1e8;border-radius:8px;\">"
        f"<strong>Overall score:</strong> {escape(f'{score:g}')}/100 &nbsp;|&nbsp; <strong>Level:</strong> {escape(level)}</p>"
        if isinstance(score, (int, float)) else ""
    )
    html = (
        f"<p>Hello {escape(snapshot['candidate_name'])},</p>"
        f"<p>Your interview results for <strong>{escape(snapshot['job_role'])}</strong> are ready.</p>"
        f"{score_html}"
        "<p>Your <strong>score report is attached as a PDF</strong>. It shows your level, skill-wise scores, "
        "strengths and the areas to work on, so you can see where you stand and what to improve next.</p>"
        "<p>TALENSIQ Team<br><em>Understand Talent. Evaluate Potential.</em></p>"
    )
    return subject, text, html


def _smtp_send(
    subject: str,
    text: str,
    html: str,
    recipient: str,
    attachments: list[tuple[str, bytes]] | None = None,
) -> str | None:
    if not (settings.smtp_host and settings.smtp_from_email):
        raise RuntimeError("SMTP is not configured. Set SMTP_HOST and SMTP_FROM_EMAIL before sending results.")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"{EMAIL_SENDER_NAME} <{settings.smtp_from_email}>"
    message["To"] = recipient
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    for filename, content in attachments or []:
        message.add_attachment(content, maintype="application", subtype="pdf", filename=filename)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password or "")
        server.send_message(message)
    return message.get("Message-ID")


async def latest_delivery(db: AsyncSession, report_id: UUID) -> ResultEmailDelivery | None:
    result = await db.execute(
        select(ResultEmailDelivery).where(ResultEmailDelivery.report_id == report_id)
        .order_by(ResultEmailDelivery.requested_at.desc()).limit(1)
    )
    return result.scalar_one_or_none()


async def send_report_email(
    db: AsyncSession, report: CandidateReport, candidate: Candidate, admin: Admin, *, resend: bool = False
) -> ResultEmailDelivery:
    if not candidate.is_verified:
        raise HTTPException(status_code=409, detail="The candidate email address is not verified.")
    previous = await latest_delivery(db, report.id)
    if previous and previous.status in {"PENDING", "SENDING"}:
        raise HTTPException(status_code=409, detail="A result email is already being sent.")
    if previous and previous.status == "SENT" and not resend:
        raise HTTPException(status_code=409, detail="Results have already been sent. Use the explicit resend action.")
    attempt = (previous.attempt_number if previous else 0) + 1
    delivery = ResultEmailDelivery(
        report_id=report.id, candidate_id=candidate.id, interview_id=report.interview_id,
        evaluation_id=report.evaluation_id, recipient_email=candidate.email, status="SENDING",
        template_version=TEMPLATE_VERSION, attempt_number=attempt, requested_by_admin_id=admin.id,
        requested_at=datetime.now(timezone.utc),
    )
    db.add(delivery)
    await db.commit()
    await db.refresh(delivery)
    try:
        subject, text, html = _email_content(report)
        # Build the PDF first: if it cannot be generated the send fails visibly
        # (status FAILED + error detail) instead of e-mailing without the report.
        pdf_name, pdf_bytes = await asyncio.to_thread(result_pdf, report)
        delivery.provider_message_id = await asyncio.to_thread(
            _smtp_send, subject, text, html, candidate.email, [(pdf_name, pdf_bytes)]
        )
        delivery.status = "SENT"
        delivery.sent_at = datetime.now(timezone.utc)
        delivery.error_detail = None
    except Exception as exc:
        delivery.status = "FAILED"
        delivery.error_detail = str(exc)[:4000]
    await db.commit()
    await db.refresh(delivery)
    return delivery