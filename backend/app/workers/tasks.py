from app.ai.certificate_analyzer import analyze_certificate_submission
from app.database.session import SessionLocal
from app.models import StudentActivity
from app.workers.celery_app import celery_app


@celery_app.task(name="sti.analyze_activity_evidence")
def analyze_activity_evidence_task(activity_id: str) -> dict:
    """
    Async background task for certificate metadata / OCR analysis.
    Strictly advisory: NEVER modifies `official_status`.
    """
    db = SessionLocal()
    try:
        act = db.query(StudentActivity).filter(StudentActivity.id == activity_id).first()
        if not act:
            return {"status": "not_found", "activity_id": activity_id}

        has_file = any(ev.file_id for ev in (act.evidence_items or []))
        filename = next((ev.label for ev in (act.evidence_items or []) if ev.file_id), None)

        result = analyze_certificate_submission(
            title=act.title,
            organizer=act.organizer,
            event_date_str=act.event_date.isoformat() if act.event_date else "",
            has_file=has_file,
            filename=filename,
            external_url=act.external_url,
            duplicate_match=act.is_duplicate_suspected,
        )
        # ONLY write AI advisory columns — NEVER touch official_status
        act.ai_status = result["ai_status"]
        act.ai_confidence = result["confidence"]
        act.ai_analysis = result
        db.commit()
        return result
    finally:
        db.close()
