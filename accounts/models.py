import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


def generate_library_card_number() -> str:
    return f"{secrets.randbelow(100_000_000):08d}"


class User(AbstractUser):
    email = models.EmailField(unique=True)
    library_card_number = models.CharField(
        max_length=8,
        unique=True,
        blank=True,
        editable=False,
    )

    REQUIRED_FIELDS = ("email",)

    def save(self, *args, **kwargs):
        if not self.library_card_number:
            while True:
                number = generate_library_card_number()
                if not User.objects.filter(library_card_number=number).exists():
                    self.library_card_number = number
                    break
        super().save(*args, **kwargs)

    class Meta:
        ordering = ("username",)
        constraints = (
            models.UniqueConstraint(
                Lower("email"),
                name="accounts_user_email_ci_unique",
            ),
            models.CheckConstraint(
                condition=~models.Q(email=""),
                name="accounts_user_email_not_empty",
            ),
            models.CheckConstraint(
                condition=models.Q(library_card_number__regex=r"^[0-9]{8}$"),
                name="accounts_user_card_number_format",
            ),
        )

    def __str__(self) -> str:
        return f"{self.username} ({self.library_card_number})"
