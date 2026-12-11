from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Publisher(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ("name",)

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

    def __str__(self) -> str:
        return f"{self.book.title} [{self.inventory_code}]"
