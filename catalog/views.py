from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from .models import Author, Book, Category


def home(request):
    return render(request, "catalog/home.html")


def book_list(request):
    categories = Category.objects.all()
    authors = Author.objects.all()

    raw_category_id = request.GET.get("category")
    raw_author_id = request.GET.get("author")
    query = request.GET.get("q", "").strip()

    selected_category_id = None
    if raw_category_id:
        try:
            selected_category_id = int(raw_category_id)
        except ValueError:
            selected_category_id = None

    selected_author_id = None
    if raw_author_id:
        try:
            selected_author_id = int(raw_author_id)
        except ValueError:
            selected_author_id = None

    books = Book.objects.select_related("publisher", "category").prefetch_related(
        "authors",
        "copies",
    )

    if selected_category_id is not None:
        books = books.filter(category_id=selected_category_id)

    if selected_author_id is not None:
        books = books.filter(authors__id=selected_author_id)

    if query:
        books = books.filter(
            Q(title__icontains=query)
            | Q(isbn__icontains=query)
            | Q(authors__first_name__icontains=query)
            | Q(authors__last_name__icontains=query)
        )

    if selected_author_id is not None or query:
        books = books.distinct()

    context = {
        "books": books,
        "categories": categories,
        "authors": authors,
        "selected_category_id": str(selected_category_id) if selected_category_id is not None else None,
        "selected_author_id": str(selected_author_id) if selected_author_id is not None else None,
        "query": query,
    }
    return render(request, "catalog/search_results.html", context)

def book_detail(request, pk):
    book = get_object_or_404(
        Book.objects.select_related('category', 'publisher').prefetch_related('authors', 'copies'),
        pk=pk,
    )
    return render(request, 'catalog/book_detail.html', {
        'book': book,
    })