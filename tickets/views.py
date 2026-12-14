from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .forms import CreateTicketForm
from .models import Ticket
from .services import sla, stats, workflow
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


def _handle_action(request, ticket, action):
    """Pass a button press to the matching workflow function."""
    post = request.POST

    if action == "start":
        workflow.start_ticket(ticket)

    elif action == "note":
        workflow.add_note(ticket, post.get("text", ""))

    elif action == "hold":
        follow_up = parse_datetime(post.get("follow_up", ""))
        if follow_up is None:
            raise WorkflowError("Enter a valid follow-up date and time.")
        if timezone.is_naive(follow_up):
            follow_up = timezone.make_aware(follow_up)
        workflow.put_on_hold(
            ticket, post.get("reason", ""), follow_up, post.get("text", "")
        )

    elif action == "resume":
        workflow.resume_ticket(ticket)

    elif action == "extend":
        workflow.extend_deadline(ticket, post.get("text", ""))

    elif action == "resolve":
        workflow.resolve_ticket(ticket)

    elif action == "close":
        met_ids = [int(i) for i in post.getlist("met") if i.isdigit()]
        workflow.close_ticket(ticket, met_ids)
        messages.success(request, f"Ticket closed! +{ticket.points_awarded} points")

    else:
        raise WorkflowError("Unknown action.")


def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)

    if request.method == "POST":
        try:
            _handle_action(request, ticket, request.POST.get("action", ""))
        except WorkflowError as error:
            messages.error(request, str(error))
        return redirect("detail", pk=ticket.pk)

    context = {
        "ticket": ticket,
        "criteria": ticket.criteria.all(),
        "notes": ticket.notes.all(),
        "hold_reasons": Ticket.HoldReason.choices,
        "max_extensions": sla.MAX_EXTENSIONS,
        "extensions_left": sla.MAX_EXTENSIONS - ticket.extension_count,
        "stats": stats.player_stats(),
        "now": timezone.now(),
    }
    return render(request, "tickets/detail.html", context)