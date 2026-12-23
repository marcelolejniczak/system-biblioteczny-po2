from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from catalog.models import BookCopy

from .exceptions import (
    CopyUnavailableError,
    FineAlreadyPaidError,
    FineNotFoundError,
    InvalidDueDateError,
    InvalidReturnDateError,
    LoanAlreadyReturnedError,
    LoanNotFoundError,
    OverdueLoanError,
    UnpaidFineError,
)
from .models import Fine, Loan

LOAN_PERIOD_CHOICES = (
    (7, "7 days"),
    (14, "14 days"),
    (30, "30 days"),
)
ALLOWED_LOAN_PERIODS = frozenset(days for days, _ in LOAN_PERIOD_CHOICES)
DEFAULT_DAILY_FINE_RATE = Decimal("1.00")


def get_daily_fine_rate() -> Decimal:
    rate = getattr(settings, "CIRCULATION_DAILY_FINE_RATE", DEFAULT_DAILY_FINE_RATE)
    return Decimal(str(rate)).quantize(Decimal("0.01"))


def calculate_due_date(days: int) -> date:
    if days not in ALLOWED_LOAN_PERIODS:
        raise InvalidDueDateError("Loan period must be 7, 14, or 30 days.")
    return timezone.localdate() + timedelta(days=days)


def calculate_overdue_fine(
    *,
    due_date: date,
    return_date: date,
    daily_rate: Decimal | None = None,
) -> Decimal:
    overdue_days = (return_date - due_date).days
    if overdue_days <= 0:
        return Decimal("0.00")
    rate = get_daily_fine_rate() if daily_rate is None else daily_rate
    return (rate * overdue_days).quantize(Decimal("0.01"))


def get_accruing_fine(
    loan: Loan,
    *,
    as_of: date | None = None,
    daily_rate: Decimal | None = None,
) -> Decimal | None:
    if loan.returned_at is not None:
        return None
    amount = calculate_overdue_fine(
        due_date=loan.due_date,
        return_date=timezone.localdate() if as_of is None else as_of,
        daily_rate=daily_rate,
    )
    return amount if amount > Decimal("0.00") else None


def user_has_unpaid_fines(user) -> bool:
    return Fine.objects.filter(
        loan__user=user,
        paid_at__isnull=True,
    ).exists()


def user_has_overdue_loans(user, *, as_of: date | None = None) -> bool:
    check_date = timezone.localdate() if as_of is None else as_of
    return Loan.objects.filter(
        user=user,
        returned_at__isnull=True,
        due_date__lt=check_date,
    ).exists()


def assign_loan(*, user, copy, due_date: date, issued_by) -> Loan:
    today = timezone.localdate()
    if due_date < today:
        raise InvalidDueDateError("Due date cannot be in the past.")

    try:
        with transaction.atomic():
            if user_has_unpaid_fines(user):
                raise UnpaidFineError(
                    "This user has unpaid fines and cannot borrow books until they are paid."
                )
            if user_has_overdue_loans(user, as_of=today):
                raise OverdueLoanError(
                    "This user has overdue unreturned loans and cannot borrow books until they are returned."
                )

            locked_copy = BookCopy.objects.select_for_update().get(pk=copy.pk)
            has_open_loan = Loan.objects.filter(
                copy=locked_copy,
                returned_at__isnull=True,
            ).exists()

            if locked_copy.status != BookCopy.Status.AVAILABLE or has_open_loan:
                raise CopyUnavailableError(
                    "This copy is already loaned or unavailable."
                )

            return Loan.objects.create(
                user=user,
                copy=locked_copy,
                issued_by=issued_by,
                due_date=due_date,
            )
    except BookCopy.DoesNotExist as exc:
        raise CopyUnavailableError("The selected copy no longer exists.") from exc
    except IntegrityError as exc:
        if "circulation_loan_one_open_loan_per_copy" in str(exc):
            raise CopyUnavailableError("This copy already has an open loan.") from exc
        raise


def return_loan(*, loan_id: int) -> tuple[Loan, Fine | None]:
    returned_at = timezone.now()

    with transaction.atomic():
        try:
            locked_loan = (
                Loan.objects.select_for_update(of=("self",))
                .select_related("copy__book", "user")
                .get(pk=loan_id)
            )
        except Loan.DoesNotExist as exc:
            raise LoanNotFoundError("Loan not found.") from exc

        if locked_loan.returned_at is not None:
            raise LoanAlreadyReturnedError("This loan has already been returned.")

        if returned_at < locked_loan.borrowed_at:
            raise InvalidReturnDateError(
                "Return time cannot be earlier than borrow time."
            )

        locked_loan.returned_at = returned_at
        locked_loan.save(update_fields=["returned_at"])

        fine = None
        fine_amount = calculate_overdue_fine(
            due_date=locked_loan.due_date,
            return_date=timezone.localdate(returned_at),
        )
        if (
            fine_amount > Decimal("0.00")
            and not Fine.objects.filter(loan=locked_loan).exists()
        ):
            fine = Fine.objects.create(
                loan=locked_loan,
                amount=fine_amount,
                issued_at=returned_at,
            )

        return locked_loan, fine


def pay_fine(*, fine_id: int) -> Fine:
    paid_at = timezone.now()

    with transaction.atomic():
        try:
            locked_fine = (
                Fine.objects.select_for_update(of=("self",))
                .select_related("loan__copy__book", "loan__user")
                .get(pk=fine_id)
            )
        except Fine.DoesNotExist as exc:
            raise FineNotFoundError("Fine not found.") from exc

        if locked_fine.paid_at is not None:
            raise FineAlreadyPaidError("This fine has already been paid.")

        paid_at = max(paid_at, locked_fine.issued_at)

        locked_fine.paid_at = paid_at
        locked_fine.save(update_fields=["paid_at"])
        return locked_fine
