from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms import CreateTicketForm
from .models import Ticket
from .services import stats, workflow
from .services.workflow import WorkflowError


def queue(request):
    active = Ticket.objects.exclude(status=Ticket.Status.CLOSED)
    closed = Ticket.objects.filter(status=Ticket.Status.CLOSED).order_by("-closed_at")[:10]
    context = {
        "active": active,
        "closed": closed,
        "stats": stats.player_stats(),
        "now": timezone.now(),
    }
    return render(request, "tickets/queue.html", context)


def create(request):
    if request.method == "POST":
        form = CreateTicketForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            try:
                ticket = workflow.create_ticket(
                    title=data["title"],
                    priority=data["priority"],
                    criteria=data["criteria"],
                    description=data["description"],
                )
            except WorkflowError as error:
                form.add_error(None, str(error))
            else:
                messages.success(request, f"Ticket raised: {ticket.title}")
                return redirect("queue")
    else:
        form = CreateTicketForm()

    return render(
        request,
        "tickets/create.html",
        {"form": form, "stats": stats.player_stats()},
    )