import razorpay
import json
from decimal import Decimal
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import CustomerCreationForm, ReservationForm, ContactForm, CheckoutForm
from .models import Customer,Category, MenuItem, Reservation, Order, OrderItem, Area, Location, EmailOTP, RestaurantTable
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
import secrets
from datetime import timedelta, datetime
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth import get_user_model
from .email_utils import send_order_confirmation
from django.http import JsonResponse
from django.urls import reverse
import logging, uuid
from django.db.models import Q
from .models import PasswordResetOTP
from .forms import (ForgotPasswordForm,VerifyOTPForm,NewPasswordForm)
from .service import search_menu_with_gemini
User = get_user_model()
logger = logging.getLogger(__name__)

def home(request):
    popular = MenuItem.objects.filter(is_available=True, is_popular=True)[:4]
    return render(request, "restaurant/home.html", {"popular": popular})


def about(request):
    return render(request, "restaurant/about.html")


def menu(request):
    categories = Category.objects.prefetch_related("items")

    selected = request.GET.get("category", "")
    search_query = request.GET.get("q", "").strip()
    item_id = request.GET.get("item", "")

    items = MenuItem.objects.filter(
        is_available=True
    ).select_related("category")

    if selected:
        items = items.filter(category__slug=selected)

    if search_query:
        items = items.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    selected_item = None

    if item_id.isdigit():
        selected_item = MenuItem.objects.filter(
            id=int(item_id),
            is_available=True
        ).select_related("category").first()

        if selected_item:
            # Ensure the selected item is included in the menu.
            items = items | MenuItem.objects.filter(
                id=selected_item.id
            ).select_related("category")

    return render(request, "restaurant/menu.html", {
        "categories": categories,
        "items": items.distinct(),
        "selected": selected,
        "search_query": search_query,
        "selected_item": selected_item,
    })


def table_is_available(table, booking_date, booking_time):
    existing_reservations = Reservation.objects.filter(
        table=table,
        status__in=["Pending", "Confirmed"],
        date__range=[
            booking_date - timedelta(days=1),
            booking_date + timedelta(days=1),
        ],
    )

    for existing in existing_reservations:
        if reservation_times_overlap(
            booking_date,
            booking_time,
            existing.date,
            existing.time,
        ):
            return False

    return True



@login_required
def reservation(request):

    customer = request.user

    if request.method == "POST":

        form = ReservationForm(request.POST)

        if form.is_valid():

            booking = form.save(commit=False)
            booking.customer = customer

            table_id = request.POST.get("table_id")

            try:
                table = RestaurantTable.objects.get(
                    pk=table_id,
                    is_active=True
                )
            except (RestaurantTable.DoesNotExist, ValueError, TypeError):
                messages.error(
                    request,
                    "Please select a valid available table."
                )
                return redirect("reservation")

            if table.capacity != booking.guests:
                messages.error(
                    request,
                    "The selected table does not match "
                    "your sitting category."
                )
                return redirect("reservation")

            if booking.date < timezone.localdate():
                messages.error(
                    request,
                    "Please choose today or a future date."
                )
                return redirect("reservation")

            try:
                with transaction.atomic():

                    if not table_is_available(
                        table,
                        booking.date,
                        booking.time
                    ):
                        messages.error(
                            request,
                            "This table has just been booked. "
                            "Please select another table."
                        )
                        return redirect("reservation")

                    booking.table = table
                    booking.status = "Confirmed"
                    booking.save()

                customer_name = (
                    customer.get_full_name()
                    or customer.username
                )

                services = (
                    ", ".join(booking.services)
                    if booking.services
                    else "None"
                )

                subject = (
                    f"Foodie Reservation Confirmation "
                    f"- {booking.reference}"
                )

                email_body = f"""
Dear {customer_name},

Your reservation at Foodie is confirmed!

RESERVATION DETAILS

Reference: {booking.reference}

Customer Name: {customer_name}
Email: {customer.email}
Mobile: {customer.mobile}

Date: {booking.date}
Time: {booking.time}

Table Name: {table.name}
Table Category: {table.get_capacity_display()}
Guests: {booking.guests}

Occasion: {booking.get_occasion_display()}
Services: {services}
Special Notes: {booking.notes or 'None'}

Reservation Duration: 3 hours

Thank you for choosing Foodie.
Eat good, feels good!
"""

                try:
                    send_mail(
                        subject,
                        email_body,
                        settings.DEFAULT_FROM_EMAIL,
                        [customer.email],
                        fail_silently=True
                    )
                except Exception:
                    pass

                messages.success(
                    request,
                    f"Reservation confirmed! "
                    f"Your table is {table.name}. "
                    f"Reference: {booking.reference}"
                )

                return redirect("my_reservations")

            except Exception:
                messages.error(
                    request,
                    "Something went wrong while booking. "
                    "Please try again."
                )

    else:
        form = ReservationForm()

    customer_details = {
        "customer_name": (
            customer.get_full_name()
            or customer.username
        ),
        "customer_email": customer.email,
        "customer_mobile": customer.mobile,
    }

    return render(
        request,
        "restaurant/reservation.html",
        {
            "form": form,
            "customer_details": customer_details,
        }
    )

@login_required
def my_reservations(request):
    reservations = Reservation.objects.filter(
        customer=request.user
    ).order_by('-created_at')

    return render(
        request,
        'restaurant/my_reservations.html',
        {'reservations': reservations}
    )

def reservation_times_overlap(date1, time1, date2, time2):
    start1 = datetime.combine(date1, time1)
    start2 = datetime.combine(date2, time2)

    end1 = start1 + timedelta(hours=3)
    end2 = start2 + timedelta(hours=3)

    return start1 < end2 and start2 < end1

@login_required
def contact(request):

    customer = request.user

    # Get customer details from logged-in account
    full_name = (
        customer.get_full_name().strip()
        or customer.username
    )

    initial_data = {
        "name": full_name,
        "email": customer.email,
        "phone": customer.mobile,
    }

    # Create form with account details
    if request.method == "POST":
        form = ContactForm(
            request.POST,
            initial=initial_data
        )
    else:
        form = ContactForm(
            initial=initial_data
        )

    # Make name, email and phone read-only
    for field_name in ["name", "email", "phone"]:
        form.fields[field_name].widget.attrs["readonly"] = True

    # Submit contact message
    if request.method == "POST":

        if form.is_valid():

            # Use account details securely
            name = full_name
            email = customer.email
            phone = customer.mobile

            subject = form.cleaned_data["subject"]
            message = form.cleaned_data["message"]

            email_message = f"""New Contact Message - Foodie
            Name: {name}
            Email: {email}
            Phone: {phone}
            Subject: {subject}
            Message:
            {message}
            """
            send_mail(
                subject=f"Foodie Contact: {subject}",
                message=email_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.CONTACT_EMAIL],
                fail_silently=False,
            )

            messages.success(
                request,
                "Your message has been sent successfully!"
            )

            return redirect("contact")

    return render(
        request,
        "restaurant/contact.html",
        {"form": form}
    )


def register(request):
    if request.method == "POST":
        form = CustomerCreationForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)

            # Account stays inactive until email verification
            user.is_active = False
            user.is_email_verified = False
            user.save()

            # Generate 6-digit OTP
            otp = str(secrets.randbelow(900000) + 100000)

            EmailOTP.objects.update_or_create(
                customer=user,
                defaults={
                    "otp_hash": make_password(otp),
                    "expires_at": timezone.now()
                    + timedelta(minutes=10),
                },
            )

            # Send OTP to customer's email
            send_mail(
                subject="Foodie Email Verification",
                message=(
                    f"Hello {user.first_name},\n\n"
                    f"Your Foodie verification OTP is: {otp}\n\n"
                    "This OTP is valid for 10 minutes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            request.session["pending_user_id"] = user.pk

            messages.success(
                request,
                "Registration successful! "
                "Please verify your email using the OTP sent to you."
            )

            return redirect("verify_email")

    else:
        form = CustomerCreationForm()

    return render(
        request,
        "registration/register.html",
        {"form": form}
    )


def verify_email(request):
    user_id = request.session.get("pending_user_id")

    if not user_id:
        messages.error(
            request,
            "Please register before verifying your email."
        )
        return redirect("register")

    try:
        user = Customer.objects.get(
            pk=user_id,
            is_active=False
        )
        otp_record = EmailOTP.objects.get(customer=user)

    except (Customer.DoesNotExist, EmailOTP.DoesNotExist):
        messages.error(
            request,
            "Verification request not found."
        )
        return redirect("register")

    if request.method == "POST":
        entered_otp = request.POST.get("otp", "").strip()

        if timezone.now() >= otp_record.expires_at:
            messages.error(
                request,
                "OTP expired. Please request a new OTP."
            )
            return redirect("resend_otp")

        if check_password(
            entered_otp,
            otp_record.otp_hash
        ):
            user.is_active = True
            user.is_email_verified = True

            user.save(
                update_fields=[
                    "is_active",
                    "is_email_verified"
                ]
            )

            otp_record.delete()

            request.session.pop(
                "pending_user_id",
                None
            )

            messages.success(
                request,
                "Your email has been verified successfully!"
            )

            return redirect("login")

        messages.error(
            request,
            "Invalid OTP. Please enter the correct OTP."
        )

    return render(
        request,
        "registration/verify_email.html"
    )


def resend_otp(request):
    user_id = request.session.get("pending_user_id")

    if not user_id:
        return redirect("register")

    try:
        user = Customer.objects.get(
            pk=user_id,
            is_active=False
        )
    except Customer.DoesNotExist:
        return redirect("register")

    otp = str(secrets.randbelow(900000) + 100000)

    EmailOTP.objects.update_or_create(
        customer=user,
        defaults={
            "otp_hash": make_password(otp),
            "expires_at": timezone.now()
            + timedelta(minutes=10),
        },
    )

    send_mail(
        subject="Foodie New Verification OTP",
        message=(
            f"Your new Foodie verification OTP is: {otp}\n\n"
            "This OTP is valid for 10 minutes."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )

    messages.success(
        request,
        "A new OTP has been sent to your email."
    )

    return redirect("verify_email")


def add_to_cart(request, item_id):
    item = get_object_or_404(MenuItem, pk=item_id, is_available=True)
    cart = request.session.get("cart", {})
    key = str(item.id)
    cart[key] = int(cart.get(key, 0)) + 1
    request.session["cart"] = cart
    messages.success(request, f"{item.name} added to your cart.")
    return redirect(request.META.get("HTTP_REFERER", "menu"))


def cart_detail(request):
    cart = request.session.get("cart", {})
    rows, total = [], Decimal("0.00")
    for item_id, quantity in cart.items():
        try:
            item = MenuItem.objects.get(pk=item_id, is_available=True)
            quantity = int(quantity)
            line_total = item.price * quantity
            rows.append({"item": item, "quantity": quantity, "line_total": line_total})
            total += line_total
        except (MenuItem.DoesNotExist, ValueError, TypeError):
            continue
    return render(request, "restaurant/cart.html", {"rows": rows, "total": total})


def update_cart(request, item_id):
    if request.method == "POST":
        cart = request.session.get("cart", {})
        action = request.POST.get("action")
        key = str(item_id)
        if key in cart:
            if action == "remove":
                cart.pop(key, None)
            elif action == "minus":
                cart[key] = int(cart[key]) - 1
                if cart[key] <= 0:
                    cart.pop(key, None)
            elif action == "plus":
                cart[key] = int(cart[key]) + 1
        request.session["cart"] = cart
    return redirect("cart")


client = razorpay.Client(
    auth=(
        settings.RAZORPAY_API_KEY,
        settings.RAZORPAY_API_SECRET
    )
)


@login_required
def checkout(request):

    cart = request.session.get("cart", {})

    if not cart:
        messages.info(request, "Your cart is empty.")
        return redirect("menu")

    # Checkout attempt token (session-level retry protection)
    checkout_token = request.session.get("checkout_token")

    if not checkout_token:
        checkout_token = str(uuid.uuid4())
        request.session["checkout_token"] = checkout_token

    cart_items = []
    total = Decimal("0.00")

    for item_id, quantity in cart.items():
        try:
            item = MenuItem.objects.get(
                pk=item_id,
                is_available=True
            )

            quantity = int(quantity)

            if quantity <= 0:
                continue

            cart_items.append((item, quantity))
            total += item.price * quantity

        except (MenuItem.DoesNotExist, ValueError, TypeError):
            continue

    if not cart_items:
        request.session["cart"] = {}
        messages.info(request, "Your cart has no valid items.")
        return redirect("menu")

    initial = {
        "customer_name": (
            request.user.get_full_name().strip()
            or request.user.username
        ),
        "email": request.user.email,
        "phone": request.user.mobile,
    }

    payment_data = None
    payment_error = None
    payment_method = ""

    if request.method == "POST":

        submitted_token = request.POST.get("checkout_token")

        # Reject stale or invalid checkout submissions
        if submitted_token != checkout_token:
            payment_error = (
                "This checkout session has expired. "
                "Please refresh and try again."
            )
            form = CheckoutForm(request.POST)

        else:

            payment_method = request.POST.get("payment_method", "")

            form = CheckoutForm(request.POST)

            if payment_method not in ["online", "cod"]:
                payment_error = "Please select a payment method."

            elif form.is_valid():

                # Reuse pending Razorpay order on retry
                pending_order_id = request.session.get(
                    "pending_payment_order"
                )

                existing_order = None

                if payment_method == "online" and pending_order_id:
                    existing_order = Order.objects.filter(
                        pk=pending_order_id,
                        customer=request.user,
                        payment_method="online",
                        payment_status="pending",
                    ).first()

                try:

                    if existing_order:
                        order = existing_order

                    else:

                        with transaction.atomic():

                            order = form.save(commit=False)

                            order.customer = request.user
                            order.customer_name = (
                                request.user.get_full_name().strip()
                                or request.user.username
                            )
                            order.email = request.user.email
                            order.phone = request.user.mobile
                            order.total = total
                            order.payment_method = payment_method
                            order.payment_status = "pending"
                            order.save()

                            for item, quantity in cart_items:
                                OrderItem.objects.create(
                                    order=order,
                                    menu_item=item,
                                    quantity=quantity,
                                    price_at_order=item.price
                                )

                    # COD
                    if payment_method == "cod":
                        try:
                            send_order_confirmation(order)
                        except Exception:
                            logger.exception(
                                "COD order confirmation email failed for order %s",
                                order.pk
                            )

                        request.session["cart"] = {}
                        request.session.pop(
                            "checkout_token", None
                        )
                        request.session.pop(
                            "pending_payment_order", None
                        )

                        messages.success(
                            request,
                            "Your order has been placed successfully. "
                            "Pay cash when your order is delivered."
                        )

                        return redirect("my_orders")

                    # Razorpay online payment
                    if order.razorpay_order_id:
                        razorpay_order_id = order.razorpay_order_id

                    else:
                        razorpay_order = client.order.create({
                            "amount": int(order.total * 100),
                            "currency": "INR",
                            "receipt": f"foodie_order_{order.pk}",
                        })

                        razorpay_order_id = razorpay_order["id"]

                        order.razorpay_order_id = razorpay_order_id
                        order.save(
                            update_fields=["razorpay_order_id"]
                        )

                    request.session["pending_payment_order"] = order.pk

                    payment_data = {
                        "key": settings.RAZORPAY_API_KEY,
                        "amount": int(order.total * 100),
                        "currency": "INR",
                        "razorpay_order_id": razorpay_order_id,
                        "order_pk": order.pk,
                        "customer_name": order.customer_name,
                        "email": order.email,
                        "phone": order.phone,
                    }

                except Exception:
                    logger.exception(
                        "Checkout/payment initiation failed"
                    )

                    payment_error = (
                        "Unable to process your order/payment. "
                        "Please try again."
                    )

    else:
        form = CheckoutForm(initial=initial)

    area_locations = {}

    for area in Area.objects.all():
        area_locations[str(area.id)] = [
            {
                "id": location.id,
                "name": location.location_name
            }
            for location in Location.objects.filter(area=area)
        ]

    return render(
        request,
        "restaurant/checkout.html",
        {
            "form": form,
            "cart_items": cart_items,
            "total": total,
            "area_locations": area_locations,
            "payment_data": payment_data,
            "payment_error": payment_error,
            "payment_method": payment_method,
            "checkout_token": checkout_token,
        }
    )



def verify_razorpay_payment(request):
    if request.method != "POST":
        return JsonResponse(
            {"success": False, "message": "POST method required."},
            status=405
        )

    try:
        data = json.loads(request.body)

        razorpay_order_id = data.get("razorpay_order_id")
        razorpay_payment_id = data.get("razorpay_payment_id")
        razorpay_signature = data.get("razorpay_signature")

        if not all([
            razorpay_order_id,
            razorpay_payment_id,
            razorpay_signature
        ]):
            return JsonResponse({
                "success": False,
                "message": "Payment verification data is incomplete."
            }, status=400)

        pending_order_id = request.session.get(
            "pending_payment_order"
        )

        if not pending_order_id:
            return JsonResponse({
                "success": False,
                "message": "Payment session expired. Please contact Foodie."
            }, status=400)

        order = Order.objects.filter(
            pk=pending_order_id,
            razorpay_order_id=razorpay_order_id
        ).first()

        if not order:
            return JsonResponse({
            "success": False,
            "message": "Order not found or payment session expired."
            }, status=404)

        # Ensure logged-in customer can only verify their own order.
        if request.user.is_authenticated:
            if order.customer_id != request.user.pk:
                return JsonResponse({
                    "success": False,
                    "message": "This order does not belong to your account."
                }, status=403)

        # Verify signature on the server
        client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature,
        })

        # Confirm payment details against Razorpay
        payment = client.payment.fetch(razorpay_payment_id)

        if payment.get("order_id") != razorpay_order_id:
            return JsonResponse({
                "success": False,
                "message": "Payment order mismatch."
            }, status=400)

        if int(payment.get("amount", 0)) != int(order.total * 100):
            return JsonResponse({
                "success": False,
                "message": "Payment amount mismatch."
            }, status=400)

        if payment.get("currency") != "INR":
            return JsonResponse({
                "success": False,
                "message": "Payment currency mismatch."
            }, status=400)

        if payment.get("status") != "captured":
            return JsonResponse({
                "success": False,
                "message": (
                    "Payment is not captured yet. "
                    "Please wait or contact Foodie."
                )
            }, status=400)

        send_confirmation = False

        with transaction.atomic():
            locked_order = Order.objects.select_for_update().get(
                pk=order.pk
            )

            if locked_order.payment_status != "paid":
                locked_order.payment_status = "paid"
                locked_order.razorpay_payment_id = razorpay_payment_id

                # Set this only if "Received" is a valid status
                # choice in your Order model.
                locked_order.status = "Received"

                locked_order.save(update_fields=[
                    "payment_status",
                    "razorpay_payment_id",
                    "status",
                ])

                send_confirmation = True

        # Send confirmation only once, after verified capture.
        if send_confirmation:
            try:
                send_order_confirmation(
                    Order.objects.get(pk=order.pk)
                )
            except Exception:
                # Payment remains successful even if email fails.
                pass

        request.session.pop("pending_payment_order", None)
        request.session["cart"] = {}

        return JsonResponse({
            "success": True,
            "message": "Payment successful! Your order is confirmed.",
            "redirect_url": (
                reverse("my_orders")
                if request.user.is_authenticated
                else reverse("home")
            )
        })

    except razorpay.errors.SignatureVerificationError:
        return JsonResponse({
            "success": False,
            "message": "Payment signature verification failed."
        }, status=400)

    except Order.DoesNotExist:
        return JsonResponse({
            "success": False,
            "message": "Order not found."
        }, status=404)

    except Exception:
        return JsonResponse({
            "success": False,
            "message": (
                "Could not verify payment. "
                "Please check your payment status before retrying."
            )
        }, status=400)


@login_required
def my_orders(request):
    orders = Order.objects.filter(
    customer=request.user,
    customer_hidden=False
).prefetch_related("items", "items__menu_item")    
    return render(request, "restaurant/my_orders.html", {"orders": orders})


@login_required
@require_POST
def delete_order_history(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        customer=request.user
    )

    # Only completed or cancelled orders can be hidden
    if order.status in ["Completed", "Cancelled"]:
        order.customer_hidden = True
        order.save(update_fields=["customer_hidden"])

    return redirect("my_orders")

@login_required
def profile(request):
    return render(request, "restaurant/profile.html")


@login_required
def update_profile(request):
    customer = request.user

    if request.method == "POST":
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        mobile = request.POST.get("mobile", "").strip()

        if not all([first_name, last_name, email, mobile]):
            messages.error(request, "All fields are required.")

        elif customer.__class__.objects.filter(
            email=email
        ).exclude(pk=customer.pk).exists():
            messages.error(request, "Email already registered.")

        elif customer.__class__.objects.filter(
            mobile=mobile
        ).exclude(pk=customer.pk).exists():
            messages.error(request, "Mobile number already registered.")

        elif len(mobile) > 15:
            messages.error(request, "Mobile number is too long.")

        else:
            customer.first_name = first_name
            customer.last_name = last_name
            customer.email = email
            customer.mobile = mobile

            customer.save()

            messages.success(
                request,
                "Your profile has been updated successfully!"
            )
            return redirect("profile")

    return render(
        request,
        "restaurant/update_profile.html",
        {"customer": customer}
    )

@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)

            messages.success(
                request,
                "Your password has been changed successfully."
            )
            return redirect("profile")
    else:
        form = PasswordChangeForm(request.user)

    return render(
        request,
        "restaurant/change_password.html",
        {"form": form}
    )


@login_required
def available_tables(request):

    if request.method != "GET":
        return JsonResponse(
            {"error": "GET request required"},
            status=405
        )

    try:
        capacity = int(request.GET.get("capacity"))
        booking_date = datetime.strptime(
            request.GET.get("date"),
            "%Y-%m-%d"
        ).date()

        booking_time = datetime.strptime(
            request.GET.get("time"),
            "%H:%M"
        ).time()

    except (ValueError, TypeError):
        return JsonResponse(
            {"error": "Invalid date, time or category"},
            status=400
        )

    if capacity not in [2, 4, 6, 8]:
        return JsonResponse(
            {"error": "Invalid table category"},
            status=400
        )

    if booking_date < timezone.localdate():
        return JsonResponse(
            {"error": "Past dates are not allowed"},
            status=400
        )

    tables = RestaurantTable.objects.filter(
        capacity=capacity,
        is_active=True
    ).order_by("name")

    available = []

    for table in tables:
        if table_is_available(
            table,
            booking_date,
            booking_time
        ):
            available.append({
                "id": table.id,
                "name": table.name,
            })

    return JsonResponse({
        "tables": available
    })


def forgot_password(request):

    if request.method == "POST":

        form = ForgotPasswordForm(request.POST)

        if form.is_valid():

            username = form.cleaned_data["username"].strip()

            user = User.objects.filter(
                username__iexact=username,
                is_email_verified=True,
                is_active=True
            ).first()

            print("USERNAME:", username)
            print("USER FOUND:", user is not None)

            if user:
                print("EMAIL EXISTS:", bool(user.email))
                print("EMAIL VERIFIED:", user.is_email_verified)
                print("ACCOUNT ACTIVE:", user.is_active)

                otp = str(secrets.randbelow(900000) + 100000)

                PasswordResetOTP.objects.filter(
                    user=user
                ).delete()

                reset_otp = PasswordResetOTP.objects.create(
                    user=user,
                    otp_hash=make_password(otp),
                    expires_at=timezone.now() + timedelta(minutes=5)
                )

                try:

                    email_sent = send_mail(
                        subject="Foodie Password Reset OTP",
                        message=(
                            f"Hello {user.username},\n\n"
                            f"Your Foodie password reset OTP is: {otp}\n\n"
                            "This OTP expires in 5 minutes.\n"
                            "Do not share this OTP with anyone.\n\n"
                            "Foodie Team"
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[user.email],
                        fail_silently=False,
                    )

                    if email_sent == 1:

                        request.session["reset_otp_id"] = reset_otp.id

                        return redirect("verify_reset_otp")

                    reset_otp.delete()

                    logger.error(
                        "Password reset email was not accepted by backend."
                    )

                except Exception:

                    reset_otp.delete()

                    logger.exception(
                        "Foodie password reset email sending failed."
                    )

            messages.error(
                request,
                "Unable to send OTP. Check your username and registered "
                "email verification, or try again later."
            )

    else:
        form = ForgotPasswordForm()

    return render(
        request,
        "registration/forgot_password.html",
        {"form": form}
    )


def verify_reset_otp(request):

    otp_id = request.session.get("reset_otp_id")

    if not otp_id:
        return redirect("forgot_password")

    reset_otp = PasswordResetOTP.objects.filter(
        id=otp_id
    ).first()

    if not reset_otp:
        request.session.pop("reset_otp_id", None)
        return redirect("forgot_password")

    if request.method == "POST":

        form = VerifyOTPForm(request.POST)

        if form.is_valid():

            if reset_otp.is_expired():

                reset_otp.delete()
                request.session.pop("reset_otp_id", None)

                messages.error(
                    request,
                    "OTP expired. Please request a new OTP."
                )

                return redirect("forgot_password")

            if reset_otp.attempts >= 5:

                reset_otp.delete()
                request.session.pop("reset_otp_id", None)

                messages.error(
                    request,
                    "Too many attempts. Please request a new OTP."
                )

                return redirect("forgot_password")

            reset_otp.attempts += 1

            reset_otp.save(update_fields=["attempts"])

            entered_otp = form.cleaned_data["otp"].strip()

            if check_password(
                entered_otp,
                reset_otp.otp_hash
            ):

                user_id = reset_otp.user_id

                reset_otp.delete()

                request.session.cycle_key()

                request.session["password_reset_verified"] = user_id

                request.session["password_reset_verified_at"] = (
                    timezone.now().timestamp()
                )

                request.session.pop("reset_otp_id", None)

                return redirect("set_new_password")

            messages.error(request, "Invalid OTP. Please try again.")

    else:
        form = VerifyOTPForm()

    return render(
        request,
        "registration/verify_reset_otp.html",
        {"form": form}
    )


def set_new_password(request):

    user_id = request.session.get(
        "password_reset_verified"
    )

    verified_at = request.session.get(
        "password_reset_verified_at"
    )

    if not user_id or not verified_at:
        return redirect("forgot_password")

    if timezone.now().timestamp() - verified_at > 300:

        request.session.pop(
            "password_reset_verified",
            None
        )

        request.session.pop(
            "password_reset_verified_at",
            None
        )

        messages.error(
            request,
            "Password reset session expired. Please verify again."
        )

        return redirect("forgot_password")

    user = User.objects.filter(pk=user_id).first()

    if not user:
        return redirect("forgot_password")

    if request.method == "POST":

        form = NewPasswordForm(user, request.POST)

        if form.is_valid():

            form.save()

            request.session.pop(
                "password_reset_verified",
                None
            )

            request.session.pop(
                "password_reset_verified_at",
                None
            )

            request.session.pop(
                "reset_otp_id",
                None
            )

            messages.success(
                request,
                "Password changed successfully. Please login."
            )

            return redirect("login")

    else:
        form = NewPasswordForm(user)

    return render(
        request,
        "registration/set_new_password.html",
        {"form": form}
    )




@require_POST
def foodie_ai_assistant(request):
    import traceback

    try:
        data = json.loads(request.body)
        user_message = data.get("message", "").strip()

        if not user_message:
            return JsonResponse({
                "success": False,
                "message": "Please enter your question.",
                "items": []
            }, status=400)

        if len(user_message) > 500:
            return JsonResponse({
                "success": False,
                "message": "Your message is too long.",
                "items": []
            }, status=400)

        result = search_menu_with_gemini(user_message)
        return JsonResponse(result)

    except Exception:
        print("\n========== FOODIE AI ERROR ==========")
        traceback.print_exc()
        print("=====================================\n")

        return JsonResponse({
            "success": False,
            "message": "The AI assistant is temporarily unavailable. Please try again.",
            "items": []
        }, status=500)
