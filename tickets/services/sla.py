from datetime import timedelta

from django.utils import timezone

from ..models import Ticket

# Hours allowed before the deadline, by priority. Tune these to your own life.
SLA_HOURS = {
    Ticket.Priority.CRITICAL: 4,
    Ticket.Priority.HIGH: 24,
    Ticket.Priority.MEDIUM: 72,
    Ticket.Priority.LOW: 168,
}

MAX_EXTENSIONS = 2
EXTENSION_FRACTION = 0.5  # each extension adds 50% of the original time window


def default_deadline(priority):
    return timezone.now() + timedelta(hours=SLA_HOURS[priority])