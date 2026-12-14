from django.contrib import admin

from .models import Criterion, Note, Ticket


class CriterionInline(admin.TabularInline):
    model = Criterion
    extra = 1


class NoteInline(admin.TabularInline):
    model = Note
    extra = 0


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("title", "priority", "status", "deadline")
    list_filter = ("status", "priority")
    inlines = [CriterionInline, NoteInline]