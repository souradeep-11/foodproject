from django.utils import timezone
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm


def safe_text(value):
    return escape(str(value or "Not provided"))


def generate_invoice(order):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # Restaurant heading
    elements.append(
        Paragraph("<b>FOODIE RESTAURANT</b>", styles["Title"])
    )
    elements.append(
        Paragraph("Eat Good, Feels Good", styles["Normal"])
    )
    elements.append(Spacer(1, 20))

    # Order details
    elements.append(
        Paragraph(
            f"<b>Invoice Number:</b> FD-{order.id}",
            styles["Normal"]
        )
    )

    local_order_time = timezone.localtime(order.created_at)

    order_date = local_order_time.strftime("%d-%m-%Y")
    order_time = local_order_time.strftime("%I:%M:%S %p")

    elements.append(
        Paragraph(
            f"<b>Order Date:</b> {order_date}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"<b>Order Time:</b> {order_time}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 12))

    # Customer information
    elements.append(
        Paragraph("<b>Customer Details</b>", styles["Heading2"])
    )

    elements.append(
        Paragraph(
            f"<b>Name:</b> {safe_text(order.customer_name)}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"<b>Email:</b> {safe_text(order.email)}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"<b>Phone:</b> {safe_text(order.phone)}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 10))

    # Delivery information
    elements.append(
        Paragraph("<b>Delivery Details</b>", styles["Heading2"])
    )

    elements.append(
        Paragraph(
            f"<b>Address:</b> {safe_text(order.address)}",
            styles["Normal"]
        )
    )

    location = getattr(order, "location", None)

    if location:
        elements.append(
            Paragraph(
                f"<b>Location:</b> {safe_text(location)}",
                styles["Normal"]
            )
        )

        area = getattr(location, "area", None)

        if area:
            elements.append(
                Paragraph(
                    f"<b>Area:</b> {safe_text(area)}",
                    styles["Normal"]
                )
            )

    elements.append(Spacer(1, 12))

    # Payment details
    elements.append(
        Paragraph("<b>Payment Information</b>", styles["Heading2"])
    )

    payment_method = str(
        getattr(order, "payment_method", "")
    ).lower()

    payment_status = str(
        getattr(order, "payment_status", "")
    ).lower()

    elements.append(
        Paragraph(
            f"<b>Payment Method:</b> "
            f"{safe_text(getattr(order, 'payment_method', 'Not specified'))}",
            styles["Normal"]
        )
    )

    elements.append(
        Paragraph(
            f"<b>Payment Status:</b> "
            f"{safe_text(getattr(order, 'payment_status', 'Pending'))}",
            styles["Normal"]
        )
    )

    if payment_method in ("cod", "cash_on_delivery"):
        payment_message = (
            "Please pay the total bill in cash "
            "to our delivery partner when your order arrives."
        )

    elif payment_method in ("online", "razorpay"):
        if payment_status in ("paid", "completed", "success"):
            payment_message = (
                "Your online payment has been completed successfully. "
                "Thank you for your payment."
            )
        else:
            payment_message = (
                "Your online payment is currently pending. "
                "Please complete the payment to confirm your order."
            )

    else:
        payment_message = (
            "Please refer to your selected payment method "
            "and payment status."
        )

    elements.append(
        Paragraph(
            f"<b>Payment Note:</b> {safe_text(payment_message)}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 18))

    # Items
    data = [
        ["Item", "Quantity", "Unit Price", "Amount"]
    ]

    for item in order.items.select_related("menu_item"):
        data.append([
            safe_text(item.menu_item.name),
            str(item.quantity),
            f"Rs. {item.price_at_order:.2f}",
            f"Rs. {item.line_total():.2f}",
        ])

    data.append([
        "",
        "",
        "Grand Total",
        f"Rs. {order.total:.2f}"
    ])

    table = Table(
        data,
        colWidths=[75 * mm, 25 * mm, 35 * mm, 35 * mm]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#172334")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]))

    elements.append(table)
    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph(
            "Thank you for ordering with Foodie!",
            styles["Normal"]
        )
    )

    doc.build(elements)

    buffer.seek(0)
    return buffer.getvalue()
