from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password, check_password
from django.db.models import Q
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .decorators import active_user_required
from .forms import LandlordVerificationForm, ProfileUpdateForm, SecureLoginForm, SecureRegistrationForm
from .models import User
from interactions.models import Notification


DUMMY_HASH = make_password("LucenaRentsDummyConstantTimeCheck!2026")


def register_view(request):
    if request.user.is_authenticated:
        return redirect('properties:timeline')

    if request.method == 'POST':
        form = SecureRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            intent = form.cleaned_data['account_intent']
            if intent in ('LANDLORD', 'BOTH'):
                user.landlord_status = User.LandlordStatus.PENDING
            user.save()

            if user.landlord_status == User.LandlordStatus.PENDING:
                for admin_user in User.objects.filter(is_staff=True):
                    Notification.objects.create(
                        recipient=admin_user,
                        title="New Landlord Verification Request",
                        message=f"{user.display_name} (@{user.username}) registered and requested landlord verification.",
                        link="/dashboard/admin/"
                    )

            login(request, user)
            if user.landlord_status == User.LandlordStatus.PENDING:
                messages.success(request, f"Welcome to LucenaRents, {user.first_name}! Complete your Landlord ID verification to publish properties.")
                return redirect('accounts:landlord_verification')

            messages.success(request, f"Account created securely! Welcome to LucenaRents, {user.first_name}.")
            return redirect('properties:timeline')
    else:
        form = SecureRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('properties:timeline')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = SecureLoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data['identifier'].strip()
            password = form.cleaned_data['password']

            user_obj = User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier)).first()

            if user_obj and user_obj.is_locked_out:
                remaining = int((user_obj.locked_until - timezone.now()).total_seconds() // 60) + 1
                messages.error(request, f"Account temporarily locked due to multiple failed attempts. Try again in {remaining} minute(s).")
                return render(request, 'accounts/login.html', {'form': form, 'next': next_url})

            if user_obj:
                authenticated_user = authenticate(request, username=user_obj.username, password=password)
            else:
                check_password(password, DUMMY_HASH)
                authenticated_user = None

            if authenticated_user is not None:
                if authenticated_user.is_account_suspended:
                    messages.error(request, "Your account has been suspended by the administrator.")
                    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})

                authenticated_user.failed_login_attempts = 0
                authenticated_user.locked_until = None
                authenticated_user.save(update_fields=['failed_login_attempts', 'locked_until'])

                login(request, authenticated_user)
                messages.success(request, f"Welcome back, {authenticated_user.display_name}!")

                if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    return redirect(next_url)
                return redirect('properties:timeline')
            else:
                if user_obj:
                    user_obj.failed_login_attempts += 1
                    if user_obj.failed_login_attempts >= 5:
                        user_obj.locked_until = timezone.now() + timedelta(minutes=15)
                        user_obj.save(update_fields=['failed_login_attempts', 'locked_until'])
                        messages.error(request, "Maximum login attempts exceeded. Account locked for 15 minutes.")
                    else:
                        user_obj.save(update_fields=['failed_login_attempts'])
                        left = 5 - user_obj.failed_login_attempts
                        messages.error(request, f"Invalid credentials. {left} attempt(s) remaining before lockout.")
                else:
                    messages.error(request, "Invalid username/email or password.")
    else:
        form = SecureLoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, "You have been signed out securely.")
    return redirect('properties:landing')


@active_user_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})


@active_user_required
def landlord_verification_view(request):
    if request.method == 'POST':
        form = LandlordVerificationForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            if user.landlord_status != User.LandlordStatus.APPROVED:
                user.landlord_status = User.LandlordStatus.PENDING
            user.save()

            for admin_user in User.objects.filter(is_staff=True):
                Notification.objects.create(
                    recipient=admin_user,
                    title="Landlord ID Submitted for Review",
                    message=f"{user.display_name} uploaded verification credentials ({user.government_id_type}).",
                    link="/dashboard/admin/"
                )

            messages.success(request, "Verification documents submitted! An administrator will review your landlord status shortly.")
            return redirect('accounts:landlord_verification')
    else:
        form = LandlordVerificationForm(instance=request.user)
    return render(request, 'accounts/landlord_verification.html', {'form': form})
