from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import models
from django.db.models.functions import TruncDate
from django.utils import timezone


class Loan(models.Model):
    class Status(models.TextChoices):
        PENDING_PICKUP = "pending_pickup", "Pending pickup"
        ACTIVE = "active", "Active"
        RETURNED = "returned", "Returned"
        OVERDUE = "overdue", "Overdue"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="loans",
    )
    copy = models.ForeignKey(
        "catalog.BookCopy",
        on_delete=models.PROTECT,
        related_name="loans",
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="issued_loans",
    )
    borrowed_at = models.DateTimeField(default=timezone.now)
    due_date = models.DateField(null=True, blank=True)
    returned_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
    )

    class Meta:
        ordering = ("-borrowed_at",)
        constraints = (
            models.UniqueConstraint(
                fields=["copy"],
                condition=models.Q(status__in=["pending_pickup", "active", "overdue"]),
                name="circulation_loan_one_open_loan_per_copy",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=[
                        "pending_pickup",
                        "active",
                        "returned",
                        "overdue",
                        "cancelled",
                    ]
                ),
                name="circulation_loan_valid_status",
            ),
            models.CheckConstraint(
                condition=models.Q(returned_at__isnull=True)
                | models.Q(returned_at__gte=models.F("borrowed_at")),
                name="circulation_loan_returned_after_borrowed",
            ),
            models.CheckConstraint(
                condition=models.Q(due_date__isnull=True)
                | models.Q(
                    due_date__gte=TruncDate(
                        "borrowed_at", tzinfo=ZoneInfo(settings.TIME_ZONE)
                    )
                ),
                name="circulation_loan_due_after_borrowed",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(status__in=["active", "overdue"])
                    | models.Q(due_date__isnull=False)
                ),
                name="circulation_loan_active_requires_due_date",
            ),
            models.CheckConstraint(
                condition=(
                    (models.Q(status="returned") & models.Q(returned_at__isnull=False))
                    | (
                        ~models.Q(status="returned")
                        & models.Q(returned_at__isnull=True)
                    )
                ),
                name="circulation_loan_returned_status_consistency",
            ),
        )

    def __str__(self) -> str:
        return f"Loan #{self.pk} - {self.copy.inventory_code}"


class Fine(models.Model):
    class Status(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PAID = "paid", "Paid"

    loan = models.OneToOneField(Loan, on_delete=models.CASCADE, related_name="fine")
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    issued_at = models.DateTimeField(default=timezone.now)
    paid_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNPAID,
    )

    class Meta:
        ordering = ("-issued_at",)
        constraints = (
            models.CheckConstraint(
                condition=models.Q(amount__gt=Decimal("0.00")),
                name="circulation_fine_amount_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["unpaid", "paid"]),
                name="circulation_fine_valid_status",
            ),
            models.CheckConstraint(
                condition=models.Q(paid_at__isnull=True)
                | models.Q(paid_at__gte=models.F("issued_at")),
                name="circulation_fine_paid_after_issued",
            ),
            models.CheckConstraint(
                condition=(
                    (models.Q(status="paid") & models.Q(paid_at__isnull=False))
                    | (~models.Q(status="paid") & models.Q(paid_at__isnull=True))
                ),
                name="circulation_fine_paid_status_consistency",
            ),
        )

    def __str__(self) -> str:
        return f"Fine #{self.pk} ({self.amount})"
