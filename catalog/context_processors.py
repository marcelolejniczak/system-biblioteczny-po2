from .models import Author, Category, Publisher

def catalog_nav_data(request):
    return {
        'categories': Category.objects.order_by('name'),
        'authors': Author.objects.order_by('last_name', 'first_name'),
        'publishers': Publisher.objects.order_by("name"),
    }