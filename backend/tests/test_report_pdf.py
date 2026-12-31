"""Tests for the TALENSIQ candidate PDF score report and its e-mail attachment."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.services.report_pdf_service import (
    build_report_pdf,
    performance_level,
    report_pdf_filename,
)

SNAPSHOT = {
    "candidate_name": "Asha Rao",
    "job_role": "Backend Developer",
    "interview_date": "2026-12-17T09:14:40+00:00",
    "overall_score": 72.4,
    "skill_assessment": {
        "answer_correctness": 3.8,
        "technical_knowledge": 3.2,
        "problem_solving_and_reasoning": 4.1,
        "communication_clarity": 2.6,
        "skill_and_role_alignment": 3.5,
    },
    "strengths": ["Clear explanation of REST design."],
    "improvement_areas": ["Go deeper on concurrency."],
    "evaluation_summary": "Solid fundamentals with room to grow.",
}


@pytest.mark.parametrize(
    ("score", "level"),
    [(95, "Expert"), (85, "Expert"), (72, "Advanced"), (55, "Proficient"), (40, "Developing"), (10, "Foundational"), (None, "Foundational")],
)
def test_performance_level_bands(score, level):
    assert performance_level(score)[0] == level


def test_build_report_pdf_is_a_valid_pdf():
    pdf = build_report_pdf(SNAPSHOT, report_id="a1b2c3d4-0000", version=2)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 3000


def test_build_report_pdf_handles_sparse_and_non_latin_snapshots():
    sparse = {"candidate_name": "X", "job_role": "Dev", "overall_score": 0, "strengths": [], "improvement_areas": [], "skill_assessment": {}}
    assert build_report_pdf(sparse).startswith(b"%PDF-")

    indic = dict(SNAPSHOT, strengths=["\u0ca8\u0cae\u0cb8\u0ccd\u0c95\u0cbe\u0cb0", "Good \u201cstructure\u201d \u2014 clear"])
    assert build_report_pdf(indic).startswith(b"%PDF-")


def test_report_pdf_filename_is_ascii_and_stable():
    name = report_pdf_filename(SNAPSHOT)
    assert name == "TALENSIQ-Report-backend-developer-20261217.pdf"
    assert name.isascii()


def test_smtp_send_attaches_the_pdf():
    from app.services import result_delivery_service as service

    pdf = build_report_pdf(SNAPSHOT)
    fake_settings = SimpleNamespace(
        smtp_host="smtp.test", smtp_port=587, smtp_username="u", smtp_password="p",
        smtp_from_email="no-reply@talensiq.test", smtp_from_name="SkillFitAI", smtp_use_tls=True,
    )
    server = MagicMock()
    smtp_cm = MagicMock()
    smtp_cm.__enter__.return_value = server
    with patch.object(service, "settings", fake_settings), patch.object(service.smtplib, "SMTP", return_value=smtp_cm):
        service._smtp_send("Subject", "text body", "<p>html</p>", "asha@example.com", [("report.pdf", pdf)])

    sent = server.send_message.call_args.args[0]
    attachments = [part for part in sent.iter_attachments()]
    # sender shows the brand name even if SMTP_FROM_NAME in .env still has an old value
    assert str(sent["From"]).startswith("TALENSIQ <")
    assert len(attachments) == 1
    assert attachments[0].get_content_type() == "application/pdf"
    assert attachments[0].get_filename() == "report.pdf"
    assert attachments[0].get_content().startswith(b"%PDF-")


def test_email_content_mentions_the_attachment_and_level():
    from app.services import result_delivery_service as service

    report = SimpleNamespace(snapshot=SNAPSHOT, interview_id="1234")
    with patch.object(service, "settings", SimpleNamespace(frontend_url="https://app.talensiq.test")):
        subject, text, html = service._email_content(report)
    assert "TALENSIQ" in subject
    assert "attached" in text and "Advanced" in text
    assert "PDF" in html
    # PDF is attached, so there is no "view online" link and no recruitment wording
    assert "http" not in text and "href" not in html
    assert "Recruitment" not in text and "Recruitment" not in html
    assert "TALENSIQ Team" in text