from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from ..models import Criterion, Note, Ticket
from . import sla
from .points import calculate_points


class WorkflowError(Exception):
    """Raised when someone tries to break the ticket rules."""


def _fmt(moment):
    return timezone.localtime(moment).strftime("%d %b %Y %H:%M")


def _log(ticket, text):
    Note.objects.create(ticket=ticket, text=text, is_system=True)


def _require_status(ticket, *allowed):
    if ticket.status not in allowed:
        needed = " or ".join(Ticket.Status(s).label for s in allowed)
        raise WorkflowError(
            f"Ticket is '{ticket.get_status_display()}', but this needs: {needed}."
        )


@transaction.atomic
def create_ticket(title, priority, criteria, description=""):
    criteria = [c.strip() for c in criteria if c.strip()]
    if not criteria:
        raise WorkflowError("Add at least one acceptance criterion.")
    ticket = Ticket.objects.create(
        title=title,
        description=description,
        priority=priority,
        deadline=sla.default_deadline(priority),
    )
    Criterion.objects.bulk_create(
        [Criterion(ticket=ticket, text=c) for c in criteria]
    )
    _log(ticket, f"Ticket created. SLA deadline: {_fmt(ticket.deadline)}.")
    return ticket


@transaction.atomic
def add_note(ticket, text):
    ticket.refresh_from_db()
    if ticket.status == Ticket.Status.CLOSED:
        raise WorkflowError("Closed tickets can't be changed.")
    if not text.strip():
        raise WorkflowError("A note can't be empty.")
    return Note.objects.create(ticket=ticket, text=text.strip())


@transaction.atomic
def start_ticket(ticket):
    ticket.refresh_from_db()
    _require_status(ticket, Ticket.Status.OPEN)
    ticket.status = Ticket.Status.IN_PROGRESS
    ticket.started_at = timezone.now()
    ticket.save()
    _log(ticket, "Status changed: Open -> In Progress.")
    return ticket


@transaction.atomic
def put_on_hold(ticket, reason, follow_up, note):
    ticket.refresh_from_db()
    _require_status(ticket, Ticket.Status.IN_PROGRESS)
    if reason not in Ticket.HoldReason.values:
        raise WorkflowError("Pick a valid hold reason.")
    if follow_up <= timezone.now():
        raise WorkflowError("The follow-up date must be in the future.")
    if not note.strip():
        raise WorkflowError("Explain the hold in a note.")

    ticket.status = Ticket.Status.ON_HOLD
    ticket.hold_reason = reason
    ticket.hold_until = follow_up
    ticket.held_since = timezone.now()
    ticket.save()
    Note.objects.create(ticket=ticket, text=note.strip())
    _log(
        ticket,
        f"On hold: {Ticket.HoldReason(reason).label}. "
        f"Follow-up on {_fmt(follow_up)}.",
    )
    return ticket


@transaction.atomic
def resume_ticket(ticket):
    ticket.refresh_from_db()
    _require_status(ticket, Ticket.Status.ON_HOLD)

    held = int((timezone.now() - ticket.held_since).total_seconds())
    ticket.deadline += timedelta(seconds=held)
    ticket.total_hold_seconds += held
    ticket.status = Ticket.Status.IN_PROGRESS
    ticket.hold_reason = ""
    ticket.hold_until = None
    ticket.held_since = None
    ticket.save()
    _log(
        ticket,
        f"Resumed after {held // 60} min on hold. "
        f"Deadline moved to {_fmt(ticket.deadline)}.",
    )
    return ticket


@transaction.atomic
def extend_deadline(ticket, note):
    ticket.refresh_from_db()
    _require_status(ticket, Ticket.Status.IN_PROGRESS)
    if ticket.extension_count >= sla.MAX_EXTENSIONS:
        raise WorkflowError("No extensions left on this ticket.")
    if timezone.now() > ticket.deadline:
        raise WorkflowError("The deadline has passed; it can't be extended after the fact.")
    if not note.strip():
        raise WorkflowError("Explain why the ticket needs more time.")

    window = ticket.original_deadline - ticket.created_at
    ticket.deadline += window * sla.EXTENSION_FRACTION
    ticket.extension_count += 1
    ticket.save()
    Note.objects.create(ticket=ticket, text=note.strip())
    _log(
        ticket,
        f"Deadline extended ({ticket.extension_count}/{sla.MAX_EXTENSIONS}) "
        f"to {_fmt(ticket.deadline)}.",
    )
    return ticket


@transaction.atomic
def resolve_ticket(ticket):
    ticket.refresh_from_db()
    _require_status(ticket, Ticket.Status.IN_PROGRESS)
    if not ticket.notes.filter(is_system=False).exists():
        raise WorkflowError("Log at least one work note before resolving.")

    ticket.status = Ticket.Status.RESOLVED
    ticket.resolved_at = timezone.now()
    ticket.save()
    _log(ticket, "Status changed: In Progress -> Resolved.")
    return ticket


@transaction.atomic
def close_ticket(ticket, met_criteria_ids):
    ticket.refresh_from_db()
    _require_status(ticket, Ticket.Status.RESOLVED)

    Criterion.objects.filter(ticket=ticket, id__in=met_criteria_ids).update(is_met=True)

    ticket.points_awarded = calculate_points(ticket)
    ticket.status = Ticket.Status.CLOSED
    ticket.closed_at = timezone.now()
    ticket.save()
    _log(ticket, f"Closed. Points awarded: {ticket.points_awarded}.")
    return ticket