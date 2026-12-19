import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower, Trim


def generate_library_card_number() -> str:
    return f"{secrets.randbelow(100_000_000):08d}"


class User(AbstractUser):
    email = models.EmailField()
    library_card_number = models.CharField(
        max_length=8,
        unique=True,
        blank=True,
        editable=False,
        default=generate_library_card_number,
    )

    REQUIRED_FIELDS = ("email",)

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if not self.library_card_number or (
            self._state.adding
            and User.objects.filter(
                library_card_number=self.library_card_number
            ).exists()
        ):
            for _ in range(10):
                number = generate_library_card_number()
                if not User.objects.filter(library_card_number=number).exists():
                    self.library_card_number = number
                    break
            else:
                raise RuntimeError("Could not generate a library card number.")
        super().save(*args, **kwargs)

    class Meta:
        ordering = ("username",)
        constraints = (
            models.UniqueConstraint(
                Lower(Trim("email")),
                name="accounts_user_email_ci_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(email__regex=r"\S"),
                name="accounts_user_email_not_empty",
            ),
            models.CheckConstraint(
                condition=models.Q(library_card_number__regex=r"^[0-9]{8}$"),
                name="accounts_user_card_number_format",
            ),
        )

    def __str__(self) -> str:
        return f"{self.username} ({self.library_card_number})"
