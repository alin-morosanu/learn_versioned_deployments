from django.shortcuts import render

from features.decorators import require_feature

from .models import Product


def product_list(request):
    """Standard product listing — always available."""
    products = Product.objects.filter(is_active=True)
    return render(request, "products/list.html", {"products": products})


@require_feature("advanced_search")
def product_search(request):
    """
    Advanced search — only available when the 'advanced_search' feature flag is ON.

    This demonstrates the @require_feature decorator: if the flag is off,
    users get a 404. In a real app you'd show the old search instead.
    """
    query = request.GET.get("q", "")
    products = Product.objects.filter(is_active=True)
    if query:
        products = products.filter(name__icontains=query)
    return render(
        request, "products/search.html", {"products": products, "query": query}
    )
