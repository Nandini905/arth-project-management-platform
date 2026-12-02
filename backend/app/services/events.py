from app.models import AuditEvent, EmailJob


def record(db, actor, action, project_id=None, task_id=None, **details):
    db.add(AuditEvent(actor_id=actor.id, actor_name=actor.name, action=action,
                      project_id=project_id, task_id=task_id, details=details))


def queue_email(db, recipient, subject, body):
    db.add(EmailJob(recipient=recipient, subject=subject, body=body))
