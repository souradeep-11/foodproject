from django import forms
from django.utils import timezone
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.forms import SetPasswordForm
from .models import  Customer,Reservation, ContactMessage, Order, Area, Location
from datetime import time
# Registration Form
class CustomerCreationForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model = Customer
        fields = [
            'first_name',
            'last_name',
            'mobile',
            'email',
            'username'
        ]
         # Customize default Django help text
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['username'].help_text = "Choose a unique username."
        self.fields['password1'].help_text = "Use at least 8 characters with letters and numbers."
        self.fields['password2'].help_text = "Enter the same password again to confirm."

# Reservation Form
class ReservationForm(forms.ModelForm):

    SERVICE_CHOICES = [
        ('Candlelight Dinner', 'Romantic Candlelight Dinner'),
        ('Birthday Decoration', 'Birthday Decoration'),
        ('Anniversary Decoration', 'Anniversary Decoration'),
        ('Flower Decoration', 'Flower Decoration'),
        ('Cake Arrangement', 'Cake Arrangement'),
        ('Window Seating', 'Window-side Seating'),
        ('Private Dining', 'Private Dining'),
        ('Normal Setup', 'Normal Table Setup'),
    ]

    services = forms.MultipleChoiceField(choices=SERVICE_CHOICES,required=False,widget=forms.CheckboxSelectMultiple())
    class Meta:
        model = Reservation
        fields = [
            'date',
            'time',
            'guests',
            'occasion',
            'services',
            'notes',
        ]
        widgets = {
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'time': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
            'guests': forms.Select(attrs={
                'class': 'form-control'
            }),
            'occasion': forms.Select(attrs={
                'class': 'form-control'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Write your special requirements here...'
            }),
        }
    def clean_date(self):
        booking_date = self.cleaned_data['date']
        if booking_date < timezone.localdate():
            raise forms.ValidationError(
                "Please select today or a future date."
            )
        return booking_date


# Contact Form
class ContactForm(forms.Form):
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            "placeholder": "Your full name",
            "class": "contact-input"
        })
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            "placeholder": "Your email address",
            "class": "contact-input"
        })
    )

    phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Your phone number",
            "class": "contact-input"
        })
    )

    subject = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            "placeholder": "Subject",
            "class": "contact-input"
        })
    )

    message = forms.CharField(
        widget=forms.Textarea(attrs={
            "placeholder": "Write your message here...",
            "class": "contact-input",
            "rows": 5
        })
    )


# Checkout Form
class CheckoutForm(forms.ModelForm):
    area = forms.ModelChoiceField(
        queryset=Area.objects.all(),
        empty_label="Select Area",
        label="Area Name"
    )
    class Meta:
        model = Order
        fields = ["customer_name","email","phone","area","location","address"]
        widgets = {
            "customer_name": forms.TextInput(attrs={
                "placeholder": "Customer name",
                "readonly": "readonly"
            }),
            "email": forms.EmailInput(attrs={
                "placeholder": "Email address",
                "readonly": "readonly"
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "Mobile number",
                "readonly": "readonly"
            }),
            "address": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Enter your complete delivery address"
            })
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        area_id = (
            self.data.get("area")
            if self.is_bound
            else self.initial.get("area")
        )
        if area_id:
            self.fields["location"].queryset = Location.objects.filter(
                area_id=area_id
            )
        else:
            self.fields["location"].queryset = Location.objects.none()

        self.fields["location"].empty_label = "Select Location"
    def clean(self):
        cleaned_data = super().clean()

        area = cleaned_data.get("area")
        location = cleaned_data.get("location")

        if area and location and location.area_id != area.id:
            self.add_error(
                "location",
                "Please select a location belonging to the selected area."
            )
        return cleaned_data





class ForgotPasswordForm(forms.Form):
    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(
            attrs={"placeholder": "Enter your username"}
        )
    )


class VerifyOTPForm(forms.Form):
    otp = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Enter 6 digit OTP",
                "autocomplete": "one-time-code"
            }
        )
    )


class NewPasswordForm(SetPasswordForm):
    pass