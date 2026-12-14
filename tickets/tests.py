from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import Ticket
from .services import workflow
from .services.workflow import WorkflowError


class WorkflowRulesTests(TestCase):
    def make_ticket(self, priority=Ticket.Priority.MEDIUM, criteria=("Done",)):
        return workflow.create_ticket("Test", priority, list(criteria))

    def make_started(self, **kwargs):
        ticket = self.make_ticket(**kwargs)
        workflow.start_ticket(ticket)
        return ticket

    def finish(self, ticket, met_all=True):
        workflow.add_note(ticket, "Worked on it")
        workflow.resolve_ticket(ticket)
        ids = [c.id for c in ticket.criteria.all()]
        workflow.close_ticket(ticket, ids if met_all else ids[:1])

    # ---- the cheats that must fail ----

    def test_ticket_needs_a_criterion(self):
        with self.assertRaises(WorkflowError):
            workflow.create_ticket("Test", Ticket.Priority.LOW, [" "])

    def test_cannot_resolve_without_starting(self):
        ticket = self.make_ticket()
        with self.assertRaises(WorkflowError):
            workflow.resolve_ticket(ticket)

    def test_cannot_close_without_resolving(self):
        ticket = self.make_started()
        with self.assertRaises(WorkflowError):
            workflow.close_ticket(ticket, [])

    def test_cannot_resolve_without_a_work_note(self):
        ticket = self.make_started()
        with self.assertRaises(WorkflowError):
            workflow.resolve_ticket(ticket)

    def test_hold_needs_a_note(self):
        ticket = self.make_started()
        with self.assertRaises(WorkflowError):
            workflow.put_on_hold(
                ticket, "vendor", timezone.now() + timedelta(days=1), "  "
            )

    def test_extension_limit(self):
        ticket = self.make_started(priority=Ticket.Priority.HIGH)
        workflow.extend_deadline(ticket, "Bigger than expected")
        workflow.extend_deadline(ticket, "Vendor found more issues")
        with self.assertRaises(WorkflowError):
            workflow.extend_deadline(ticket, "Third time")

    def test_cannot_extend_after_deadline_passed(self):
        ticket = self.make_started()
        Ticket.objects.filter(pk=ticket.pk).update(
            deadline=timezone.now() - timedelta(minutes=1)
        )
        with self.assertRaises(WorkflowError):
            workflow.extend_deadline(ticket, "Too late")

    # ---- the clock ----

    def test_hold_pauses_the_clock(self):
        ticket = self.make_started()
        workflow.put_on_hold(
            ticket, "delivery", timezone.now() + timedelta(days=1), "Waiting on customs"
        )
        Ticket.objects.filter(pk=ticket.pk).update(
            held_since=timezone.now() - timedelta(hours=2)
        )
        workflow.resume_ticket(ticket)
        shift = ticket.deadline - ticket.original_deadline
        self.assertLess(abs((shift - timedelta(hours=2)).total_seconds()), 5)

    # ---- the points ----

    def test_instant_resolve_earns_no_speed_bonus(self):
        ticket = self.make_started()
        self.finish(ticket)
        self.assertEqual(ticket.points_awarded, 20)

    def test_real_work_earns_speed_bonus(self):
        ticket = self.make_started()
        Ticket.objects.filter(pk=ticket.pk).update(
            started_at=timezone.now() - timedelta(hours=1)
        )
        self.finish(ticket)
        self.assertGreater(ticket.points_awarded, 20)

    def test_half_the_criteria_halves_the_points(self):
        ticket = self.make_started(criteria=("One", "Two"))
        self.finish(ticket, met_all=False)
        self.assertEqual(ticket.points_awarded, 10)

    def test_late_ticket_loses_half_the_points(self):
        ticket = self.make_started()
        Ticket.objects.filter(pk=ticket.pk).update(
            deadline=timezone.now() - timedelta(hours=1)
        )
        self.finish(ticket)
        self.assertEqual(ticket.points_awarded, 10)