from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import Order


def foodie_dashboard(request):
    current_year = timezone.now().year

    # Monthly completed sales
    monthly_orders = (
        Order.objects
        .filter(
            created_at__year=current_year,
            status="Completed"
        )
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total_sales=Sum("total"))
        .order_by("month")
    )

    sales_labels = []
    sales_values = []

    for item in monthly_orders:
        sales_labels.append(item["month"].strftime("%b"))
        sales_values.append(float(item["total_sales"] or 0))

    # Count orders by status
    status_data = (
        Order.objects
        .values("status")
        .annotate(total_orders=Count("id"))
        .order_by("status")
    )

    status_labels = []
    status_values = []

    for item in status_data:
        status_labels.append(item["status"])
        status_values.append(item["total_orders"])

    return {
        "foodie_sales_labels": sales_labels,
        "foodie_sales_values": sales_values,
        "foodie_status_labels": status_labels,
        "foodie_status_values": status_values,
    }
