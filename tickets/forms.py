from django import forms

from .models import Ticket


class CreateTicketForm(forms.Form):
    title = forms.CharField(max_length=200)
    description = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}), required=False
    )
    priority = forms.TypedChoiceField(
        choices=Ticket.Priority.choices,
        coerce=int,
        initial=Ticket.Priority.MEDIUM.value,
    )
    criteria = forms.CharField(
        label="Acceptance criteria (one per line)",
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def clean_criteria(self):
        lines = [
            line.strip()
            for line in self.cleaned_data["criteria"].splitlines()
            if line.strip()
        ]
        if not lines:
            raise forms.ValidationError("Add at least one criterion.")
        return lines