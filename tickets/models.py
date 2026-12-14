from django.db import models


class Ticket(models.Model):
    class Priority(models.IntegerChoices):
        LOW = 1, "Low"
        MEDIUM = 2, "Medium"
        HIGH = 3, "High"
        CRITICAL = 4, "Critical"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        ON_HOLD = "on_hold", "On Hold"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    class HoldReason(models.TextChoices):
        VENDOR = "vendor", "Waiting on vendor or third party"
        DELIVERY = "delivery", "Waiting on delivery or paperwork"
        APPROVAL = "approval", "Waiting on approval or payment"
        PERSON = "person", "Waiting on someone else"

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.IntegerField(choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)

    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    deadline = models.DateTimeField()
    original_deadline = models.DateTimeField(null=True, blank=True)
    extension_count = models.PositiveSmallIntegerField(default=0)

    hold_reason = models.CharField(max_length=20, choices=HoldReason.choices, blank=True)
    hold_until = models.DateTimeField(null=True, blank=True)
    held_since = models.DateTimeField(null=True, blank=True)
    total_hold_seconds = models.PositiveIntegerField(default=0)

    points_awarded = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["deadline"]

    def save(self, *args, **kwargs):
        if self.original_deadline is None:
            self.original_deadline = self.deadline
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Criterion(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="criteria")
    text = models.CharField(max_length=200)
    is_met = models.BooleanField(default=False)

    def __str__(self):
        return self.text


class Note(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="notes")
    text = models.TextField()
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.text[:50]