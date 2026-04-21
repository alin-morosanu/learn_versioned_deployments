from django.core.management.base import BaseCommand

from products.models import Product


class Command(BaseCommand):
    help = "Seed the database with sample products"

    def handle(self, *args, **options):
        products = [
            {"name": "Widget Pro", "price": "29.99", "description": "Our flagship widget"},
            {"name": "Gadget Lite", "price": "14.99", "description": "Lightweight gadget for everyday use"},
            {"name": "Thingamajig X", "price": "49.99", "description": "The ultimate thingamajig"},
            {"name": "Doohickey Plus", "price": "9.99", "description": "A simple but powerful doohickey"},
            {"name": "Contraption 3000", "price": "99.99", "description": "Industrial-grade contraption"},
        ]

        created_count = 0
        for data in products:
            _, created = Product.objects.get_or_create(name=data["name"], defaults=data)
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f"Created {created_count} products ({len(products) - created_count} already existed)"))
