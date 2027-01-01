from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, permission_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from decimal import Decimal

from . import services
from .exceptions import (
    CopyUnavailableError,
    FineServiceError,
    InvalidDueDateError,
    LoanServiceError,
    OverdueLoanError,
    UnpaidFineError,
)
from .forms import LoanAssignForm
from .models import Fine, Loan

User = get_user_model()


def _get_selected_user(raw_user_id):
    if not raw_user_id:
        return None
    try:
        user_id = int(raw_user_id)
    except (TypeError, ValueError) as exc:
        raise Http404("User not found.") from exc
    return get_object_or_404(User, pk=user_id)


def _desk_url(user_id: int | str | None = None) -> str:
    base_url = reverse("circulation:desk")
    if user_id is not None:
        raw_id = str(user_id)
        if raw_id.isascii() and raw_id.isdigit():
            return f"{base_url}?user={raw_id}"
    return base_url


@login_required
@permission_required(
    ("circulation.view_loan", "circulation.add_loan"),
    raise_exception=True,
)
def desk(request):
    selected_user = _get_selected_user(request.GET.get("user"))

    if selected_user is None:
        users = User.objects.order_by("username")
        return render(
            request,
            "circulation/desk.html",
            {
                "users": users,
                "selected_user": None,
            },
        )

    form = None

    if request.method == "POST":
        form = LoanAssignForm(request.POST)
        if form.is_valid():
            try:
                due_date = services.calculate_due_date(
                    form.cleaned_data["loan_period_days"]
                )
                loan = services.assign_loan(
                    user=selected_user,
                    copy=form.cleaned_data["copy"],
                    due_date=due_date,
                    issued_by=request.user,
                )
            except InvalidDueDateError as exc:
                form.add_error("loan_period_days", str(exc))
            except CopyUnavailableError as exc:
                form.add_error("copy", str(exc))
            except (UnpaidFineError, OverdueLoanError) as exc:
                messages.error(request, str(exc))
                return redirect(_desk_url(selected_user.pk))
            else:
                messages.success(
                    request,
                    f"Assigned '{loan.copy.book.title}' ({loan.copy.inventory_code}) to {loan.user}.",
                )
                return redirect(_desk_url(selected_user.pk))

    today = timezone.localdate()
    daily_rate = services.get_daily_fine_rate()

    loans = list(
        Loan.objects.filter(user=selected_user)
        .select_related("copy__book", "issued_by", "fine")
        .order_by("-borrowed_at")
    )
    for loan in loans:
        loan.accruing_fine = services.get_accruing_fine(
            loan,
            as_of=today,
            daily_rate=daily_rate,
        )

    fines = list(
        Fine.objects.filter(loan__user=selected_user)
        .select_related("loan__copy__book")
        .order_by("-issued_at")
    )

    has_unpaid_fines = any(fine.paid_at is None for fine in fines)
    has_overdue_loans = any(
        loan.returned_at is None and loan.due_date < today for loan in loans
    )

    if form is None and not (has_unpaid_fines or has_overdue_loans):
        form = LoanAssignForm()

    return render(
        request,
        "circulation/desk.html",
        {
            "selected_user": selected_user,
            "form": form,
            "loans": loans,
            "fines": fines,
            "today": today,
            "has_unpaid_fines": has_unpaid_fines,
            "has_overdue_loans": has_overdue_loans,
        },
    )


@login_required
@permission_required("circulation.change_loan", raise_exception=True)
@require_POST
def return_loan(request, loan_id: int):
    fallback_user_id = request.POST.get("user_id")
    try:
        loan, fine = services.return_loan(loan_id=loan_id)
    except LoanServiceError as exc:
        messages.error(request, str(exc))
        return redirect(_desk_url(fallback_user_id))

    msg = f"Returned '{loan.copy.book.title}' ({loan.copy.inventory_code})."
    if fine is not None:
        msg += f" Overdue fine issued: {fine.amount}."
    messages.success(request, msg)
    return redirect(_desk_url(loan.user_id))


@login_required
@permission_required("circulation.change_fine", raise_exception=True)
@require_POST
def pay_fine(request, fine_id: int):
    fallback_user_id = request.POST.get("user_id")
    try:
        fine = services.pay_fine(fine_id=fine_id)
    except FineServiceError as exc:
        messages.error(request, str(exc))
        return redirect(_desk_url(fallback_user_id))

    messages.success(
        request,
        f"Marked fine of {fine.amount} for '{fine.loan.copy.book.title}' as paid.",
    )
    return redirect(_desk_url(fine.loan.user_id))


@login_required
def user_panel(request):
    today = timezone.localdate()
    daily_rate = services.get_daily_fine_rate

    loans = list(
        Loan.objects.filter(user=request.user)
        .select_related("copy__book", "copy__book__category", "issued_by", "fine")
        .order_by("-borrowed_at")
    )
    for loan in loans:
        loan.accruing_fine = services.get_accruing_fine(
            loan,
            as_of=today,
            daily_rate=daily_rate,
        )

    fines = list(
        Fine.objects.filter(loan__user=request.user)
        .select_related("loan__copy__book")
        .order_by("-issued_at")
    )

    active_loans_count = sum(1 for loan in loans if loan.returned_at is None)
    overdue_loans_count = sum(
        1
        for loan in loans
        if loan.returned_at is None and loan.due_date < today
    )
    unpaid_fines_total = sum(
        (fine.amount for fine in fines if fine.paid_at is None),
        start=Decimal("0.00")
    )

    return render(
        request,
        "circulation/user_panel.html",
        {
            "loans": loans,
            "fines": fines,
            "today": today,
            "active_loans_count": active_loans_count,
            "overdue_loans_count": overdue_loans_count,
            "unpaid_fines_total": unpaid_fines_total,
        },
    )