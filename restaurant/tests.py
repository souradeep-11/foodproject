from django.test import TestCase
from django.urls import reverse
from .models import Category, MenuItem

class RestaurantPageTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    def test_menu_page_loads(self):
        response = self.client.get(reverse("menu"))
        self.assertEqual(response.status_code, 200)

    def test_add_to_cart(self):
        category = Category.objects.create(name="Mains", slug="mains")
        item = MenuItem.objects.create(category=category, name="Test dish", price="100.00")
        response = self.client.get(reverse("add_to_cart", args=[item.id]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.session["cart"][str(item.id)], 1)
