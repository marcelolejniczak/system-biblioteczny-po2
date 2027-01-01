from django import forms
from django.db.models import Exists, OuterRef

from catalog.models import BookCopy

from .models import Loan
from .services import LOAN_PERIOD_CHOICES


class LoanAssignForm(forms.Form):
    copy = forms.ModelChoiceField(
        label="Available Copy",
        queryset=BookCopy.objects.none(),
        empty_label="Select a copy...",
    )
    loan_period_days = forms.TypedChoiceField(
        label="Loan Period",
        choices=LOAN_PERIOD_CHOICES,
        coerce=int,
        initial=14,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        open_loans = Loan.objects.filter(
            copy=OuterRef("pk"),
            returned_at__isnull=True,
        )
        self.fields["copy"].queryset = (
            BookCopy.objects.select_related("book")
            .filter(status=BookCopy.Status.AVAILABLE)
            .annotate(has_open_loan=Exists(open_loans))
            .filter(has_open_loan=False)
            .order_by("book__title", "inventory_code")
        )
