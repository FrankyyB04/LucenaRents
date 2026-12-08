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


def renter_required(view_func):
    @wraps(view_func)
    @active_user_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_renter_role:
            messages.info(request, "That section is tailored for Renter accounts.")
            return redirect(request.user.home_url_name)
        return view_func(request, *args, **kwargs)
    return _wrapped


def verified_landlord_required(view_func):
    @wraps(view_func)
    @active_user_required
    def _wrapped(request, *args, **kwargs):
        if request.user.is_renter_role:
            messages.error(request, "Renter accounts cannot create or manage property listings.")
            return redirect('properties:landing')
        if not request.user.can_manage_listings:
            messages.error(request, "Your listing privileges are currently restricted. Contact support for assistance.")
            return redirect(request.user.home_url_name)
        return view_func(request, *args, **kwargs)
    return _wrapped


def admin_staff_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"/accounts/admin-login/?next={request.path}")
        if getattr(request.user, 'is_account_suspended', False):
            messages.error(request, "Your account has been suspended by the administrator.")
            return redirect('properties:contact')
        if not request.user.is_admin_role:
            messages.error(request, "Administrator privileges are required.")
            return redirect(request.user.home_url_name)
        return view_func(request, *args, **kwargs)
    return _wrapped
