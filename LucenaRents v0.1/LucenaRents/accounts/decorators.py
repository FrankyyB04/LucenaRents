from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def active_user_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if getattr(request.user, 'is_account_suspended', False):
            messages.error(request, "Your account has been suspended by the administrator.")
            return redirect('properties:contact')
        return view_func(request, *args, **kwargs)
    return _wrapped


def verified_landlord_required(view_func):
    @wraps(view_func)
    @active_user_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.can_publish_listings:
            if request.user.landlord_status == 'PENDING':
                messages.warning(request, "Your landlord verification is pending administrator approval.")
            else:
                messages.info(request, "Only administrator-approved landlords can publish listings. Submit your verification below.")
            return redirect('accounts:landlord_verification')
        return view_func(request, *args, **kwargs)
    return _wrapped


def admin_staff_required(view_func):
    @wraps(view_func)
    @active_user_required
    def _wrapped(request, *args, **kwargs):
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, "Administrator privileges are required.")
            return redirect('properties:timeline')
        return view_func(request, *args, **kwargs)
    return _wrapped
