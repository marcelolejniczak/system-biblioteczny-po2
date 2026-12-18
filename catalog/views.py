from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, render
from catalog.models import Author, Book, BookCopy, Category, Publisher
from circulation.models import Loan, LoanStatus


OPEN_LOAN_STATUSES = (
    LoanStatus.PENDING_PICKUP,
    LoanStatus.ACTIVE,
    LoanStatus.OVERDUE,
)

def home(request):
    return render(request, "catalog/home.html")


def book_list(request):
    categories = Category.objects.order_by("name")
    authors = Author.objects.all()

    raw_category_id = request.GET.get("category")
    raw_author_ids = request.GET.getlist("author")
    raw_publisher_ids = request.GET.getlist("publisher")
    query = request.GET.get("q", "").strip()
    available_param = request.GET.get("available")
    available_only = available_param in {"1", "true", "on"}

    selected_category_id = None
    if raw_category_id:
        try:
            selected_category_id = int(raw_category_id)
        except ValueError:
            selected_category_id = None

    selected_author_ids = []
    for raw_id in raw_author_ids:
        try:
            selected_author_ids.append(int(raw_id))
        except ValueError:
            continue

    selected_publisher_ids = []
    for raw_id in raw_publisher_ids:
        try:
            selected_publisher_ids.append(int(raw_id))
        except ValueError:
            continue

    books = Book.objects.select_related("publisher", "category").prefetch_related(
        "authors",
        "copies",
    )

    if selected_category_id is not None:
        books = books.filter(category_id=selected_category_id)
        authors = (
            Author.objects.filter(book__category_id=selected_category_id)
            .distinct()
            .order_by("last_name", "first_name")
        )
        publishers = (
            Publisher.objects.filter(book__category_id=selected_category_id)
            .distinct()
            .order_by("name")
        )
    else:
        authors = Author.objects.order_by("last_name", "first_name")
        publishers = Publisher.objects.order_by("name")

    valid_author_ids = set(authors.values_list("id", flat=True))
    selected_author_ids = [pk for pk in selected_author_ids if pk in valid_author_ids]

    valid_publisher_ids = set(publishers.values_list("id", flat=True))
    selected_publisher_ids = [pk for pk in selected_publisher_ids if pk in valid_publisher_ids]


    if selected_author_ids:
        books = books.filter(authors__id__in=selected_author_ids)

    if selected_publisher_ids:
        books = books.filter(publisher_id__in=selected_publisher_ids)

    if selected_author_ids or selected_publisher_ids or query or available_only:
        books = books.distinct()
    
    if query:
        books = books.filter(
            Q(title__icontains=query)
            | Q(isbn__icontains=query)
            | Q(authors__first_name__icontains=query)
            | Q(authors__last_name__icontains=query)
        )

    if available_only:
        open_loans = Loan.objects.filter(
            copy_id=OuterRef("pk"),
            status__in=OPEN_LOAN_STATUSES,
        )
        available_copies = BookCopy.objects.filter(
            book_id=OuterRef("pk"),
            status=BookCopy.Status.AVAILABLE,
        ).exclude(Exists(open_loans))
        
        books = books.filter(Exists(available_copies)).distinct()

    context = {
        "books": books,
        "categories": categories,
        "authors": authors,
        "publishers": publishers,
        "selected_category_id": str(selected_category_id) if selected_category_id is not None else None,
        "selected_author_ids": [str(pk) for pk in selected_author_ids],
        "selected_publisher_ids": [str(pk) for pk in selected_publisher_ids],
        "query": query,
        "available_only": available_only,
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


