from django.db.models import Sum

from ..models import Ticket

# (points needed, level name). Edit these to taste.
LEVELS = [
    (0, "L1 Trainee"),
    (100, "L2 Analyst"),
    (400, "L3 Specialist"),
    (1000, "L4 Engineer"),
]


def player_stats():
    total = (
        Ticket.objects.filter(status=Ticket.Status.CLOSED)
        .aggregate(total=Sum("points_awarded"))["total"]
        or 0
    )

    level_name, floor, next_at = LEVELS[0][1], 0, None
    for index, (threshold, name) in enumerate(LEVELS):
        if total >= threshold:
            level_name, floor = name, threshold
            next_at = LEVELS[index + 1][0] if index + 1 < len(LEVELS) else None

    if next_at:
        progress = round((total - floor) / (next_at - floor) * 100)
    else:
        progress = 100

    return {"total": total, "level": level_name, "next_at": next_at, "progress": progress}