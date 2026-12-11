from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "library_card_number",
        "first_name",
        "last_name",
        "is_staff",
    )
    search_fields = ("username", "email", "library_card_number", "last_name")
    readonly_fields = ("library_card_number",)

    fieldsets = UserAdmin.fieldsets + (
        ("Library Info", {"fields": ("library_card_number",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Personal info", {"fields": ("email",)}),
    )
