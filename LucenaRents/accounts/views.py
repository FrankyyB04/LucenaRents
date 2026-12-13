from datetime import timedelta
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password, check_password
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import active_user_required, verified_landlord_required
from .forms import LandlordVerificationForm, ProfileUpdateForm, SecureLoginForm, SecureRegistrationForm
from .models import User, UserBlock, LUCENA_BARANGAYS
from interactions.forms import UserReviewForm
from interactions.models import Notification, RentalRecord, UserReview
from properties.models import Property, SavedProperty


DUMMY_HASH = make_password("LucenaRentsDummyConstantTimeCheck!2026")


def _safe_return_url(request, fallback='properties:landing'):
    return_to = request.POST.get('return_to') or request.GET.get('return_to') or ''
    if return_to and url_has_allowed_host_and_scheme(return_to, allowed_hosts={request.get_host()}):
        if not return_to.startswith('/accounts/login') and not return_to.startswith('/accounts/register'):
            return return_to
    return fallback


def register_view(request):
    if request.user.is_authenticated:
        return redirect(request.user.home_url_name)

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = SecureRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()

            login(request, user)
            if user.is_landlord_role:
                messages.success(
                    request,
                    f"Welcome to LucenaRents, {user.first_name}! Your Landlord workspace is ready. Submit your ID verification so your listings go live on the marketplace."
                )
                return redirect('interactions:landlord_dashboard')

            messages.success(
                request,
                f"Welcome to LucenaRents, {user.first_name}! Explore verified homes across Lucena City."
            )
            if (
                next_url
                and not next_url.startswith('/dashboard/admin')
                and not next_url.startswith('/dashboard/landlord')
                and not next_url.startswith('/properties/create')
                and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})
            ):
                return redirect(next_url)
            return redirect('properties:landing')

        safe_post = {
            k: v for k, v in request.POST.items()
            if k not in ('password', 'confirm_password', 'csrfmiddlewaretoken')
        }
        request.session['auth_modal_state'] = {
            'mode': 'register',
            'next': next_url,
            'post': safe_post,
            'errors': {field: list(errs) for field, errs in form.errors.items()},
        }
        return redirect(_safe_return_url(request))

    request.session['auth_modal_state'] = {
        'mode': 'register',
        'next': next_url,
    }
    return redirect(_safe_return_url(request))


def _authenticate_user_form(request, form, require_staff=False):
    identifier = form.cleaned_data['identifier'].strip()
    password = form.cleaned_data['password']
    user_obj = User.objects.filter(Q(username__iexact=identifier) | Q(email__iexact=identifier)).first()

    if user_obj and user_obj.is_locked_out:
        remaining = int((user_obj.locked_until - timezone.now()).total_seconds() // 60) + 1
        err_msg = f"Account temporarily locked due to multiple failed attempts. Try again in {remaining} minute(s)."
        form.add_error(None, err_msg)
        messages.error(request, err_msg)
        return None

    if user_obj:
        authenticated_user = authenticate(request, username=user_obj.username, password=password)
    else:
        check_password(password, DUMMY_HASH)
        authenticated_user = None

    if authenticated_user is not None:
        if authenticated_user.is_account_suspended:
            err_msg = "Your account has been suspended by the administrator."
            form.add_error(None, err_msg)
            messages.error(request, err_msg)
            return None

        if require_staff and not authenticated_user.is_admin_role:
            err_msg = "This account does not have administrator privileges."
            form.add_error(None, err_msg)
            messages.error(request, err_msg)
            return None

        authenticated_user.failed_login_attempts = 0
        authenticated_user.locked_until = None
        authenticated_user.save(update_fields=['failed_login_attempts', 'locked_until'])
        return authenticated_user

    if user_obj:
        user_obj.failed_login_attempts += 1
        if user_obj.failed_login_attempts >= 5:
            user_obj.locked_until = timezone.now() + timedelta(minutes=15)
            user_obj.save(update_fields=['failed_login_attempts', 'locked_until'])
            err_msg = "Maximum login attempts exceeded. Account locked for 15 minutes."
        else:
            user_obj.save(update_fields=['failed_login_attempts'])
            left = 5 - user_obj.failed_login_attempts
            err_msg = f"Invalid credentials. {left} attempt(s) remaining before lockout."
    else:
        err_msg = "Invalid username/email or password."

    form.add_error(None, err_msg)
    messages.error(request, err_msg)
    return None


def login_view(request):
    if request.user.is_authenticated:
        return redirect(request.user.home_url_name)

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = SecureLoginForm(request.POST)
        if form.is_valid():
            authenticated_user = _authenticate_user_form(request, form, require_staff=False)
            if authenticated_user is not None:
                login(request, authenticated_user)
                messages.success(request, f"Welcome back, {authenticated_user.display_name}!")
                if authenticated_user.is_admin_role:
                    return redirect('interactions:admin_dashboard')
                if authenticated_user.is_landlord_role:
                    return redirect('interactions:landlord_dashboard')
                if (
                    next_url
                    and not next_url.startswith('/dashboard/admin')
                    and not next_url.startswith('/dashboard/landlord')
                    and not next_url.startswith('/properties/create')
                    and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})
                ):
                    return redirect(next_url)
                return redirect('properties:landing')

        safe_post = {
            k: v for k, v in request.POST.items()
            if k not in ('password', 'csrfmiddlewaretoken')
        }
        request.session['auth_modal_state'] = {
            'mode': 'login',
            'next': next_url,
            'post': safe_post,
            'errors': {field: list(errs) for field, errs in form.errors.items()},
        }
        return redirect(_safe_return_url(request))

    request.session['auth_modal_state'] = {
        'mode': 'login',
        'next': next_url,
    }
    return redirect(_safe_return_url(request))

def admin_login_view(request):
    if request.user.is_authenticated:
        if request.user.is_admin_role:
            return redirect('interactions:admin_dashboard')
        messages.error(request, "Administrator privileges are required.")
        return redirect(request.user.home_url_name)

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = SecureLoginForm(request.POST)
        if form.is_valid():
            authenticated_user = _authenticate_user_form(request, form, require_staff=True)
            if authenticated_user is not None:
                login(request, authenticated_user)
                messages.success(request, f"Welcome to the Admin Command Center, {authenticated_user.display_name}!")
                if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    return redirect(next_url)
                return redirect('interactions:admin_dashboard')
    else:
        form = SecureLoginForm()

    return render(request, 'accounts/admin_login.html', {'form': form, 'next': next_url})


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

    blocked_users = UserBlock.objects.filter(blocker=request.user).select_related('blocked')
    return render(request, 'accounts/profile.html', {
        'form': form,
        'blocked_users': blocked_users,
    })


def public_profile_view(request, username):
    profile_user = get_object_or_404(User, username__iexact=username)

    user_listings = (
        Property.objects.filter(
            landlord=profile_user,
            is_published=True,
            is_archived=False,
            landlord__is_account_suspended=False,
        )
        .prefetch_related('images', 'reviews')
        .order_by('-created_at')
    )

    lister_reviews = (
        UserReview.objects.filter(reviewed_user=profile_user, role_reviewed='LISTER')
        .select_related('reviewer')
    )
    renter_reviews = (
        UserReview.objects.filter(reviewed_user=profile_user, role_reviewed='RENTER')
        .select_related('reviewer')
    )

    lister_total = lister_reviews.count()
    lister_star_rows = []
    for star in (5, 4, 3, 2, 1):
        cnt = lister_reviews.filter(rating=star).count()
        pct = int((cnt / lister_total) * 100) if lister_total else 0
        lister_star_rows.append({'star': star, 'count': cnt, 'pct': pct})

    renter_total = renter_reviews.count()
    renter_star_rows = []
    for star in (5, 4, 3, 2, 1):
        cnt = renter_reviews.filter(rating=star).count()
        pct = int((cnt / renter_total) * 100) if renter_total else 0
        renter_star_rows.append({'star': star, 'count': cnt, 'pct': pct})

    is_blocked_by_me = False
    is_blocked_either = False
    saved_ids = set()
    existing_lister_review = None
    existing_renter_review = None

    if request.user.is_authenticated:
        is_blocked_by_me = request.user.has_blocked(profile_user)
        is_blocked_either = request.user.is_blocked_with(profile_user)
        if request.user.is_renter_role:
            saved_ids = set(SavedProperty.objects.filter(user=request.user).values_list('property_id', flat=True))
        if request.user != profile_user:
            existing_lister_review = UserReview.objects.filter(
                reviewed_user=profile_user, reviewer=request.user, role_reviewed='LISTER'
            ).first()
            existing_renter_review = UserReview.objects.filter(
                reviewed_user=profile_user, reviewer=request.user, role_reviewed='RENTER'
            ).first()

    completed_rentals_count = RentalRecord.objects.filter(
        renter=profile_user, status__in=['CURRENT', 'COMPLETED']
    ).count()

    show_lister_section = (
        profile_user.is_landlord_role
        or user_listings.exists()
        or lister_total > 0
        or profile_user.is_verified_lister
    )

    return render(request, 'accounts/public_profile.html', {
        'profile_user': profile_user,
        'user_listings': user_listings,
        'lister_reviews': lister_reviews,
        'renter_reviews': renter_reviews,
        'lister_star_rows': lister_star_rows,
        'renter_star_rows': renter_star_rows,
        'show_lister_section': show_lister_section,
        'is_blocked_by_me': is_blocked_by_me,
        'is_blocked_either': is_blocked_either,
        'saved_ids': saved_ids,
        'lister_review_form': UserReviewForm(instance=existing_lister_review, initial={'role_reviewed': 'LISTER'}),
        'renter_review_form': UserReviewForm(instance=existing_renter_review, initial={'role_reviewed': 'RENTER'}),
        'completed_rentals_count': completed_rentals_count,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@active_user_required
@require_POST
def toggle_block_user_view(request, username):
    target_user = get_object_or_404(User, username__iexact=username)
    if target_user == request.user:
        messages.error(request, "You cannot block yourself.")
        return redirect('accounts:profile')

    block_obj, created = UserBlock.objects.get_or_create(
        blocker=request.user,
        blocked=target_user,
        defaults={'reason': request.POST.get('reason', '')[:200]}
    )
    if not created:
        block_obj.delete()
        messages.success(request, f"Unblocked @{target_user.username}.")
    else:
        messages.warning(request, f"Blocked @{target_user.username}. You will no longer exchange messages or see their listings.")

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('accounts:public_profile', username=target_user.username)


@verified_landlord_required
def landlord_verification_view(request):
    if request.method == 'POST':
        form = LandlordVerificationForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            user = form.save(commit=False)
            if user.landlord_status != User.LandlordStatus.APPROVED:
                user.landlord_status = User.LandlordStatus.PENDING
            user.save()

            for admin_user in User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_staff=True)).distinct():
                Notification.objects.create(
                    recipient=admin_user,
                    title="Verified Lister ID Submitted",
                    message=f"{user.display_name} uploaded verification credentials ({user.government_id_type}).",
                    link="/dashboard/admin/"
                )

            messages.success(request, "Verification documents submitted! An administrator will review your Verified Lister badge shortly.")
            return redirect('accounts:landlord_verification')
    else:
        form = LandlordVerificationForm(instance=request.user)
    return render(request, 'accounts/landlord_verification.html', {'form': form})
