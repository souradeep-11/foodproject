from django.contrib import admin
from django.utils.html import format_html
from .models import (Category,MenuItem,Reservation,RestaurantTable,ContactMessage,Order,OrderItem,Area,Location, )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {"slug": ("name",)}


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price",
        "is_vegetarian",
        "is_available",
        "is_popular",
        "image_preview",
    )

    list_filter = (
        "category",
        "is_vegetarian",
        "is_available",
        "is_popular",
    )

    search_fields = ("name", "description")

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height:100px;'
                'max-width:100px;object-fit:cover;" />',
                obj.image.url
            )
        return "No Image"


@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "capacity",
        "is_active",
    )

    list_filter = (
        "capacity",
        "is_active",
    )

    search_fields = ("name",)

    list_editable = ("is_active",)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):

    list_display = (
        "reference",
        "customer_name",
        "customer_email",
        "customer_phone",
        "table",
        "date",
        "time",
        "guests",
        "occasion",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "date",
        "guests",
        "occasion",
        "table",
    )

    search_fields = (
        "reference",
        "customer__username",
        "customer__first_name",
        "customer__last_name",
        "customer__email",
        "customer__mobile",
        "table__name",
    )

    readonly_fields = (
        "reference",
        "created_at",
    )

    list_editable = ("status",)

    list_per_page = 20

    def customer_name(self, obj):
        return obj.customer.get_full_name() or obj.customer.username

    customer_name.short_description = "Customer"

    def customer_email(self, obj):
        return obj.customer.email

    customer_email.short_description = "Email"

    def customer_phone(self, obj):
        return obj.customer.mobile

    customer_phone.short_description = "Mobile"


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "subject",
        "created_at",
    )

    search_fields = (
        "name",
        "email",
        "subject",
    )


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "menu_item",
        "quantity",
        "price_at_order",
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "customer_name",
        "phone",
        "ordered_items",
        "total",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
        "created_at",
    )

    search_fields = (
        "customer_name",
        "email",
        "phone",
    )

    inlines = [OrderItemInline]

    list_editable = ["status"]

    list_per_page = 2

    def ordered_items(self, obj):
        return format_html(
            "<br>".join(
                "{} × {} (₹{})".format(
                    item.menu_item.name,
                    item.quantity,
                    item.price_at_order,
                )
                for item in obj.items.all()
            )
        )

    ordered_items.short_description = "Ordered Items"


@admin.register(Area)
class AreaAdmin(admin.ModelAdmin):
    list_display = ("area_name",)
    ordering = ("area_name",)


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("location_name", "area")
    ordering = ("location_name",)
