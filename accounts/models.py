import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models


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

    def __str__(self) -> str:
        return f"{self.username} ({self.library_card_number})"
