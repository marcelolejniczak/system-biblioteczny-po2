from django.contrib import admin

from .models import Author, Book, BookCopy, Category, Publisher


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("last_name", "first_name")
    search_fields = ("first_name", "last_name")


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "isbn", "category", "publisher", "publication_year")
    list_filter = ("category", "publisher")
    search_fields = ("title", "isbn", "authors__last_name")
    filter_horizontal = ("authors",)
    list_select_related = ("category", "publisher")


@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = ("inventory_code", "book", "status", "condition")
    list_filter = ("status", "condition")
    search_fields = ("inventory_code", "book__title", "book__isbn")
    readonly_fields = ("inventory_code",)
    list_select_related = ("book",)
