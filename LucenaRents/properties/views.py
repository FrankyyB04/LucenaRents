import json
from urllib.parse import quote
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import active_user_required, renter_required, verified_landlord_required
from accounts.models import LUCENA_BARANGAYS
from interactions.forms import ContactMessageForm, ReviewForm, ViewingRequestForm
from interactions.models import Conversation, Notification, RentalRecord, Review, ViewingRequest
from .forms import PropertyForm
from .models import HiddenListing, Property, PropertyImage, RecentlyViewed, SavedProperty


# Geographic bounds & barangay coordinates strictly within Lucena City, Quezon
LUCENA_MAP_BOUNDS = {
    'south': 13.8850,
    'west': 121.5550,
    'north': 13.9950,
    'east': 121.6750,
}

LUCENA_BARANGAY_COORDS = {
    'Poblacion (Barangay 1-11)': (13.9373, 121.6174),
    'Ibabang Dupay': (13.9395, 121.6295),
    'Ilayang Dupay': (13.9490, 121.6260),
    'Gulang-Gulang': (13.9545, 121.6155),
    'Cotta': (13.9185, 121.6195),
    'Bocohan': (13.9465, 121.5960),
    'Isabang': (13.9440, 121.5790),
    'Domoit': (13.9660, 121.5920),
    'Dalahican': (13.9030, 121.6245),
    'Mayao Crossing': (13.9485, 121.6460),
    'Mayao Silangan': (13.9510, 121.6580),
    'Mayao Kanluran': (13.9410, 121.6420),
    'Mayao Castillo': (13.9270, 121.6465),
    'Mayao Parada': (13.9340, 121.6540),
    'Ibabang Iyam': (13.9335, 121.6065),
    'Ilayang Iyam': (13.9445, 121.6060),
    'Market View': (13.9325, 121.6225),
    'Ransohan': (13.9140, 121.6030),
    'Salinas': (13.9045, 121.6085),
    'Talao-Talao': (13.9065, 121.6375),
    'Barra': (13.9010, 121.6165),
    'Ibabang Talim': (13.9220, 121.6315),
    'Ilayang Talim': (13.9285, 121.6335),
}


def _is_within_lucena(lat, lng):
    return (
        LUCENA_MAP_BOUNDS['south'] <= lat <= LUCENA_MAP_BOUNDS['north']
        and LUCENA_MAP_BOUNDS['west'] <= lng <= LUCENA_MAP_BOUNDS['east']
    )


def _resolve_lucena_location(prop):
    if prop.latitude is not None and prop.longitude is not None:
        lat = float(prop.latitude)
        lng = float(prop.longitude)
        if _is_within_lucena(lat, lng):
            label = f"Brgy. {prop.barangay}"
            return round(lat, 6), round(lng, 6), label

    coords = LUCENA_BARANGAY_COORDS.get(prop.barangay)
    if coords:
        return coords[0], coords[1], f"Brgy. {prop.barangay}"
    return None


def landing_view(request):
    qs = Property.objects.filter(
        is_published=True, is_archived=False, landlord__is_account_suspended=False
    ).exclude(availability_status=Property.AvailabilityStatus.OCCUPIED)
    saved_ids = set()
    if request.user.is_authenticated:
        blocked_ids = request.user.blocked_user_ids()
        if blocked_ids:
            qs = qs.exclude(landlord_id__in=blocked_ids)
        hidden_ids = set(HiddenListing.objects.filter(user=request.user).values_list('property_id', flat=True))
        if hidden_ids:
            qs = qs.exclude(id__in=hidden_ids)
        if request.user.is_renter_role:
            saved_ids = set(SavedProperty.objects.filter(user=request.user).values_list('property_id', flat=True))

    featured_properties = qs.select_related('landlord').prefetch_related('images', 'reviews')[:6]

    available_qs = (
        qs.filter(availability_status=Property.AvailabilityStatus.AVAILABLE)
        .select_related('landlord')
        .prefetch_related('images', 'reviews')
    )
    grouped_locations = {}
    total_available_spaces = 0
    placeholder_url = static('images/placeholder-1.jpg')

    for prop in available_qs:
        resolved = _resolve_lucena_location(prop)
        if not resolved:
            continue
        lat, lng, location_label = resolved
        key = (round(lat, 4), round(lng, 4))
        total_available_spaces += 1

        if key not in grouped_locations:
            timeline_url = reverse('properties:timeline')
            filter_url = f"{timeline_url}?barangay={quote(prop.barangay)}&status=AVAILABLE"
            grouped_locations[key] = {
                'id': f"lucena-loc-{len(grouped_locations) + 1}",
                'lat': lat,
                'lng': lng,
                'location_name': location_label,
                'barangay': prop.barangay,
                'filter_url': filter_url,
                'properties': [],
            }

        primary_img = prop.primary_image
        image_url = primary_img.image.url if primary_img else placeholder_url

        grouped_locations[key]['properties'].append({
            'id': prop.pk,
            'title': prop.title,
            'property_type': prop.get_property_type_display(),
            'barangay': prop.barangay,
            'street_address': prop.street_address,
            'landmark': prop.landmark or '',
            'monthly_rent': f"{prop.monthly_rent:,.0f}",
            'bedrooms': prop.bedrooms,
            'bathrooms': prop.bathrooms,
            'floor_area_sqm': prop.floor_area_sqm,
            'landlord_name': prop.landlord.display_name,
            'landlord_url': reverse('accounts:public_profile', kwargs={'username': prop.landlord.username}),
            'landlord_verified': prop.landlord.is_verified_lister,
            'average_rating': str(prop.average_rating) if prop.average_rating else 'New',
            'image_url': image_url,
            'fallback_image_url': placeholder_url,
            'detail_url': prop.get_absolute_url(),
        })

    map_locations = []
    for loc in grouped_locations.values():
        loc['count'] = len(loc['properties'])
        map_locations.append(loc)

    return render(request, 'properties/landing.html', {
        'featured_properties': featured_properties,
        'saved_ids': saved_ids,
        'total_listings': qs.count(),
        'map_locations': map_locations,
        'total_available_spaces': total_available_spaces,
    })


def timeline_view(request):
    show_hidden = request.GET.get('show_hidden', '').strip() == '1'

    qs = (
        Property.objects.filter(is_published=True, landlord__is_account_suspended=False)
        .select_related('landlord')
        .prefetch_related('images', 'reviews')
    )

    saved_ids = set()
    hidden_ids = set()
    hidden_or_archived_count = 0

    if request.user.is_authenticated:
        blocked_ids = request.user.blocked_user_ids()
        if blocked_ids:
            qs = qs.exclude(landlord_id__in=blocked_ids)
        if request.user.is_renter_role:
            saved_ids = set(SavedProperty.objects.filter(user=request.user).values_list('property_id', flat=True))
        hidden_ids = set(HiddenListing.objects.filter(user=request.user).values_list('property_id', flat=True))

        archived_mine_ids = set(
            Property.objects.filter(landlord=request.user, is_archived=True).values_list('id', flat=True)
        )
        hidden_or_archived_count = len(hidden_ids | archived_mine_ids)

        if show_hidden:
            qs = qs.filter(Q(id__in=hidden_ids) | Q(landlord=request.user, is_archived=True))
        else:
            qs = qs.filter(is_archived=False).exclude(availability_status=Property.AvailabilityStatus.OCCUPIED)
            if hidden_ids:
                qs = qs.exclude(id__in=hidden_ids)
    else:
        qs = qs.filter(is_archived=False).exclude(availability_status=Property.AvailabilityStatus.OCCUPIED)

    q = request.GET.get('q', '').strip()
    barangay = request.GET.get('barangay', '').strip()
    prop_type = request.GET.get('type', '').strip()
    status = request.GET.get('status', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    bedrooms = request.GET.get('bedrooms', '').strip()
    sort = request.GET.get('sort', 'newest').strip()

    if q:
        qs = qs.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(barangay__icontains=q)
            | Q(landmark__icontains=q)
            | Q(street_address__icontains=q)
        )
    if barangay:
        qs = qs.filter(barangay=barangay)
    if prop_type:
        qs = qs.filter(property_type=prop_type)
    if status:
        qs = qs.filter(availability_status=status)
    if min_price.isdigit():
        qs = qs.filter(monthly_rent__gte=int(min_price))
    if max_price.isdigit():
        qs = qs.filter(monthly_rent__lte=int(max_price))
    if bedrooms.isdigit():
        qs = qs.filter(bedrooms__gte=int(bedrooms))

    if sort == 'price_asc':
        qs = qs.order_by('monthly_rent', '-created_at')
    elif sort == 'price_desc':
        qs = qs.order_by('-monthly_rent', '-created_at')
    elif sort == 'popular':
        qs = qs.order_by('-views_count', '-created_at')
    else:
        qs = qs.order_by('-created_at')

    paginator = Paginator(qs, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'properties/timeline.html', {
        'page_obj': page_obj,
        'saved_ids': saved_ids,
        'hidden_ids': hidden_ids,
        'hidden_or_archived_count': hidden_or_archived_count,
        'show_hidden': show_hidden,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
        'statuses': Property.AvailabilityStatus.choices,
        'filters': {
            'q': q,
            'barangay': barangay,
            'type': prop_type,
            'status': status,
            'min_price': min_price,
            'max_price': max_price,
            'bedrooms': bedrooms,
            'sort': sort,
        },
        'result_count': paginator.count,
    })


def property_detail_view(request, pk):
    base_qs = Property.objects.select_related('landlord').prefetch_related('images', 'reviews__reviewer')
    if request.user.is_authenticated and request.user.is_admin_role:
        prop = get_object_or_404(base_qs, pk=pk)
    elif request.user.is_authenticated:
        prop = get_object_or_404(
            base_qs.filter(Q(is_published=True, landlord__is_account_suspended=False) | Q(landlord=request.user)),
            pk=pk,
        )
    else:
        prop = get_object_or_404(base_qs, pk=pk, is_published=True, landlord__is_account_suspended=False)

    if prop.is_published and not prop.landlord.is_account_suspended:
        Property.objects.filter(pk=prop.pk).update(views_count=prop.views_count + 1)

    is_saved = False
    is_hidden = False
    is_blocked_with_landlord = False
    is_blocked_by_me = False
    user_review = None
    has_started_chat = False
    can_request_viewing = False
    active_viewing = None
    user_conversation = None
    active_rental = None

    if request.user.is_authenticated:
        if request.user.is_renter_role:
            is_saved = SavedProperty.objects.filter(user=request.user, property=prop).exists()
            RecentlyViewed.objects.update_or_create(user=request.user, property=prop)
            stale_ids = list(
                RecentlyViewed.objects.filter(user=request.user).values_list('id', flat=True)[20:]
            )
            if stale_ids:
                RecentlyViewed.objects.filter(id__in=stale_ids).delete()
        is_hidden = HiddenListing.objects.filter(user=request.user, property=prop).exists()
        is_blocked_with_landlord = request.user.is_blocked_with(prop.landlord)
        is_blocked_by_me = request.user.has_blocked(prop.landlord)
        user_review = Review.objects.filter(property=prop, reviewer=request.user).first()

        if request.user != prop.landlord and not is_blocked_with_landlord:
            user_conversation = Conversation.objects.filter(property=prop, renter=request.user).first()
            if user_conversation:
                has_started_chat = True
                can_request_viewing = user_conversation.messages.filter(sender=prop.landlord).exists()
            
            active_rental = RentalRecord.objects.filter(
                property=prop,
                renter=request.user,
                status=RentalRecord.Status.CURRENT,
            ).first()
                
            active_viewing = (
                ViewingRequest.objects.filter(
                    property=prop,
                    renter=request.user,
                    status__in=[ViewingRequest.Status.PENDING, ViewingRequest.Status.APPROVED],
                )
                .order_by('-created_at')
                .first()
            )

    approved_slots = list(
        ViewingRequest.objects.filter(
            property=prop,
            status=ViewingRequest.Status.APPROVED,
            preferred_date__gte=timezone.localdate(),
        )
        .order_by('preferred_date', 'preferred_time')
        .values('preferred_date', 'preferred_time')
    )

    viewing_form = ViewingRequestForm()
    review_form = ReviewForm(instance=user_review)
    resolved = _resolve_lucena_location(prop) or (13.9373, 121.6174, f"Brgy. {prop.barangay}")

    return render(request, 'properties/detail.html', {
        'property': prop,
        'map_lat': resolved[0],
        'map_lng': resolved[1],
        'is_saved': is_saved,
        'is_hidden': is_hidden,
        'is_blocked_with_landlord': is_blocked_with_landlord,
        'is_blocked_by_me': is_blocked_by_me,
        'has_started_chat': has_started_chat,
        'can_request_viewing': can_request_viewing,
        'active_viewing': active_viewing,
        'user_conversation': user_conversation,
        'active_rental': active_rental,
        'approved_slots': approved_slots,
        'viewing_form': viewing_form,
        'review_form': review_form,
        'user_review': user_review,
        'reviews': prop.reviews.select_related('reviewer').all(),
    })


@verified_landlord_required
def property_create_view(request):
    barangay_coords_json = json.dumps({k: list(v) for k, v in LUCENA_BARANGAY_COORDS.items()})
    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES)
        if form.is_valid():
            prop = form.save(commit=False)
            prop.landlord = request.user
            if not prop.contact_phone:
                prop.contact_phone = request.user.phone_number
            if prop.latitude is None or prop.longitude is None:
                fallback_coords = LUCENA_BARANGAY_COORDS.get(prop.barangay)
                if fallback_coords:
                    prop.latitude, prop.longitude = fallback_coords

            is_verified_publisher = request.user.can_publish_listings
            prop.is_published = is_verified_publisher
            prop.save()

            photos = form.cleaned_data.get('photos') or []
            for idx, img_file in enumerate(photos):
                PropertyImage.objects.create(
                    property=prop,
                    image=img_file,
                    is_primary=(idx == 0),
                    order=idx,
                )

            if is_verified_publisher:
                messages.success(request, f"Your property '{prop.title}' is now live on the LucenaRents timeline and map!")
                return redirect('properties:detail', pk=prop.pk)

            messages.warning(
                request,
                f"'{prop.title}' was saved as a draft. Complete your Landlord ID Verification so an administrator can approve your account and publish your listings."
            )
            return redirect('accounts:landlord_verification')
    else:
        default_brgy = request.user.barangay
        init_lat, init_lng = LUCENA_BARANGAY_COORDS.get(default_brgy, (13.9373, 121.6174))
        form = PropertyForm(initial={
            'barangay': default_brgy,
            'contact_phone': request.user.phone_number,
            'latitude': init_lat,
            'longitude': init_lng,
        })

    return render(request, 'properties/form.html', {
        'form': form,
        'is_edit': False,
        'barangay_coords_json': barangay_coords_json,
    })


@verified_landlord_required
def property_edit_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.landlord != request.user:
        messages.error(request, "Only the property owner can edit this listing.")
        return redirect('properties:detail', pk=prop.pk)

    barangay_coords_json = json.dumps({k: list(v) for k, v in LUCENA_BARANGAY_COORDS.items()})
    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES, instance=prop)
        if form.is_valid():
            updated_prop = form.save(commit=False)
            if updated_prop.latitude is None or updated_prop.longitude is None:
                fallback_coords = LUCENA_BARANGAY_COORDS.get(updated_prop.barangay)
                if fallback_coords:
                    updated_prop.latitude, updated_prop.longitude = fallback_coords
            updated_prop.save()
            photos = form.cleaned_data.get('photos') or []
            existing_count = updated_prop.images.count()
            for idx, img_file in enumerate(photos):
                PropertyImage.objects.create(
                    property=updated_prop,
                    image=img_file,
                    is_primary=(existing_count == 0 and idx == 0),
                    order=existing_count + idx,
                )
            messages.success(request, "Property listing updated successfully.")
            return redirect('properties:detail', pk=updated_prop.pk)
    else:
        initial = {}
        if prop.latitude is None or prop.longitude is None:
            init_lat, init_lng = LUCENA_BARANGAY_COORDS.get(prop.barangay, (13.9373, 121.6174))
            initial = {'latitude': init_lat, 'longitude': init_lng}
        form = PropertyForm(instance=prop, initial=initial)

    return render(request, 'properties/form.html', {
        'form': form,
        'property': prop,
        'is_edit': True,
        'barangay_coords_json': barangay_coords_json,
    })


@verified_landlord_required
@require_POST
def property_delete_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.landlord != request.user:
        messages.error(request, "Unauthorized action.")
        return redirect('properties:detail', pk=prop.pk)

    title = prop.title
    conv_links = [f"/dashboard/messages/{cid}/" for cid in prop.conversations.values_list('id', flat=True)]
    stale_links = conv_links + [prop.get_absolute_url()]
    Notification.objects.filter(link__in=stale_links).delete()

    prop.delete()
    messages.info(request, f"Listing '{title}' has been permanently deleted.")
    return redirect('interactions:landlord_dashboard')


@verified_landlord_required
@require_POST
def toggle_archive_property_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.landlord != request.user:
        messages.error(request, "Unauthorized action.")
        return redirect('properties:detail', pk=prop.pk)
    prop.is_archived = not prop.is_archived
    prop.save(update_fields=['is_archived', 'updated_at'])
    if prop.is_archived:
        messages.info(request, f"Archived '{prop.title}'. It is hidden from the public timeline until restored.")
    else:
        messages.success(request, f"Restored '{prop.title}' to the active timeline.")
    return redirect(request.META.get('HTTP_REFERER', 'interactions:landlord_dashboard'))


@verified_landlord_required
@require_POST
def property_status_update_view(request, pk):
    prop = get_object_or_404(Property, pk=pk)
    if prop.landlord != request.user:
        messages.error(request, "Unauthorized action.")
        return redirect('properties:detail', pk=prop.pk)
    new_status = request.POST.get('availability_status')
    if new_status in dict(Property.AvailabilityStatus.choices):
        prop.availability_status = new_status
        prop.save(update_fields=['availability_status', 'updated_at'])
        messages.success(request, f"Status updated to {prop.get_availability_status_display()}.")
    return redirect('interactions:landlord_dashboard')


@verified_landlord_required
@require_POST
def property_image_delete_view(request, image_id):
    img = get_object_or_404(PropertyImage, pk=image_id)
    prop = img.property
    if prop.landlord != request.user:
        messages.error(request, "Unauthorized action.")
        return redirect('properties:detail', pk=prop.pk)
    was_primary = img.is_primary
    img.delete()
    if was_primary:
        next_img = prop.images.first()
        if next_img:
            next_img.is_primary = True
            next_img.save(update_fields=['is_primary'])
    messages.info(request, "Photo removed from listing.")
    return redirect('properties:edit', pk=prop.pk)


@renter_required
@require_POST
def toggle_save_view(request, pk):
    prop = get_object_or_404(Property, pk=pk, is_published=True, landlord__is_account_suspended=False)
    saved_obj, created = SavedProperty.objects.get_or_create(user=request.user, property=prop)
    if not created:
        saved_obj.delete()
        saved = False
    else:
        saved = True

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'saved': saved, 'property_id': prop.pk})

    if saved:
        messages.success(request, "Saved to your favorites!")
    else:
        messages.info(request, "Removed from saved properties.")
    return redirect(request.META.get('HTTP_REFERER', prop.get_absolute_url()))


@active_user_required
@require_POST
def toggle_hide_listing_view(request, pk):
    prop = get_object_or_404(Property, pk=pk, is_published=True, landlord__is_account_suspended=False)
    if prop.landlord == request.user:
        prop.is_archived = not prop.is_archived
        prop.save(update_fields=['is_archived', 'updated_at'])
        hidden = prop.is_archived
    else:
        hidden_obj, created = HiddenListing.objects.get_or_create(user=request.user, property=prop)
        if not created:
            hidden_obj.delete()
            hidden = False
        else:
            hidden = True

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'hidden': hidden, 'property_id': prop.pk})

    if hidden:
        messages.info(request, f"Hidden '{prop.title}' from your timeline. Use 'Show hidden' on the timeline anytime to restore it.")
    else:
        messages.success(request, f"Restored '{prop.title}' to your timeline.")
    return redirect(request.META.get('HTTP_REFERER', 'properties:timeline'))


@renter_required
def saved_homes_view(request):
    saved_entries = (
        SavedProperty.objects.filter(user=request.user, property__is_published=True, property__landlord__is_account_suspended=False)
        .select_related('property__landlord')
        .prefetch_related('property__images', 'property__reviews')
    )
    saved_ids = {entry.property_id for entry in saved_entries}
    hidden_ids = set(HiddenListing.objects.filter(user=request.user).values_list('property_id', flat=True))
    return render(request, 'properties/saved.html', {
        'saved_entries': saved_entries,
        'saved_ids': saved_ids,
        'hidden_ids': hidden_ids,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@renter_required
def recently_viewed_view(request):
    viewed_entries = (
        RecentlyViewed.objects.filter(user=request.user, property__is_published=True, property__landlord__is_account_suspended=False)
        .select_related('property__landlord')
        .prefetch_related('property__images', 'property__reviews')
    )
    saved_ids = set(SavedProperty.objects.filter(user=request.user).values_list('property_id', flat=True))
    hidden_ids = set(HiddenListing.objects.filter(user=request.user).values_list('property_id', flat=True))
    return render(request, 'properties/recently_viewed.html', {
        'viewed_entries': viewed_entries,
        'saved_ids': saved_ids,
        'hidden_ids': hidden_ids,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


def about_view(request):
    return render(request, 'properties/about.html')


def contact_view(request):
    if request.method == 'POST':
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            msg_obj = form.save(commit=False)
            if request.user.is_authenticated:
                msg_obj.sender = request.user
            msg_obj.save()
            messages.success(request, "Thank you! Your message has been sent to the LucenaRents support team.")
            return redirect('properties:contact')
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {'full_name': request.user.display_name, 'email': request.user.email}
        form = ContactMessageForm(initial=initial)

    return render(request, 'properties/contact.html', {'form': form})
