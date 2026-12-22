from datetime import date, timedelta
from django.db import IntegrityError, transaction
from django.utils import timezone
from catalog.models import BookCopy
from .models import Loan


class LoanServiceError(Exception):
    """Base error for circulation service failures."""


class InvalidDueDateError(LoanServiceError):
    """Raised when a loan due date is before today."""


class CopyUnavailableError(LoanServiceError):
    """Raised when a copy cannot be loaned out."""

def calculate_due_date(days: int) -> date:
    if days not in (7, 14, 30):
        raise InvalidDueDateError("Loan period must be 7, 14, or 30 days.")
    return timezone.localdate() + timedelta(days=days)

def assign_loan(*, user, copy, due_date, issued_by) -> Loan:
    today = timezone.localdate()
    if due_date < today:
        raise InvalidDueDateError("Due date cannot be in the past.")

    try:
        with transaction.atomic():
            locked_copy = BookCopy.objects.select_for_update().get(pk=copy.pk)
            has_open_loan = Loan.objects.filter(
                copy=locked_copy,
                returned_at__isnull=True,
            ).exists()

            if locked_copy.status != BookCopy.Status.AVAILABLE or has_open_loan:
                raise CopyUnavailableError("This copy is already loaned or unavailable.")

            return Loan.objects.create(
                user=user,
                copy=locked_copy,
                issued_by=issued_by,
                due_date=due_date,
            )
    except IntegrityError as exc:
        raise CopyUnavailableError("This copy already has an open loan.") from exc