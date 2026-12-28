from django.utils import timezone
from django.core.mail import EmailMultiAlternatives
from django.utils.html import escape

from .invoice_utils import generate_invoice


def send_order_confirmation(order):

    if not order.email:
        return

    invoice_pdf = generate_invoice(order)

    subject = f"Foodie Order Confirmation - FD-{order.id}"

    items = order.items.select_related("menu_item")

    # Order date and time
    local_order_time = timezone.localtime(order.created_at)

    order_date = local_order_time.strftime("%d-%m-%Y")
    order_time = local_order_time.strftime("%I:%M:%S %p")

    # Customer details
    customer_name = escape(str(order.customer_name or "Customer"))
    customer_email = escape(str(order.email or ""))
    customer_phone = escape(str(getattr(order, "phone", "")))

    delivery_address = escape(str(getattr(order, "address", "")))

    location = getattr(order, "location", None)

    location_name = escape(str(location)) if location else "Not specified"

    area_name = "Not specified"

    if location:
        area = getattr(location, "area", None)

        if area:
            area_name = escape(str(area))

    # Payment information
    payment_method = str(
        getattr(order, "payment_method", "")
    ).lower()

    payment_status = str(
        getattr(order, "payment_status", "")
    ).lower()

    if payment_method in ("cod", "cash_on_delivery"):

        payment_title = "Cash on Delivery"

        payment_message = (
            "Please pay the total bill to our delivery partner "
            "when your order arrives."
        )

        payment_status_message = "Payment due on delivery"

    elif payment_method in ("online", "razorpay"):

        payment_title = "Online Payment"

        if payment_status in ("paid", "completed", "success"):

            payment_message = (
                "Your online payment has been completed successfully. "
                "Thank you for your payment!"
            )

            payment_status_message = "Payment Completed"

        else:

            payment_message = (
                "Your online payment is currently pending. "
                "Please complete your payment."
            )

            payment_status_message = "Payment Pending"

    else:

        payment_title = "Payment"

        payment_message = (
            "Please refer to your selected payment method "
            "for payment instructions."
        )

        payment_status_message = str(
            getattr(order, "payment_status", "Pending")
        )

    # Plain text email
    text_message = f"""
FOODIE RESTAURANT
Eat Good, Feels Good

Dear {order.customer_name},

Thank you for ordering with Foodie!

ORDER DETAILS
Order Number: FD-{order.id}
Order Date: {order_date}
Order Time: {order_time}

CUSTOMER DETAILS
Name: {order.customer_name}
Email: {order.email}
Phone: {getattr(order, "phone", "")}

DELIVERY DETAILS
Address: {getattr(order, "address", "")}
Area: {area_name}
Location: {location_name}

PAYMENT DETAILS
Payment Method: {payment_title}
Payment Status: {payment_status_message}

{payment_message}

ORDER ITEMS
"""

    for item in items:
        text_message += (
            f"\n{item.menu_item.name} | "
            f"Quantity: {item.quantity} | "
            f"Unit Price: Rs. {item.price_at_order:.2f} | "
            f"Amount: Rs. {item.line_total():.2f}"
        )

    text_message += f"""

ORDER TOTAL: Rs. {order.total:.2f}

Your detailed invoice is attached as a PDF.

Thank you for choosing Foodie!
"""

    # HTML email
    html_message = f"""
    <div style="font-family:Arial,sans-serif;
                max-width:700px;margin:auto;
                padding:25px;color:#333;
                border:1px solid #eee">

        <h1 style="color:#e67e22;margin-bottom:5px">
            Foodie Restaurant
        </h1>

        <p style="color:#777">Eat Good, Feels Good</p>

        <h2 style="color:#27ae60">Order Confirmed!</h2>

        <p>Dear <b>{customer_name}</b>,</p>

        <p>Thank you for ordering with Foodie.</p>

        <div style="background:#f8f8f8;
                    padding:15px;border-radius:8px">

            <h3>Order Details</h3>

            <p><b>Order Number:</b> FD-{order.id}</p>
            <p><b>Order Date:</b> {order_date}</p>
            <p><b>Order Time:</b> {order_time}</p>

        </div>

        <h3>Customer Details</h3>

        <p><b>Name:</b> {customer_name}</p>
        <p><b>Email:</b> {customer_email}</p>
        <p><b>Phone:</b> {customer_phone}</p>

        <h3>Delivery Details</h3>

        <p><b>Delivery Address:</b> {delivery_address}</p>
        <p><b>Area:</b> {area_name}</p>
        <p><b>Location:</b> {location_name}</p>

        <div style="background:#fff8ed;
                    border:1px solid #f0c27b;
                    padding:15px;border-radius:8px">

            <h3>Payment Details</h3>

            <p><b>Payment Method:</b> {payment_title}</p>

            <p><b>Payment Status:</b> {payment_status_message}</p>

            <p style="font-size:15px">
                {escape(payment_message)}
            </p>

        </div>

        <h3>Order Items</h3>

        <table cellpadding="10" cellspacing="0"
               border="1"
               style="border-collapse:collapse;
                      width:100%;border-color:#ddd">

            <tr style="background:#172334;color:white">
                <th>Item</th>
                <th>Quantity</th>
                <th>Unit Price</th>
                <th>Amount</th>
            </tr>
    """

    for item in items:

        item_name = escape(str(item.menu_item.name))

        html_message += f"""
            <tr>
                <td>{item_name}</td>
                <td>{item.quantity}</td>
                <td>₹{item.price_at_order:.2f}</td>
                <td>₹{item.line_total():.2f}</td>
            </tr>
        """

    html_message += f"""
        </table>

        <h2 style="text-align:right;color:#e67e22">
            Order Total: ₹{order.total:.2f}
        </h2>

        <p>Your detailed invoice is attached as a PDF.</p>

        <hr>

        <p style="text-align:center;color:#777">
            Thank you for choosing Foodie!<br>
            Eat Good, Feels Good
        </p>

    </div>
    """

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_message,
        from_email=None,
        to=[order.email],
    )

    email.attach_alternative(html_message, "text/html")

    email.attach(
        f"Foodie_Invoice_FD-{order.id}.pdf",
        invoice_pdf,
        "application/pdf",
    )

    email.send()
