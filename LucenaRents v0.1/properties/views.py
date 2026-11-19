from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import active_user_required, verified_landlord_required
from accounts.models import LUCENA_BARANGAYS, User
from interactions.forms import ContactMessageForm, InquiryStartForm, PropertyReportForm, ViewingRequestForm
from interactions.models import Notification
from .forms import PropertyListingForm, PropertyReviewForm
from .models import Property, PropertyImage, PropertyReview, RecentlyViewed, SavedProperty


def _get_saved_ids(user):
    if user.is_authenticated:
        return set(SavedProperty.objects.filter(user=user).values_list('property_id', flat=True))
    return set()


def landing_view(request):
    featured_properties = (
        Property.objects.filter(is_approved=True, availability_status=Property.AvailabilityStatus.AVAILABLE)
        .select_related('owner')
        .prefetch_related('images')
        .annotate(avg_rating=Avg('reviews__rating'), total_reviews=Count('reviews'))[:6]
    )
    stats = {
        'available_count': Property.objects.filter(is_approved=True, availability_status='AVAILABLE').count(),
        'verified_landlords': User.objects.filter(landlord_status='APPROVED', is_account_suspended=False).count(),
        'barangays_covered': Property.objects.filter(is_approved=True).values('barangay').distinct().count(),
    }
    popular_barangays = ['Ibabang Dupay', 'Gulang-Gulang', 'Cotta', 'Bocohan', 'Isabang', 'Market View', 'Ilayang Iyam', 'Mayao Crossing']
    return render(request, 'properties/landing.html', {
        'featured_properties': featured_properties,
        'stats': stats,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
        'popular_barangays': popular_barangays,
        'saved_ids': _get_saved_ids(request.user),
    })


def timeline_view(request):
    qs = (
        Property.objects.filter(is_approved=True, owner__is_account_suspended=False)
        .exclude(availability_status=Property.AvailabilityStatus.OCCUPIED)
        .select_related('owner')
        .prefetch_related('images')
        .annotate(avg_rating=Avg('reviews__rating'), total_reviews=Count('reviews'))
    )

    keyword = request.GET.get('q', '').strip()
    barangay = request.GET.get('barangay', '').strip()
    prop_type = request.GET.get('type', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    bedrooms = request.GET.get('bedrooms', '').strip()
    status_filter = request.GET.get('status', '').strip()
    sort_by = request.GET.get('sort', 'newest').strip()

    if keyword:
        qs = qs.filter(
            Q(title__icontains=keyword) | Q(barangay__icontains=keyword) | Q(street_address__icontains=keyword)
            | Q(landmarks__icontains=keyword) | Q(description__icontains=keyword) | Q(amenities__icontains=keyword)
        )
    if barangay:
        qs = qs.filter(barangay=barangay)
    if prop_type:
        qs = qs.filter(property_type=prop_type)
    if min_price:
        try:
            qs = qs.filter(monthly_rent__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            qs = qs.filter(monthly_rent__lte=float(max_price))
        except ValueError:
            pass
    if bedrooms:
        try:
            qs = qs.filter(bedrooms__gte=int(bedrooms))
        except ValueError:
            pass
    if status_filter in ('AVAILABLE', 'RESERVED'):
        qs = qs.filter(availability_status=status_filter)

    if sort_by == 'price_asc':
        qs = qs.order_by('monthly_rent', '-created_at')
    elif sort_by == 'price_desc':
        qs = qs.order_by('-monthly_rent', '-created_at')
    elif sort_by == 'rating':
        qs = qs.order_by('-avg_rating', '-created_at')
    else:
        qs = qs.order_by('-created_at')

    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'properties/timeline.html', {
        'page_obj': page_obj,
        'total_results': paginator.count,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
        'saved_ids': _get_saved_ids(request.user),
        'filters': {
            'q': keyword, 'barangay': barangay, 'type': prop_type,
            'min_price': min_price, 'max_price': max_price, 'bedrooms': bedrooms,
            'status': status_filter, 'sort': sort_by,
        }
    })


def property_detail_view(request, pk):
    prop = get_object_or_404(Property.objects.select_related('owner').prefetch_related('images', 'reviews__reviewer'), pk=pk)
    Property.objects.filter(pk=prop.pk).update(views_count=prop.views_count + 1)

    if request.user.is_authenticated:
        RecentlyViewed.objects.update_or_create(user=request.user, property=prop)
    else:
        recent = request.session.get('recently_viewed', [])
        if prop.pk in recent:
            recent.remove(prop.pk)
        recent.insert(0, prop.pk)
        request.session['recently_viewed'] = recent[:12]

    is_saved = False
    user_review = None
    if request.user.is_authenticated:
        is_saved = SavedProperty.objects.filter(user=request.user, property=prop).exists()
        user_review = PropertyReview.objects.filter(property=prop, reviewer=request.user).first()

    return render(request, 'properties/property_detail.html', {
        'property': prop,
        'images': prop.ordered_images,
        'reviews': prop.reviews.all(),
        'is_saved': is_saved,
        'user_review': user_review,
        'review_form': PropertyReviewForm(),
        'inquiry_form': InquiryStartForm(),
        'viewing_form': ViewingRequestForm(),
        'report_form': PropertyReportForm(),
        'saved_ids': _get_saved_ids(request.user),
    })


@verified_landlord_required
def property_create_view(request):
    if request.method == 'POST':
        form = PropertyListingForm(request.POST, request.FILES)
        if form.is_valid():
            prop = form.save(commit=False)
            prop.owner = request.user
            prop.is_approved = True
            prop.save()
            for idx, photo_file in enumerate(form.cleaned_data.get('photos') or []):
                PropertyImage.objects.create(property=prop, image=photo_file, is_primary=(idx == 0), display_order=idx)
            messages.success(request, f"Your rental listing '{prop.title}' is now published on LucenaRents!")
            return redirect('properties:detail', pk=prop.pk)
    else:
        form = PropertyListingForm(initial={'barangay': request.user.barangay, 'contact_number': request.user.phone_number})
    return render(request, 'properties/property_form.html', {'form': form, 'is_edit': False})


@active_user_required
def property_edit_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You do not have permission to edit this property listing.")

    if request.method == 'POST':
        form = PropertyListingForm(request.POST, request.FILES, instance=prop)
        if form.is_valid():
            prop = form.save()
            new_photos = form.cleaned_data.get('photos') or []
            current_max = prop.images.count()
            has_primary = prop.images.filter(is_primary=True).exists()
            for idx, photo_file in enumerate(new_photos):
                PropertyImage.objects.create(property=prop, image=photo_file, is_primary=(not has_primary and idx == 0), display_order=current_max + idx)
            messages.success(request, "Property listing updated successfully.")
            return redirect('properties:detail', pk=prop.pk)
    else:
        form = PropertyListingForm(instance=prop)
    return render(request, 'properties/property_form.html', {'form': form, 'property': prop, 'existing_images': prop.ordered_images, 'is_edit': True})


@active_user_required
@require_POST
def property_delete_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized.")
    title = prop.title
    prop.delete()
    messages.success(request, f"Listing '{title}' and all its stored photos have been removed.")
    return redirect('interactions:landlord_dashboard')


@active_user_required
@require_POST
def property_delete_image_view(request, image_id):
    img = get_object_or_404(PropertyImage, pk=image_id)
    prop = img.property
    if prop.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized.")
    if prop.images.count() <= 1:
        messages.error(request, "Cannot delete the last remaining photo. Upload another photo first.")
        return redirect('properties:edit', pk=prop.pk)
    was_primary = img.is_primary
    img.delete()
    if was_primary:
        next_img = prop.images.first()
        if next_img:
            next_img.is_primary = True
            next_img.save(update_fields=['is_primary'])
    messages.success(request, "Photo removed from listing and deleted from storage.")
    return redirect('properties:edit', pk=prop.pk)


@active_user_required
@require_POST
def property_set_primary_image_view(request, image_id):
    img = get_object_or_404(PropertyImage, pk=image_id)
    prop = img.property
    if prop.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized.")
    prop.images.update(is_primary=False)
    img.is_primary = True
    img.save(update_fields=['is_primary'])
    messages.success(request, "Cover photo updated.")
    return redirect('properties:edit', pk=prop.pk)


@active_user_required
@require_POST
def property_update_status_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized.")
    new_status = request.POST.get('availability_status')
    if new_status in ('AVAILABLE', 'RESERVED', 'OCCUPIED'):
        prop.availability_status = new_status
        prop.save(update_fields=['availability_status', 'updated_at'])
        messages.success(request, f"'{prop.title}' marked as {prop.get_availability_status_display()}.")
    return redirect('interactions:landlord_dashboard')


@active_user_required
@require_POST
def toggle_save_property_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    saved_obj = SavedProperty.objects.filter(user=request.user, property=prop).first()
    if saved_obj:
        saved_obj.delete()
        saved = False
        msg = "Removed from Saved Homes."
    else:
        SavedProperty.objects.create(user=request.user, property=prop)
        saved = True
        msg = "Added to your Saved Homes!"
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'saved': saved, 'message': msg})
    messages.info(request, msg)
    return redirect(request.META.get('HTTP_REFERER', 'properties:timeline'))


@active_user_required
def saved_homes_view(request):
    saved_items = SavedProperty.objects.filter(user=request.user).select_related('property__owner').prefetch_related('property__images')
    properties = [item.property for item in saved_items]
    return render(request, 'properties/saved_homes.html', {'properties': properties, 'saved_ids': {p.id for p in properties}})


@active_user_required
def recently_viewed_view(request):
    recent_items = RecentlyViewed.objects.filter(user=request.user).select_related('property__owner').prefetch_related('property__images')[:15]
    properties = [item.property for item in recent_items]
    return render(request, 'properties/recently_viewed.html', {'properties': properties, 'saved_ids': _get_saved_ids(request.user)})


@active_user_required
@require_POST
def submit_review_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.owner == request.user:
        messages.error(request, "You cannot leave a review on your own property.")
        return redirect('properties:detail', pk=prop.pk)
    form = PropertyReviewForm(request.POST)
    if form.is_valid():
        PropertyReview.objects.update_or_create(
            property=prop, reviewer=request.user,
            defaults={'rating': form.cleaned_data['rating'], 'comment': form.cleaned_data['comment']}
        )
        Notification.objects.create(
            recipient=prop.owner,
            title="New Property Review Received",
            message=f"{request.user.display_name} left a {form.cleaned_data['rating']}-star review on '{prop.title}'.",
            link=f"/property/{prop.pk}/"
        )
        messages.success(request, "Thank you! Your review has been published.")
    else:
        for err in form.errors.values():
            messages.error(request, err[0])
    return redirect('properties:detail', pk=prop.pk)


def about_view(request):
    return render(request, 'properties/about.html')


def contact_view(request):
    if request.method == 'POST':
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            contact_msg = form.save(commit=False)
            if request.user.is_authenticated:
                contact_msg.sender = request.user
            contact_msg.save()
            for admin_user in User.objects.filter(is_staff=True):
                Notification.objects.create(
                    recipient=admin_user,
                    title="New Contact Us Support Message",
                    message=f"From {contact_msg.name}: {contact_msg.subject}",
                    link="/dashboard/admin/"
                )
            messages.success(request, "Your message has been sent to the LucenaRents team!")
            return redirect('properties:contact')
    else:
        initial = {'name': request.user.display_name, 'email': request.user.email} if request.user.is_authenticated else {}
        form = ContactMessageForm(initial=initial)
    return render(request, 'properties/contact.html', {'form': form})
