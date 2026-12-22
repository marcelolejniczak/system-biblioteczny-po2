from datetime import timedelta

from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Exists, OuterRef
from django.utils import timezone

from catalog.models import BookCopy
from .models import Loan

User = get_user_model()

LOAN_PERIOD_CHOICES = (
    (7, "7 days"),
    (14, "14 days"),
    (30, "30 days"),
)


class LoanAssignForm(forms.ModelForm):
    loan_period_days = forms.TypedChoiceField(
        label="Due date",
        choices=LOAN_PERIOD_CHOICES,
        coerce=int,
        initial=14,
    )

    class Meta:
        model = Loan
        fields = ["user", "copy"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = User.objects.order_by("username")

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

    def get_due_date(self):
        days = self.cleaned_data.get("loan_period_days")
        if days is None:
            return None
        return timezone.localdate() + timedelta(days=days)

    def clean(self):
        cleaned_data = super().clean()
        due_date = self.get_due_date()
        if due_date is not None:
            self.instance.due_date = due_date
        return cleaned_data