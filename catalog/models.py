from django.db import models
from django.db.models.functions import Lower, Trim
from django.db.models.lookups import Exact


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ("name",)
        constraints = (
            models.UniqueConstraint(
                Lower("name"),
                name="catalog_category_name_ci_unique",
            ),
            models.CheckConstraint(
                condition=~models.Q(Exact(Trim("name"), "")),
                name="catalog_category_name_not_blank",
            ),
        )

    def __str__(self) -> str:
        return self.name


class Publisher(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ("name",)
        constraints = (
            models.UniqueConstraint(
                Lower("name"),
                name="catalog_publisher_name_ci_unique",
            ),
            models.CheckConstraint(
                condition=~models.Q(Exact(Trim("name"), "")),
                name="catalog_publisher_name_not_blank",
            ),
        )

    def __str__(self) -> str:
        return self.name


class Author(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    class Meta:
        ordering = (
            "last_name",
            "first_name",
        )
        constraints = (
            models.CheckConstraint(
                condition=~models.Q(Exact(Trim("first_name"), ""))
                & ~models.Q(Exact(Trim("last_name"), "")),
                name="catalog_author_names_not_blank",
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
                condition=~models.Q(Exact(Trim("title"), "")),
                name="catalog_book_title_not_blank",
            ),
        )

    def __str__(self) -> str:
        return self.title


class BookCopy(models.Model):
    class Condition(models.TextChoices):
        NEW = "new", "New"
        GOOD = "good", "Good"
        FAIR = "fair", "Fair"
        DAMAGED = "damaged", "Damaged"

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        RESERVED = "reserved", "Reserved"
        LOANED = "loaned", "Loaned"
        LOST = "lost", "Lost"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="copies")
    inventory_code = models.CharField(max_length=50, unique=True)
    condition = models.CharField(
        max_length=20,
        choices=Condition.choices,
        default=Condition.GOOD,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )

    class Meta:
        db_table = "catalog_book_copy"
        verbose_name_plural = "Book copies"
        ordering = ("inventory_code",)
        constraints = (
            models.CheckConstraint(
                condition=models.Q(
                    status__in=["available", "reserved", "loaned", "lost"]
                ),
                name="catalog_bookcopy_valid_status",
            ),
            models.CheckConstraint(
                condition=models.Q(condition__in=["new", "good", "fair", "damaged"]),
                name="catalog_bookcopy_valid_condition",
            ),
            models.CheckConstraint(
                condition=~models.Q(Exact(Trim("inventory_code"), "")),
                name="catalog_bookcopy_inv_code_not_blank",
            ),
        )

    def __str__(self) -> str:
        return f"{self.book.title} [{self.inventory_code}]"
