from django.contrib import messages
from django.db.models import Count, Q, Sum, Value
from django.db.models.functions import Coalesce, Concat, Lower, NullIf, Trim
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.decorators import active_user_required, admin_staff_required, renter_required, verified_landlord_required
from accounts.models import User, LUCENA_BARANGAYS
from properties.models import Property, RecentlyViewed, SavedProperty
from .forms import MessageForm, PropertyReportForm, ReviewForm, UserReviewForm, ViewingRequestForm
from .models import (
    ContactMessage, Conversation, Message, Notification,
    PropertyReport, RentalRecord, Review, UserReview, ViewingRequest
)


@renter_required
def renter_dashboard_view(request):
    current_rentals = (
        RentalRecord.objects.filter(renter=request.user, status=RentalRecord.Status.CURRENT)
        .select_related('property', 'landlord')
        .prefetch_related('property__images')
    )
    past_rentals = (
        RentalRecord.objects.filter(renter=request.user)
        .exclude(status=RentalRecord.Status.CURRENT)
        .select_related('property', 'landlord')
        .prefetch_related('property__images')
    )
    saved_props = SavedProperty.objects.filter(user=request.user).select_related('property').prefetch_related('property__images')[:6]
    recent_props = RecentlyViewed.objects.filter(user=request.user).select_related('property').prefetch_related('property__images')[:6]
    viewings = ViewingRequest.objects.filter(renter=request.user).select_related('property', 'property__landlord')
    conversations = Conversation.objects.filter(renter=request.user).select_related('property', 'landlord')

    return render(request, 'interactions/renter_dashboard.html', {
        'current_rentals': current_rentals,
        'past_rentals': past_rentals,
        'saved_props': saved_props,
        'recent_props': recent_props,
        'viewings': viewings,
        'conversations': conversations,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@verified_landlord_required
def landlord_dashboard_view(request):
    my_properties = (
        Property.objects.filter(landlord=request.user)
        .prefetch_related('images', 'reviews', 'saved_by', 'conversations')
        .annotate(
            saves_count=Count('saved_by', distinct=True),
            inquiries_count=Count('conversations', distinct=True),
        )
    )
    incoming_viewings = ViewingRequest.objects.filter(property__landlord=request.user).select_related('property', 'renter')
    conversations = Conversation.objects.filter(landlord=request.user).select_related('property', 'renter')
    managed_rentals = RentalRecord.objects.filter(landlord=request.user).select_related('property', 'renter')

    active_tab = request.GET.get('tab', 'listings').strip()
    if active_tab not in ('listings', 'leases', 'viewings'):
        active_tab = 'listings'

    status_filter = request.GET.get('listing_status', '').strip()
    filtered_properties = my_properties
    if status_filter == 'ARCHIVED':
        filtered_properties = my_properties.filter(is_archived=True)
    elif status_filter in ('AVAILABLE', 'RESERVED', 'OCCUPIED'):
        filtered_properties = my_properties.filter(availability_status=status_filter, is_archived=False)

    total_views = sum(p.views_count for p in my_properties)
    total_saves = sum(p.saves_count for p in my_properties)
    total_inquiries = conversations.count()
    deals_closed = conversations.filter(deal_stage=Conversation.DealStage.DEAL_MADE).count() + managed_rentals.count()
    conversion_rate = round((deals_closed / total_inquiries) * 100, 1) if total_inquiries else 0.0
    max_views = max([p.views_count for p in my_properties] + [1])

    property_analytics = []
    for p in my_properties:
        property_analytics.append({
            'property': p,
            'views': p.views_count,
            'saves': p.saves_count,
            'inquiries': p.inquiries_count,
            'rating': p.average_rating,
            'bar_pct': max(6, int((p.views_count / max_views) * 100)) if p.views_count else 4,
        })

    stats = {
        'total': my_properties.count(),
        'available': my_properties.filter(availability_status='AVAILABLE', is_archived=False).count(),
        'reserved': my_properties.filter(availability_status='RESERVED', is_archived=False).count(),
        'occupied': my_properties.filter(availability_status='OCCUPIED', is_archived=False).count(),
        'archived': my_properties.filter(is_archived=True).count(),
        'pending_viewings': incoming_viewings.filter(status='PENDING').count(),
        'active_leases': managed_rentals.filter(status=RentalRecord.Status.CURRENT).count(),
        'total_views': total_views,
        'total_saves': total_saves,
        'total_inquiries': total_inquiries,
        'deals_closed': deals_closed,
        'conversion_rate': conversion_rate,
    }

    return render(request, 'interactions/landlord_dashboard.html', {
        'my_properties': filtered_properties,
        'property_analytics': property_analytics,
        'incoming_viewings': incoming_viewings,
        'managed_rentals': managed_rentals,
        'conversations': conversations,
        'stats': stats,
        'active_tab': active_tab,
        'status_filter': status_filter,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@verified_landlord_required
@require_POST
def end_rental_record_view(request, rental_id):
    record = get_object_or_404(RentalRecord, pk=rental_id, landlord=request.user)
    if record.status == RentalRecord.Status.CURRENT:
        record.status = RentalRecord.Status.COMPLETED
        record.end_date = timezone.localdate()
        record.move_out_requested = False
        record.save(update_fields=['status', 'end_date', 'move_out_requested'])
        record.property.availability_status = Property.AvailabilityStatus.AVAILABLE
        record.property.save(update_fields=['availability_status', 'updated_at'])
        Conversation.objects.filter(
            property=record.property,
            renter=record.renter,
            landlord=record.landlord,
            deal_stage=Conversation.DealStage.DEAL_MADE,
        ).update(deal_stage=Conversation.DealStage.CLOSED, updated_at=timezone.now())
        Notification.objects.create(
            recipient=record.renter,
            title="Lease Completed & Added to Rental History",
            message=f"Your tenancy at '{record.property.title}' has been marked completed.",
            link="/dashboard/renter/"
        )
        messages.success(request, f"Marked tenancy for {record.renter.display_name} as completed and reopened the property.")
    return redirect('/dashboard/landlord/?tab=leases')


@renter_required
@require_POST
def request_end_lease_view(request, rental_id):
    record = get_object_or_404(RentalRecord, pk=rental_id, renter=request.user)
    if record.status != RentalRecord.Status.CURRENT:
        messages.error(request, "This tenancy is no longer active.")
        return redirect(record.property.get_absolute_url())

    if record.move_out_requested:
        messages.info(request, "You have already requested to end this lease. Waiting for your landlord's confirmation.")
        return redirect(record.property.get_absolute_url())

    note = request.POST.get('move_out_note', '').strip()[:255]
    record.move_out_requested = True
    record.move_out_requested_at = timezone.now()
    record.move_out_note = note
    record.save(update_fields=['move_out_requested', 'move_out_requested_at', 'move_out_note'])

    note_suffix = f" Note: {note}" if note else ""
    Notification.objects.create(
        recipient=record.landlord,
        title="Lease End / Move-Out Requested",
        message=f"{request.user.display_name} requested to end their lease at '{record.property.title}'.{note_suffix}",
        link="/dashboard/landlord/?tab=leases"
    )
    messages.success(request, "Move-out request sent! Your landlord will confirm and reopen the property once finalized.")
    return redirect(record.property.get_absolute_url())


@admin_staff_required
def admin_dashboard_view(request):
    user_q = request.GET.get('user_q', '').strip()
    user_state = request.GET.get('user_state', '').strip()
    prop_q = request.GET.get('prop_q', '').strip()
    active_tab = request.GET.get('tab', '').strip()
    if active_tab not in ('verifications', 'reports', 'users', 'properties', 'messages'):
        if user_q or user_state:
            active_tab = 'users'
        elif prop_q:
            active_tab = 'properties'
        else:
            active_tab = 'verifications'

    pending_landlords = User.objects.filter(landlord_status=User.LandlordStatus.PENDING)
    all_users_qs = (
        User.objects.annotate(
            sort_name=Lower(
                Coalesce(
                    NullIf(Trim(Concat('first_name', Value(' '), 'last_name')), Value('')),
                    'username',
                )
            )
        )
        .order_by(Lower('barangay'), 'sort_name')
    )
    if user_q:
        all_users_qs = all_users_qs.filter(
            Q(username__icontains=user_q)
            | Q(first_name__icontains=user_q)
            | Q(last_name__icontains=user_q)
            | Q(email__icontains=user_q)
            | Q(barangay__icontains=user_q)
        )
    if user_state == 'active':
        all_users_qs = all_users_qs.filter(is_account_suspended=False)
    elif user_state == 'suspended':
        all_users_qs = all_users_qs.filter(is_account_suspended=True)
    all_users = all_users_qs[:40]
    all_properties_qs = Property.objects.select_related('landlord').order_by('-created_at')
    if prop_q:
        all_properties_qs = all_properties_qs.filter(
            Q(title__icontains=prop_q)
            | Q(barangay__icontains=prop_q)
            | Q(landlord__username__icontains=prop_q)
            | Q(landlord__first_name__icontains=prop_q)
            | Q(landlord__last_name__icontains=prop_q)
        )
    all_properties = all_properties_qs[:30]
    open_reports = PropertyReport.objects.filter(status=PropertyReport.Status.OPEN).select_related('property', 'reporter')
    contact_messages = ContactMessage.objects.filter(is_resolved=False)[:20]

    total_props = Property.objects.count()
    avail_props = Property.objects.filter(availability_status='AVAILABLE', is_archived=False).count()
    reserved_props = Property.objects.filter(availability_status='RESERVED', is_archived=False).count()
    occupied_props = Property.objects.filter(availability_status='OCCUPIED', is_archived=False).count()
    archived_props = Property.objects.filter(is_archived=True).count()

    barangay_rows = list(
        Property.objects.values('barangay')
        .annotate(count=Count('id'), total_views=Sum('views_count'))
        .order_by('-count', '-total_views')[:8]
    )
    max_b_count = max([r['count'] for r in barangay_rows] + [1])
    for r in barangay_rows:
        r['pct'] = max(8, int((r['count'] / max_b_count) * 100))

    stats = {
        'total_users': User.objects.count(),
        'verified_landlords': User.objects.filter(landlord_status=User.LandlordStatus.APPROVED).count(),
        'pending_landlords': pending_landlords.count(),
        'suspended_users': User.objects.filter(is_account_suspended=True).count(),
        'total_properties': total_props,
        'available_properties': avail_props,
        'reserved_properties': reserved_props,
        'occupied_properties': occupied_props,
        'archived_properties': archived_props,
        'avail_pct': int((avail_props / total_props) * 100) if total_props else 0,
        'reserved_pct': int((reserved_props / total_props) * 100) if total_props else 0,
        'occupied_pct': int((occupied_props / total_props) * 100) if total_props else 0,
        'archived_pct': int((archived_props / total_props) * 100) if total_props else 0,
        'open_reports': open_reports.count(),
        'unresolved_messages': contact_messages.count(),
        'total_deals': RentalRecord.objects.count(),
        'total_user_reviews': UserReview.objects.count(),
        'total_views': Property.objects.aggregate(s=Sum('views_count'))['s'] or 0,
    }

    return render(request, 'interactions/admin_dashboard.html', {
        'pending_landlords': pending_landlords,
        'all_users': all_users,
        'all_properties': all_properties,
        'open_reports': open_reports,
        'contact_messages': contact_messages,
        'barangay_rows': barangay_rows, 
        'active_tab': active_tab,
        'user_q': user_q,
        'user_state': user_state,
        'prop_q': prop_q,
        'stats': stats,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@admin_staff_required
@require_POST
def admin_approve_landlord_view(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    action = request.POST.get('action')
    if action == 'approve':
        target_user.landlord_status = User.LandlordStatus.APPROVED
        target_user.landlord_verified_at = timezone.now()
        if target_user.role == User.Role.RENTER:
            target_user.role = User.Role.LANDLORD
        target_user.save(update_fields=['landlord_status', 'landlord_verified_at', 'role'])
        published_drafts = Property.objects.filter(landlord=target_user, is_published=False, is_archived=False).update(is_published=True)
        extra_note = f" {published_drafts} queued draft listing(s) are now live." if published_drafts else ""
        Notification.objects.create(
            recipient=target_user,
            title="Verified Lister Badge Approved!",
            message=f"Congratulations! Your Verified Lister badge is now active.{extra_note}",
            link="/dashboard/landlord/"
        )
        messages.success(request, f"{target_user.display_name} now has the Verified Lister badge.{extra_note}")
    elif action == 'reject':
        target_user.landlord_status = User.LandlordStatus.NONE
        target_user.save(update_fields=['landlord_status'])
        Notification.objects.create(
            recipient=target_user,
            title="Verification Badge Update",
            message="Your ID verification could not be approved. Please re-submit a clearer government ID or barangay permit.",
            link="/accounts/landlord-verification/"
        )
        messages.info(request, f"Verification request for {target_user.display_name} declined.")
    return redirect('/dashboard/admin/?tab=verifications')


@admin_staff_required
@require_POST
def admin_toggle_suspend_user_view(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.is_superuser:
        messages.error(request, "Cannot suspend a superuser account.")
        return redirect('/dashboard/admin/?tab=users')
    target_user.is_account_suspended = not target_user.is_account_suspended
    target_user.suspension_reason = request.POST.get('reason', 'Policy violation') if target_user.is_account_suspended else ''
    target_user.save(update_fields=['is_account_suspended', 'suspension_reason'])
    if target_user.is_account_suspended:
        ViewingRequest.objects.filter(
            Q(renter=target_user) | Q(property__landlord=target_user),
            status=ViewingRequest.Status.PENDING,
        ).update(
            status=ViewingRequest.Status.DECLINED,
            landlord_note="Cancelled automatically due to account suspension.",
        )
    state_label = "suspended" if target_user.is_account_suspended else "restored"
    messages.warning(request, f"Account @{target_user.username} has been {state_label}.")
    next_url = request.POST.get('next', '').strip()
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('/dashboard/admin/?tab=users')


@admin_staff_required
@require_POST
def admin_resolve_report_view(request, report_id):
    report = get_object_or_404(PropertyReport, pk=report_id)
    decision = request.POST.get('decision')
    if decision == 'unpublish':
        report.property.is_published = False
        report.property.save(update_fields=['is_published'])
        report.status = PropertyReport.Status.RESOLVED
        report.save(update_fields=['status'])
        messages.warning(request, f"Listing '{report.property.title}' unpublished and report resolved.")
    else:
        report.status = PropertyReport.Status.DISMISSED
        report.save(update_fields=['status'])
        messages.info(request, "Report dismissed.")
    return redirect('/dashboard/admin/?tab=reports')


@admin_staff_required
@require_POST
def admin_resolve_contact_view(request, contact_id):
    msg_obj = get_object_or_404(ContactMessage, pk=contact_id)
    msg_obj.is_resolved = True
    msg_obj.save(update_fields=['is_resolved'])
    messages.success(request, f"Marked support message from {msg_obj.full_name} as resolved.")
    return redirect('/dashboard/admin/?tab=messages')


@admin_staff_required
@require_POST
def admin_toggle_property_publish_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    prop.is_published = not prop.is_published
    prop.save(update_fields=['is_published'])
    status_word = "published" if prop.is_published else "unpublished"
    Notification.objects.create(
        recipient=prop.landlord,
        title=f"Listing {status_word.title()} by Admin",
        message=f"Your property '{prop.title}' was {status_word} by a LucenaRents administrator.",
        link=prop.get_absolute_url()
    )
    messages.info(request, f"Listing '{prop.title}' is now {status_word}.")
    next_url = request.POST.get('next', '').strip()
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('/dashboard/admin/?tab=properties')


@active_user_required
def start_conversation_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id, is_published=True, landlord__is_account_suspended=False)
    if prop.landlord == request.user:
        messages.info(request, "You are the owner of this property listing.")
        return redirect('properties:detail', pk=prop.pk)
    if request.user.is_blocked_with(prop.landlord):
        messages.error(request, "Messaging is unavailable because one of you has blocked the other.")
        return redirect('properties:detail', pk=prop.pk)

    if request.method == 'POST':
        initial_text = request.POST.get('initial_message', '').strip()
        if not initial_text:
            messages.warning(request, "Please enter a short message before sending your inquiry.")
            return redirect('properties:detail', pk=prop.pk)

        conv, _ = Conversation.objects.get_or_create(
            property=prop,
            renter=request.user,
            defaults={'landlord': prop.landlord}
        )
        Message.objects.create(conversation=conv, sender=request.user, body=initial_text[:1500])
        conv.save(update_fields=['updated_at'])
        Notification.objects.create(
            recipient=prop.landlord,
            title=f"New Rental Inquiry from {request.user.display_name}",
            message=f"Regarding: {prop.title}",
            link=f"/dashboard/messages/{conv.pk}/"
        )
        messages.success(request, f"Message sent to {prop.landlord.first_name or prop.landlord.display_name}!")
        return redirect('properties:detail', pk=prop.pk)

    conv, _ = Conversation.objects.get_or_create(
        property=prop,
        renter=request.user,
        defaults={'landlord': prop.landlord}
    )
    return redirect('interactions:conversation_detail', conv_id=conv.pk)


@active_user_required
def inbox_view(request):
    conversations = (
        Conversation.objects.filter(Q(renter=request.user) | Q(landlord=request.user))
        .select_related('property', 'renter', 'landlord')
        .prefetch_related('messages')
    )
    first_conv = conversations.first()
    if first_conv:
        return redirect('interactions:conversation_detail', conv_id=first_conv.pk)
    return render(request, 'interactions/inbox.html', {'conversations': conversations})


@active_user_required
def conversation_detail_view(request, conv_id):
    conv = (
        Conversation.objects.select_related('property', 'renter', 'landlord')
        .prefetch_related('property__images')
        .filter(pk=conv_id)
        .first()
    )
    if conv is None:
        Notification.objects.filter(recipient=request.user, link=f"/dashboard/messages/{conv_id}/").delete()
        messages.info(request, "This conversation is no longer available because the property listing was removed.")
        return redirect('interactions:inbox')

    if request.user not in (conv.renter, conv.landlord) and not request.user.is_admin_role:
        messages.error(request, "You do not have access to this conversation.")
        return redirect('interactions:inbox')

    other_user = conv.landlord if request.user == conv.renter else conv.renter
    other_role_code = 'LISTER' if request.user == conv.renter else 'RENTER'
    is_blocked_by_me = request.user.has_blocked(other_user)
    is_blocked_either = request.user.is_blocked_with(other_user)

    conv.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    if request.method == 'POST':
        if other_user.is_account_suspended:
            messages.error(request, "Messaging is unavailable because this member's account is currently suspended.")
            return redirect('interactions:conversation_detail', conv_id=conv.pk)
        if is_blocked_either:
            messages.error(request, "Cannot send messages while a block is active between these accounts.")
            return redirect('interactions:conversation_detail', conv_id=conv.pk)

        form = MessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.conversation = conv
            msg.sender = request.user
            msg.save()

            if conv.deal_stage == Conversation.DealStage.INQUIRY and request.user == conv.landlord:
                conv.deal_stage = Conversation.DealStage.DISCUSSING
            conv.save(update_fields=['deal_stage', 'updated_at'])

            Notification.objects.create(
                recipient=other_user,
                title=f"New message from {request.user.display_name}",
                message=msg.body[:120],
                link=f"/dashboard/messages/{conv.pk}/"
            )
            return redirect('interactions:conversation_detail', conv_id=conv.pk)
    else:
        form = MessageForm()

    all_conversations = (
        Conversation.objects.filter(Q(renter=request.user) | Q(landlord=request.user))
        .select_related('property', 'renter', 'landlord')
        .prefetch_related('messages')
    )
    upcoming_viewing = ViewingRequest.objects.filter(
        property=conv.property,
        renter=conv.renter,
        status__in=[ViewingRequest.Status.PENDING, ViewingRequest.Status.APPROVED],
    ).order_by('-created_at').first()

    can_request_viewing = (
        request.user == conv.renter
        and not is_blocked_either
        and conv.deal_stage not in (Conversation.DealStage.DEAL_MADE, Conversation.DealStage.CLOSED)
        and conv.property.availability_status != Property.AvailabilityStatus.OCCUPIED
        and conv.messages.filter(sender=conv.landlord).exists()
    )
    active_rental = RentalRecord.objects.filter(
        property=conv.property,
        renter=conv.renter,
        status=RentalRecord.Status.CURRENT,
    ).exists()
    approved_slots = list(
        ViewingRequest.objects.filter(
            property=conv.property,
            status=ViewingRequest.Status.APPROVED,
            preferred_date__gte=timezone.localdate(),
        )
        .order_by('preferred_date', 'preferred_time')
        .values('preferred_date', 'preferred_time')
    )
    viewing_form = ViewingRequestForm()

    existing_user_review = UserReview.objects.filter(
        reviewed_user=other_user,
        reviewer=request.user,
        role_reviewed=other_role_code,
    ).first()
    user_review_form = UserReviewForm(
        instance=existing_user_review,
        initial={'role_reviewed': other_role_code}
    )

    return render(request, 'interactions/conversation_detail.html', {
        'conversation': conv,
        'all_conversations': all_conversations,
        'upcoming_viewing': upcoming_viewing,
        'viewing_form': viewing_form,
        'can_request_viewing': can_request_viewing,
        'active_rental': active_rental,
        'approved_slots': approved_slots,
        'chat_messages': conv.messages.select_related('sender').all(),
        'form': form,
        'is_blocked_by_me': is_blocked_by_me,
        'is_blocked_either': is_blocked_either,
        'user_review_form': user_review_form,
        'existing_user_review': existing_user_review,
        'other_role_code': other_role_code,
    })


@active_user_required
@require_POST
def update_deal_stage_view(request, conv_id):
    conv = get_object_or_404(Conversation, pk=conv_id)
    if request.user != conv.landlord:
        messages.error(request, "Only the property lister can update the deal status.")
        return redirect('interactions:conversation_detail', conv_id=conv.pk)
    new_stage = request.POST.get('deal_stage')
    if new_stage in dict(Conversation.DealStage.choices):
        conv.deal_stage = new_stage
        conv.save(update_fields=['deal_stage', 'updated_at'])
        if new_stage == Conversation.DealStage.DEAL_MADE:
            conv.property.availability_status = Property.AvailabilityStatus.OCCUPIED
            conv.property.save(update_fields=['availability_status', 'updated_at'])
            RentalRecord.objects.get_or_create(
                property=conv.property,
                renter=conv.renter,
                landlord=conv.landlord,
                status=RentalRecord.Status.CURRENT,
                defaults={
                    'start_date': timezone.localdate(),
                    'monthly_rent': conv.property.monthly_rent,
                    'notes': 'Confirmed via LucenaRents chat deal pipeline',
                }
            )
            Notification.objects.create(
                recipient=conv.renter,
                title="Rental Deal Confirmed!",
                message=f"'{conv.property.title}' is now listed under your Current Rentals in Renter Hub.",
                link="/dashboard/renter/"
            )
        elif new_stage == Conversation.DealStage.CLOSED:
            active_records = RentalRecord.objects.filter(
                property=conv.property,
                renter=conv.renter,
                landlord=conv.landlord,
                status=RentalRecord.Status.CURRENT,
            )
            if active_records.exists():
                active_records.update(
                    status=RentalRecord.Status.COMPLETED,
                    end_date=timezone.localdate(),
                    move_out_requested=False,
                )
                if not RentalRecord.objects.filter(property=conv.property, status=RentalRecord.Status.CURRENT).exists():
                    conv.property.availability_status = Property.AvailabilityStatus.AVAILABLE
                    conv.property.save(update_fields=['availability_status', 'updated_at'])
                Notification.objects.create(
                    recipient=conv.renter,
                    title="Lease Completed & Added to Rental History",
                    message=f"Your tenancy at '{conv.property.title}' has been marked completed.",
                    link="/dashboard/renter/"
                )
        else:
            deleted_count, _ = RentalRecord.objects.filter(
                property=conv.property,
                renter=conv.renter,
                landlord=conv.landlord,
                status=RentalRecord.Status.CURRENT,
                notes='Confirmed via LucenaRents chat deal pipeline',
            ).delete()
            if deleted_count:
                Notification.objects.filter(
                    recipient=conv.renter,
                    title="Rental Deal Confirmed!",
                    message=f"'{conv.property.title}' is now listed under your Current Rentals in Renter Hub.",
                ).delete()
                if not RentalRecord.objects.filter(property=conv.property, status=RentalRecord.Status.CURRENT).exists():
                    conv.property.availability_status = Property.AvailabilityStatus.AVAILABLE
                    conv.property.save(update_fields=['availability_status', 'updated_at'])
        messages.success(request, f"Deal status updated to '{conv.get_deal_stage_display()}'.")
    return redirect('interactions:conversation_detail', conv_id=conv.pk)


@active_user_required
@require_POST
def request_viewing_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id, is_published=True, landlord__is_account_suspended=False)
    next_url = request.POST.get('next', '').strip()
    if not (next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})):
        next_url = None

    if prop.landlord == request.user:
        messages.error(request, "You cannot book a viewing on your own property.")
        return redirect(next_url or 'properties:detail', pk=prop.pk) if not next_url else redirect(next_url)
    if request.user.is_blocked_with(prop.landlord):
        messages.error(request, "Cannot request a viewing while a block is active.")
        return redirect(next_url) if next_url else redirect('properties:detail', pk=prop.pk)

    conv = Conversation.objects.filter(property=prop, renter=request.user).first()
    if not conv or not conv.messages.filter(sender=prop.landlord).exists():
        messages.warning(
            request,
            "Please message the lister and wait for their reply before requesting a property viewing."
        )
        return redirect(next_url) if next_url else redirect('properties:detail', pk=prop.pk)

    already_active = ViewingRequest.objects.filter(
        property=prop,
        renter=request.user,
        status__in=[ViewingRequest.Status.PENDING, ViewingRequest.Status.APPROVED],
    ).exists()
    if already_active:
        messages.info(request, "You already have an active viewing request for this property.")
        return redirect(next_url) if next_url else redirect('properties:detail', pk=prop.pk)

    form = ViewingRequestForm(request.POST)
    if form.is_valid():
        vr = form.save(commit=False)

        slot_taken = ViewingRequest.objects.filter(
            property=prop,
            preferred_date=vr.preferred_date,
            preferred_time=vr.preferred_time,
            status=ViewingRequest.Status.APPROVED,
        ).exists()
        if slot_taken:
            messages.error(
                request,
                f"{vr.preferred_date.strftime('%b %d, %Y')} at {vr.preferred_time} is already booked. Please choose another schedule."
            )
            return redirect(next_url) if next_url else redirect('properties:detail', pk=prop.pk)

        vr.property = prop
        vr.renter = request.user
        vr.save()

        conv.save(update_fields=['updated_at'])

        Message.objects.create(
            conversation=conv,
            sender=request.user,
            body=f"Requested a property viewing on {vr.preferred_date.strftime('%b %d, %Y')} at {vr.preferred_time}. {vr.notes}".strip()
        )
        Notification.objects.create(
            recipient=prop.landlord,
            viewing_request=vr,
            title="New Viewing Schedule Request",
            message=f"{request.user.display_name} requested to view '{prop.title}' on {vr.preferred_date.strftime('%b %d, %Y')} at {vr.preferred_time}.",
            link=f"/dashboard/messages/{conv.pk}/"
        )
        messages.success(request, "Viewing request sent! Waiting for the lister's confirmation.")
    else:
        for err in form.errors.values():
            messages.error(request, err[0])
    return redirect(next_url) if next_url else redirect('properties:detail', pk=prop.pk)


@verified_landlord_required
@require_POST
def manage_viewing_view(request, viewing_id):
    vr = get_object_or_404(ViewingRequest, pk=viewing_id, property__landlord=request.user)
    next_url = request.POST.get('next', '').strip()
    if not (next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})):
        next_url = '/dashboard/landlord/?tab=viewings'

    decision = request.POST.get('status')
    if decision in ('APPROVED', 'DECLINED', 'COMPLETED'):
        if decision == 'APPROVED':
            conflict = ViewingRequest.objects.filter(
                property=vr.property,
                preferred_date=vr.preferred_date,
                preferred_time=vr.preferred_time,
                status=ViewingRequest.Status.APPROVED,
            ).exclude(pk=vr.pk).exists()
            if conflict:
                messages.error(
                    request,
                    f"Another viewing is already approved on {vr.preferred_date.strftime('%b %d, %Y')} at {vr.preferred_time}."
                )
                return redirect(next_url)

        vr.status = decision
        vr.landlord_note = request.POST.get('landlord_note', '')[:250]
        vr.save(update_fields=['status', 'landlord_note'])
        Notification.objects.filter(recipient=request.user, viewing_request=vr, is_read=False).update(is_read=True)

        conv = Conversation.objects.filter(property=vr.property, renter=vr.renter).first()
        if conv:
            if decision == 'APPROVED':
                conv.deal_stage = Conversation.DealStage.VIEWING_ARRANGED
                conv.save(update_fields=['deal_stage', 'updated_at'])
            Message.objects.create(
                conversation=conv,
                sender=request.user,
                body=f"Viewing request for {vr.preferred_date.strftime('%b %d, %Y')} at {vr.preferred_time} was marked {vr.get_status_display()}."
            )

        Notification.objects.create(
            recipient=vr.renter,
            title=f"Viewing Request {vr.get_status_display()}",
            message=f"Your viewing for '{vr.property.title}' on {vr.preferred_date.strftime('%b %d, %Y')} was marked {vr.get_status_display()}.",
            link=f"/dashboard/messages/{conv.pk}/" if conv else "/dashboard/renter/"
        )
        messages.success(request, f"Viewing marked as {vr.get_status_display()}.")
    return redirect(next_url)


@active_user_required
@require_POST
def submit_review_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id, is_published=True, landlord__is_account_suspended=False)
    if prop.landlord == request.user:
        messages.error(request, "You cannot review your own property.")
        return redirect('properties:detail', pk=prop.pk)
    if request.user.is_blocked_with(prop.landlord):
        messages.error(request, "Cannot submit a review while blocked.")
        return redirect('properties:detail', pk=prop.pk)

    existing = Review.objects.filter(property=prop, reviewer=request.user).first()
    form = ReviewForm(request.POST, instance=existing)
    if form.is_valid():
        rev = form.save(commit=False)
        rev.property = prop
        rev.reviewer = request.user
        rev.save()
        messages.success(request, "Thank you! Your property rating and feedback have been posted.")
    else:
        for err in form.errors.values():
            messages.error(request, err[0])
    return redirect('properties:detail', pk=prop.pk)


@active_user_required
@require_POST
def submit_user_review_view(request, username):
    target_user = get_object_or_404(User, username__iexact=username)
    if target_user == request.user:
        messages.error(request, "You cannot rate or review your own profile.")
        return redirect('accounts:public_profile', username=target_user.username)
    if target_user.is_account_suspended:
        messages.error(request, "Cannot rate a user while their account is suspended.")
        return redirect('accounts:public_profile', username=target_user.username)
    if request.user.is_blocked_with(target_user):
        messages.error(request, "Cannot rate a user while a block is active.")
        return redirect('accounts:public_profile', username=target_user.username)

    role_reviewed = request.POST.get('role_reviewed', 'LISTER')
    if role_reviewed not in ('LISTER', 'RENTER'):
        role_reviewed = 'LISTER'

    existing = UserReview.objects.filter(
        reviewed_user=target_user,
        reviewer=request.user,
        role_reviewed=role_reviewed
    ).first()
    form = UserReviewForm(request.POST, instance=existing)
    if form.is_valid():
        urev = form.save(commit=False)
        urev.reviewed_user = target_user
        urev.reviewer = request.user
        urev.role_reviewed = role_reviewed
        urev.save()
        Notification.objects.create(
            recipient=target_user,
            title=f"New {urev.get_role_reviewed_display()} Rating ({urev.rating}★)",
            message=f"{request.user.display_name} left feedback on your profile.",
            link=f"/accounts/u/{target_user.username}/"
        )
        messages.success(request, f"Your {urev.get_role_reviewed_display()} rating and comment for {target_user.display_name} have been saved!")
    else:
        for err in form.errors.values():
            messages.error(request, err[0])

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('accounts:public_profile', username=target_user.username)


@active_user_required
@require_POST
def report_property_view(request, property_id):
    if request.user.is_admin_role:
        messages.info(request, "Administrators moderate listings directly instead of submitting user reports.")
        return redirect('properties:detail', pk=property_id)
    prop = get_object_or_404(Property, pk=property_id)
    form = PropertyReportForm(request.POST)
    if form.is_valid():
        rep = form.save(commit=False)
        rep.property = prop
        rep.reporter = request.user
        rep.save()
        for admin_user in User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_staff=True)).distinct():
            Notification.objects.create(
                recipient=admin_user,
                title="Property Listing Reported",
                message=f"'{prop.title}' was reported for {rep.get_reason_display()}.",
                link="/dashboard/admin/?tab=reports"
            )
        messages.warning(request, "Report submitted. Our administrators will review this listing promptly.")
    else:
        messages.error(request, "Please provide valid report details.")
    return redirect('properties:detail', pk=prop.pk)


@active_user_required
def notifications_view(request):
    user_notifs = Notification.objects.filter(recipient=request.user)
    stale_ids = []
    for n in user_notifs:
        if n.link.startswith('/dashboard/messages/'):
            parts = [p for p in n.link.split('/') if p]
            if len(parts) == 3 and parts[2].isdigit():
                if not Conversation.objects.filter(pk=int(parts[2])).exists():
                    stale_ids.append(n.pk)
    if stale_ids:
        Notification.objects.filter(pk__in=stale_ids).delete()

    notifs = Notification.objects.filter(recipient=request.user).select_related(
        'viewing_request', 'viewing_request__property', 'viewing_request__renter'
    )
    return render(request, 'interactions/notifications.html', {'notifications': notifs})


@active_user_required
def open_notification_view(request, notif_id):
    notif = get_object_or_404(Notification, pk=notif_id, recipient=request.user)
    if not notif.is_read:
        notif.is_read = True
        notif.save(update_fields=['is_read'])
    target = (notif.link or '').strip()
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return redirect(target)
    return redirect('interactions:notifications')


@active_user_required
@require_POST
def mark_all_notifications_read_view(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect('interactions:notifications')