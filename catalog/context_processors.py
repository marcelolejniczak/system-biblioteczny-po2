from .models import Category

def catalog_categories(request):
    return {
        'categories': Category.objects.order_by("name"),

    }