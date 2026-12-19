from django.contrib import admin

from .models import Fine, Loan


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "issued_by",
        "user",
        "copy",
        "borrowed_at",
        "due_date",
        "returned_at",
    )
    list_filter = (("returned_at", admin.EmptyFieldListFilter), "due_date")
    search_fields = (
        "user__username",
        "user__library_card_number",
        "copy__inventory_code",
        "copy__book__title",
    )
    list_select_related = ("user", "copy", "copy__book", "issued_by")


@admin.register(Fine)
class FineAdmin(admin.ModelAdmin):
    list_display = ("id", "loan", "amount", "issued_at", "paid_at")
    list_filter = (("paid_at", admin.EmptyFieldListFilter),)
    search_fields = (
        "loan__user__username",
        "loan__user__library_card_number",
        "loan__copy__inventory_code",
    )
    list_select_related = ("loan", "loan__user", "loan__copy")
