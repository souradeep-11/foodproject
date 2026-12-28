from decimal import Decimal
from django.conf import settings
from django.db import models
from  django.contrib.auth.models import AbstractUser
import hashlib
from django.utils import timezone

class Customer(AbstractUser):

    mobile = models.CharField(
        max_length=15,
        unique=True
    )

    email = models.EmailField(
        unique=True
    )

    is_email_verified = models.BooleanField(
        default=False
    )


    
class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    image = models.ImageField(upload_to='menu_images/', blank=True, null=True)
    is_vegetarian = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)

    class Meta:
        ordering = ["category__name", "name"]

    def __str__(self):
        return self.name


class RestaurantTable(models.Model):
    TABLE_CATEGORIES = [
        (2, "Couple Sitting"),
        (4, "Family Sitting"),
        (6, "6-Person Sitting"),
        (8, "8-Person Sitting"),
    ]

    name = models.CharField(max_length=100, unique=True)

    capacity = models.PositiveSmallIntegerField(
        choices=TABLE_CATEGORIES
    )

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["capacity", "name"]

    def __str__(self):
        return f"{self.name} - {self.get_capacity_display()}"



class Reservation(models.Model):

    TABLE_CHOICES = [
        (2, "Couple Sitting - 2 Persons"),
        (4, "Family Sitting - 4 Persons"),
        (6, "Group Table - 6 Persons"),
        (8, "Large Group Table - 8 Persons"),
    ]

    OCCASIONS = [
        ("Dinner", "Just Dinner"),
        ("Birthday", "Birthday Celebration"),
        ("Anniversary", "Anniversary"),
        ("Business", "Business Meeting"),
        ("Date Night", "Date Night"),
        ("Family", "Family Gathering"),
        ("Other", "Other"),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Cancelled', 'Cancelled'),
        ('Completed', 'Completed'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="reservations"
    )

    table = models.ForeignKey(
        RestaurantTable,
        on_delete=models.PROTECT,
        related_name="reservations",
        null=True,
        blank=True
    )

    date = models.DateField()
    time = models.TimeField()

    guests = models.PositiveSmallIntegerField(
        choices=TABLE_CHOICES,
        default=2
    )

    occasion = models.CharField(
        max_length=30,
        choices=OCCASIONS,
        default="Dinner"
    )

    services = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)

    reference = models.CharField(
        max_length=12,
        unique=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    class Meta:
        ordering = ["-date", "-time"]

    def __str__(self):
        return f"{self.customer.username} - {self.date} ({self.reference})"

    def save(self, *args, **kwargs):
        if not self.reference:
            import uuid
            self.reference = "FD" + uuid.uuid4().hex[:8].upper()

        super().save(*args, **kwargs)


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=120)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} - {self.name}"

class Area(models.Model):
    area_name = models.CharField(max_length=255)

    def __str__(self):
            return self.area_name
    

class Location(models.Model):
    location_name = models.CharField(max_length=255)  
    area = models.ForeignKey(Area,models.CASCADE)  

    def __str__(self):
            return self.location_name
    

class Order(models.Model):
    STATUS_CHOICES = [
        ("Received", "Received"),
        ("Preparing", "Preparing"),
        ("Ready", "Ready"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
    ]
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="food_orders"
    )
    customer_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True, default="")
    address = models.TextField()
    location = models.ForeignKey(Location,models.CASCADE)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="Received")
    created_at = models.DateTimeField(auto_now_add=True,verbose_name="Order Date")
    customer_hidden = models.BooleanField(default=False)
    payment_status = models.CharField(max_length=20,default="pending")
    razorpay_order_id = models.CharField(max_length=100,blank=True,null=True)
    razorpay_payment_id = models.CharField(max_length=100,blank=True,null=True)
    payment_method = models.CharField(
    max_length=10,
    choices=[
        ("online", "Online Payment"),
        ("cod", "Cash on Delivery"),
    ],
    default="cod"
)
      
    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} - {self.customer_name}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantity = models.PositiveSmallIntegerField(default=1)
    price_at_order = models.DecimalField(max_digits=8, decimal_places=2)

    def line_total(self):
        return self.quantity * self.price_at_order

    def __str__(self):
        return f"{self.quantity} x {self.menu_item.name}"


class EmailOTP(models.Model):
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name="email_otp"
    )
    otp_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Email OTP - {self.customer.email}"




class PasswordResetOTP(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    otp_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
        return timezone.now() > self.expires_at