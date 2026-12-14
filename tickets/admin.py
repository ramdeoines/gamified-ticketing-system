from django.contrib import admin

from .models import Criterion, Note, Ticket


class CriterionInline(admin.TabularInline):
    model = Criterion
    extra = 1


class NoteInline(admin.TabularInline):
    model = Note
    extra = 0
    readonly_fields = ("is_system", "created_at")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("title", "priority", "status", "deadline")
    list_filter = ("status", "priority")
    inlines = [CriterionInline, NoteInline]
    readonly_fields = (
        "status",
        "created_at",
        "started_at",
        "resolved_at",
        "closed_at",
        "original_deadline",
        "extension_count",
        "hold_reason",
        "hold_until",
        "held_since",
        "total_hold_seconds",
        "points_awarded",
    )