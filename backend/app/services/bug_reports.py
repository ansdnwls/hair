from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..models import BugReport, TelemetryEvent
from .storage import delete_object_url_with_retry


def purge_bug_report_attachment(db: Session, report: BugReport, reason: str):
    if report.purge_status == 'PURGED':
        return True

    attachment_url = report.attachment_url or (report.payload or {}).get('input_image_url')
    if not attachment_url:
        report.purge_status = 'PURGED'
        report.purged_at = datetime.now(timezone.utc)
        report.payload = {**(report.payload or {}), 'input_image_url': None}
        db.commit()
        return True

    ok = delete_object_url_with_retry(attachment_url, retries=3, delay_seconds=1)
    if ok:
        report.attachment_url = None
        report.purge_status = 'PURGED'
        report.purged_at = datetime.now(timezone.utc)
        report.payload = {**(report.payload or {}), 'input_image_url': None}
        db.add(
            TelemetryEvent(
                tenant_id=report.tenant_id,
                user_id=report.user_id,
                job_id=None,
                event='bug_report_attachment_purged',
                payload={'bug_report_id': str(report.id), 'reason': reason},
            )
        )
        db.commit()
        return True

    report.delete_retry_count = (report.delete_retry_count or 0) + 1
    report.purge_status = 'DELETE_FAILED'
    db.add(
        TelemetryEvent(
            tenant_id=report.tenant_id,
            user_id=report.user_id,
            job_id=None,
            event='bug_report_attachment_delete_failed',
            payload={'bug_report_id': str(report.id), 'reason': reason, 'retry_count': report.delete_retry_count},
        )
    )
    db.commit()
    return False
