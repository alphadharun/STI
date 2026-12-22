from typing import Dict, List, Optional


def analyze_certificate_submission(
    title: str,
    organizer: str,
    event_date_str: str,
    has_file: bool,
    filename: Optional[str],
    external_url: Optional[str],
    duplicate_match: bool = False,
) -> Dict:
    """
    Assistive AI document check. IMPORTANT: AI must NEVER independently approve an activity.
    Produces an explainable advisory status for faculty verification review.
    Optional hooks for PyMuPDF / Tesseract OCR can populate `extracted_text` in production.
    """
    flags: List[str] = []
    confidence = 0.0
    extracted_fields = {
        "detected_title": title,
        "detected_organizer": organizer,
        "detected_date": event_date_str,
        "filename": filename or "None",
    }

    if duplicate_match:
        return {
            "ai_status": "Duplicate Suspected",
            "confidence": 0.91,
            "flags": ["A matching submission (title/date or identical certificate hash) already exists in the system."],
            "extracted_fields": extracted_fields,
            "recommendation": "Manual faculty review required to confirm this is not a duplicate submission.",
        }

    if not has_file and not external_url:
        return {
            "ai_status": "Manual Review Required",
            "confidence": 0.40,
            "flags": ["No certificate file or external verification URL attached."],
            "extracted_fields": extracted_fields,
            "recommendation": "Request supporting certificate evidence before approval.",
        }

    if has_file and filename:
        low_fn = filename.lower()
        title_words = [w for w in title.lower().split() if len(w) >= 4]
        org_words = [w for w in organizer.lower().split() if len(w) >= 4]
        name_match = any(w in low_fn for w in title_words) or any(w in low_fn for w in org_words)
        confidence = 0.86 if name_match else 0.72
        if not name_match:
            flags.append("Certificate filename does not directly mention the event title or organizer; verify content manually.")
        status = "Certificate Information Matched" if name_match else "Analysis Completed"
    else:
        confidence = 0.68
        flags.append("External link provided without uploaded certificate file.")
        status = "Analysis Completed"

    return {
        "ai_status": status,
        "confidence": round(confidence, 2),
        "flags": flags,
        "extracted_fields": extracted_fields,
        "recommendation": "Ready for human faculty verification. AI never independently approves records.",
    }
