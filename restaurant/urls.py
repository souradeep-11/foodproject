from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("menu/", views.menu, name="menu"),
    path("reservation/", views.reservation, name="reservation"),
    path("contact/", views.contact, name="contact"),
    path("register/", views.register, name="register"),
    path("verify-email/", views.verify_email, name="verify_email"),
    path("resend-otp/", views.resend_otp, name="resend_otp"),  
    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("cart/", views.cart_detail, name="cart"),
    path("cart/add/<int:item_id>/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<int:item_id>/", views.update_cart, name="update_cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("my-orders/", views.my_orders, name="my_orders"), 
    path("profile/", views.profile, name="profile"),
    path("profile/update/", views.update_profile, name="update_profile"),
    path("change-password/", views.change_password, name="change_password"),
    path('my-reservations/',views.my_reservations,name='my_reservations'),
    path("reservation/",views.reservation,name="reservation"),
    path("available-tables/",views.available_tables,name="available_tables"),
    path("checkout/verify-payment/",views.verify_razorpay_payment,name="verify_razorpay_payment"),
    path("orders/<int:order_id>/delete/",views.delete_order_history,name="delete_order_history"),
    path("forgot-password/",views.forgot_password,name="forgot_password"),
    path("verify-reset-otp/",views.verify_reset_otp,name="verify_reset_otp"),
    path("set-new-password/",views.set_new_password,name="set_new_password"),
    path("ai-assistant/",views.foodie_ai_assistant,name="foodie_ai_assistant"),
]

