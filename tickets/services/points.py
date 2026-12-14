from ..models import Ticket

BASE_POINTS = {
    Ticket.Priority.LOW: 10,
    Ticket.Priority.MEDIUM: 20,
    Ticket.Priority.HIGH: 40,
    Ticket.Priority.CRITICAL: 80,
}

MAX_SPEED_BONUS = 0.5        # finishing with all the time left = +50%
LATE_MULTIPLIER = 0.5        # finishing after the deadline = half points
MIN_WORK_SECONDS = 120       # less active work time than this = no speed bonus
EXTENSION_BONUS_LOSS = 0.5   # each extension removes half of the speed bonus


def _speed_bonus(ticket):
    worked = (ticket.resolved_at - ticket.started_at).total_seconds()
    worked -= ticket.total_hold_seconds
    if worked < MIN_WORK_SECONDS:
        return 0.0

    window = (ticket.deadline - ticket.created_at).total_seconds()
    if window <= 0:
        return 0.0
    left = (ticket.deadline - ticket.resolved_at).total_seconds()
    fraction_left = max(0.0, min(1.0, left / window))

    keep = max(0.0, 1 - EXTENSION_BONUS_LOSS * ticket.extension_count)
    return MAX_SPEED_BONUS * fraction_left * keep


def calculate_points(ticket):
    base = BASE_POINTS[ticket.priority]

    criteria = list(ticket.criteria.all())
    quality = sum(c.is_met for c in criteria) / len(criteria) if criteria else 0

    if ticket.resolved_at > ticket.deadline:
        speed = LATE_MULTIPLIER
    else:
        speed = 1.0 + _speed_bonus(ticket)

    return round(base * quality * speed)