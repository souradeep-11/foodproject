from django.core.management.base import BaseCommand
from django.utils.text import slugify
from restaurant.models import Category, MenuItem

MENU = {
    "Starters": [
        ("Crispy Veg Samosa", "Spiced potato and peas with mint chutney.", "79", True, True),
        ("Smoked Paneer Tikka", "Charred paneer with peppers and spices.", "249", True, True),
        ("Garlic Chilli Prawns", "Prawns tossed with garlic, chilli and lime.", "349", False, False),
        ("Chicken Drums of Heaven", "Crispy chicken lollipops in a spicy sauce.", "289", False, True),
    ],
    "Mains": [
        ("Margherita Pizza", "Mozzarella, tomato and fresh basil.", "299", True, True),
        ("Classic Burger", "Juicy patty, cheese and crisp lettuce.", "199", False, True),
        ("Creamy Pasta", "Creamy tomato sauce, herbs and parmesan.", "249", True, False),
        ("Butter Chicken", "Tandoori chicken in a rich tomato butter gravy.", "329", False, True),
        ("Bengali Veg Thali", "Rice, dal, seasonal vegetables and chutney.", "229", True, True),
        ("Bengali Chicken Thali", "Rice, dal, vegetables and chicken curry.", "299", False, True),
    ],
    "Sides": [
        ("Garlic Butter Naan", "Freshly baked naan with garlic butter.", "59", True, False),
        ("Saffron Basmati Rice", "Fragrant basmati rice with whole spices.", "99", True, False),
        ("Truffle Fries", "Crispy fries with herbs and seasoning.", "149", True, False),
    ],
    "Desserts": [
        ("Chocolate Cake", "Rich layered chocolate cake.", "149", True, True),
        ("Gulab Jamun", "Warm syrup dumplings with cardamom.", "99", True, False),
    ],
    "Drinks": [
        ("Mango Lassi", "Mango yoghurt drink with cardamom.", "99", True, False),
        ("Mint Lemonade", "Fresh lime, mint and soda.", "89", True, False),
        ("Masala Chai", "Indian tea brewed with ginger and spices.", "59", True, False),
    ],
}

class Command(BaseCommand):
    help = "Create the sample Foodie menu. Existing items are not duplicated."

    def handle(self, *args, **options):
        count = 0
        for category_name, dishes in MENU.items():
            category, _ = Category.objects.get_or_create(
                slug=slugify(category_name), defaults={"name": category_name}
            )
            for name, description, price, vegetarian, popular in dishes:
                _, created = MenuItem.objects.get_or_create(
                    category=category, name=name,
                    defaults={
                        "description": description, "price": price,
                        "is_vegetarian": vegetarian, "is_popular": popular,
                    }
                )
                count += int(created)
        self.stdout.write(self.style.SUCCESS(f"Sample menu ready. Added {count} new dishes."))
