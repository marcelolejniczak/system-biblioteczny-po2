import secrets

from django.db import models
from django.db.models.functions import Lower, Trim


def generate_inventory_code() -> str:
    return f"INV-{secrets.randbelow(100_000_000):08d}"


class BookCopyCondition(models.TextChoices):
    NEW = "new", "New"
    GOOD = "good", "Good"
    FAIR = "fair", "Fair"
    DAMAGED = "damaged", "Damaged"


class BookCopyStatus(models.TextChoices):
    AVAILABLE = "available", "Available"
    WITHDRAWN = "withdrawn", "Withdrawn"
    LOST = "lost", "Lost"


class Category(models.Model):
    name = models.CharField(max_length=100)

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ("name",)
        constraints = (
            models.UniqueConstraint(
                Lower(Trim("name")),
                name="catalog_category_name_ci_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(name__regex=r"\S"),
                name="catalog_category_name_not_empty",
            ),
        )

    def __str__(self) -> str:
        return self.name


class Publisher(models.Model):
    name = models.CharField(max_length=255)

    def save(self, *args, **kwargs):
        if self.name:
            self.name = self.name.strip()
        super().save(*args, **kwargs)

    class Meta:
        ordering = ("name",)
        constraints = (
            models.UniqueConstraint(
                Lower(Trim("name")),
                name="catalog_publisher_name_ci_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(name__regex=r"\S"),
                name="catalog_publisher_name_not_empty",
            ),
        )

    def __str__(self) -> str:
        return self.name


class Author(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    def save(self, *args, **kwargs):
        if self.first_name:
            self.first_name = self.first_name.strip()
        if self.last_name:
            self.last_name = self.last_name.strip()
        super().save(*args, **kwargs)

    class Meta:
        ordering = (
            "last_name",
            "first_name",
        )
        constraints = (
            models.CheckConstraint(
                condition=models.Q(first_name__regex=r"\S")
                & models.Q(last_name__regex=r"\S"),
                name="catalog_author_names_not_empty",
            ),
        )

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Book(models.Model):
    publisher = models.ForeignKey(Publisher, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    authors = models.ManyToManyField(Author, db_table="catalog_book_author")
    isbn = models.CharField(max_length=13, unique=True)
    title = models.CharField(max_length=255)
    publication_year = models.PositiveSmallIntegerField()
    pages = models.PositiveIntegerField()

    def save(self, *args, **kwargs):
        if self.title:
            self.title = self.title.strip()
        if self.isbn:
            self.isbn = self.isbn.replace("-", "").replace(" ", "").upper()
        super().save(*args, **kwargs)

    class Meta:
        ordering = ("title",)
        constraints = (
            models.CheckConstraint(
                condition=models.Q(pages__gt=0),
                name="catalog_book_pages_gt_zero",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    publication_year__gte=1450, publication_year__lte=2100
                ),
                name="catalog_book_pub_year_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(isbn__regex=r"^([0-9]{13}|[0-9]{9}[0-9X])$"),
                name="catalog_book_isbn_format",
            ),
            models.CheckConstraint(
                condition=models.Q(title__regex=r"\S"),
                name="catalog_book_title_not_empty",
            ),
        )

    def __str__(self) -> str:
        return self.title


class BookCopy(models.Model):
    Condition = BookCopyCondition
    Status = BookCopyStatus

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="copies")
    inventory_code = models.CharField(
        max_length=12,
        unique=True,
        blank=True,
        editable=False,
        default=generate_inventory_code,
    )
    condition = models.CharField(
        max_length=20,
        choices=BookCopyCondition.choices,
        default=BookCopyCondition.GOOD,
    )
    status = models.CharField(
        max_length=20,
        choices=BookCopyStatus.choices,
        default=BookCopyStatus.AVAILABLE,
    )

    def save(self, *args, **kwargs):
        if self.inventory_code:
            self.inventory_code = self.inventory_code.strip()
        if not self.inventory_code or (
            self._state.adding
            and BookCopy.objects.filter(inventory_code=self.inventory_code).exists()
        ):
            for _ in range(10):
                code = generate_inventory_code()
                if not BookCopy.objects.filter(inventory_code=code).exists():
                    self.inventory_code = code
                    break
            else:
                raise RuntimeError("Could not generate an inventory code.")
        super().save(*args, **kwargs)

    class Meta:
        db_table = "catalog_book_copy"
        verbose_name_plural = "Book copies"
        ordering = ("inventory_code",)
        constraints = (
            models.CheckConstraint(
                condition=models.Q(status__in=BookCopyStatus.values),
                name="catalog_bookcopy_valid_status",
            ),
            models.CheckConstraint(
                condition=models.Q(condition__in=BookCopyCondition.values),
                name="catalog_bookcopy_valid_condition",
            ),
            models.CheckConstraint(
                condition=models.Q(inventory_code__regex=r"^INV-[0-9]{8}$"),
                name="catalog_bookcopy_inv_code_format",
            ),
        )

    def __str__(self) -> str:
        return f"{self.book.title} [{self.inventory_code}]"
