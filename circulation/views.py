from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404,redirect, render
from django.utils import timezone

from .forms import LoanAssignForm
from .models import Fine, Loan
from .services import CopyUnavailableError, InvalidDueDateError, assign_loan

User = get_user_model()

@staff_member_required
def desk(request):
    raw_user_id = request.GET.get("user")
    selected_user = get_object_or_404(User, pk=raw_user_id) if raw_user_id else None

    initial = {"user": selected_user.pk} if selected_user else None
    form = LoanAssignForm(initial=initial)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "assign_loan":
            post_data = request.POST.copy()
            if selected_user and not post_data.get("user"):
                post_data["user"] = str(selected_user.pk)

            form = LoanAssignForm(post_data)
            if form.is_valid():
                target_user = form.cleaned_data["user"]
                try:
                    loan = assign_loan(
                        user=target_user,
                        copy=form.cleaned_data["copy"],
                        due_date=form.get_due_date(),
                        issued_by=request.user,
                    )
                except InvalidDueDateError as exc:
                    form.add_error("due_period", str(exc))
                except CopyUnavailableError as exc:
                    form.add_error("copy", str(exc))
                else:
                    messages.success(
                        request,
                        f"Assigned '{loan.copy.book.title}' ({loan.copy.inventory_code}) to {loan.user}.",
                    )
                    return redirect(f"{request.path}?user={target_user.pk}")
            else:
                print("POST keys:", dict(request.POST))
                print("Form errors:", form.errors.as_json())

    users = User.objects.order_by("username")
    loans = Loan.objects.none()
    fines = Fine.objects.none()

    if selected_user:
        loans = (
            Loan.objects.filter(user=selected_user)
            .select_related("copy__book", "user", "issued_by", "fine")
            .order_by("-borrowed_at")
        )
        fines = (
            Fine.objects.filter(loan__user=selected_user)
            .select_related("loan__copy__book", "loan__user")
            .order_by("-issued_at")
        )

    return render(
        request,
        "circulation/desk.html",
        {
            "users": users,
            "selected_user": selected_user,
            "form": form,
            "loans": loans,
            "fines": fines,
            "today_utc": timezone.now().date(),
        },
    )