from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import active_user_required, admin_staff_required, verified_landlord_required
from accounts.models import User, LUCENA_BARANGAYS
from properties.models import Property, RecentlyViewed, SavedProperty
from .forms import MessageForm, PropertyReportForm, ReviewForm, ViewingRequestForm
from .models import ContactMessage, Conversation, Message, Notification, PropertyReport, Review, ViewingRequest


@active_user_required
def renter_dashboard_view(request):
    saved_props = SavedProperty.objects.filter(user=request.user).select_related('property').prefetch_related('property__images')[:6]
    recent_props = RecentlyViewed.objects.filter(user=request.user).select_related('property').prefetch_related('property__images')[:6]
    viewings = ViewingRequest.objects.filter(renter=request.user).select_related('property', 'property__landlord')
    conversations = Conversation.objects.filter(renter=request.user).select_related('property', 'landlord')

    return render(request, 'interactions/renter_dashboard.html', {
        'saved_props': saved_props,
        'recent_props': recent_props,
        'viewings': viewings,
        'conversations': conversations,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@verified_landlord_required
def landlord_dashboard_view(request):
    my_properties = Property.objects.filter(landlord=request.user).prefetch_related('images', 'reviews')
    incoming_viewings = ViewingRequest.objects.filter(property__landlord=request.user).select_related('property', 'renter')
    conversations = Conversation.objects.filter(landlord=request.user).select_related('property', 'renter')

    status_filter = request.GET.get('listing_status', '').strip()
    filtered_properties = my_properties
    if status_filter in ('AVAILABLE', 'RESERVED', 'OCCUPIED'):
        filtered_properties = my_properties.filter(availability_status=status_filter)

    stats = {
        'total': my_properties.count(),
        'available': my_properties.filter(availability_status='AVAILABLE').count(),
        'reserved': my_properties.filter(availability_status='RESERVED').count(),
        'occupied': my_properties.filter(availability_status='OCCUPIED').count(),
        'pending_viewings': incoming_viewings.filter(status='PENDING').count(),
    }

    return render(request, 'interactions/landlord_dashboard.html', {
        'my_properties': filtered_properties,
        'incoming_viewings': incoming_viewings,
        'conversations': conversations,
        'stats': stats,
        'status_filter': status_filter,
        'barangays': LUCENA_BARANGAYS,
        'property_types': Property.PropertyType.choices,
    })


@admin_staff_required
def admin_dashboard_view(request):
    pending_landlords = User.objects.filter(landlord_status=User.LandlordStatus.PENDING)
    all_users = User.objects.all().order_by('-date_joined')[:30]
    all_properties = Property.objects.select_related('landlord').order_by('-created_at')[:30]
    open_reports = PropertyReport.objects.filter(status=PropertyReport.Status.OPEN).select_related('property', 'reporter')
    contact_messages = ContactMessage.objects.filter(is_resolved=False)[:20]

    stats = {
        'total_users': User.objects.count(),
        'verified_landlords': User.objects.filter(landlord_status=User.LandlordStatus.APPROVED).count(),
        'pending_landlords': pending_landlords.count(),
        'total_properties': Property.objects.count(),
        'open_reports': open_reports.count(),
    }

    return render(request, 'interactions/admin_dashboard.html', {
        'pending_landlords': pending_landlords,
        'all_users': all_users,
        'all_properties': all_properties,
        'open_reports': open_reports,
        'contact_messages': contact_messages,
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
        target_user.save(update_fields=['landlord_status', 'landlord_verified_at'])
        Notification.objects.create(
            recipient=target_user,
            title="Landlord Verification Approved!",
            message="Congratulations! You are now a verified LucenaRents landlord and can publish property listings.",
            link="/property/create/"
        )
        messages.success(request, f"{target_user.display_name} is now approved as a Verified Landlord.")
    elif action == 'reject':
        target_user.landlord_status = User.LandlordStatus.NONE
        target_user.save(update_fields=['landlord_status'])
        Notification.objects.create(
            recipient=target_user,
            title="Landlord Verification Update",
            message="Your verification submission could not be approved. Please re-submit a clearer government ID or permit.",
            link="/accounts/landlord-verification/"
        )
        messages.info(request, f"Verification request for {target_user.display_name} declined.")
    return redirect('interactions:admin_dashboard')


@admin_staff_required
@require_POST
def admin_toggle_suspend_user_view(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.is_superuser:
        messages.error(request, "Cannot suspend a superuser account.")
        return redirect('interactions:admin_dashboard')
    target_user.is_account_suspended = not target_user.is_account_suspended
    target_user.suspension_reason = request.POST.get('reason', 'Policy violation') if target_user.is_account_suspended else ''
    target_user.save(update_fields=['is_account_suspended', 'suspension_reason'])
    state_label = "suspended" if target_user.is_account_suspended else "restored"
    messages.warning(request, f"Account @{target_user.username} has been {state_label}.")
    return redirect('interactions:admin_dashboard')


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
    return redirect('interactions:admin_dashboard')


@active_user_required
def start_conversation_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id, is_published=True)
    if prop.landlord == request.user:
        messages.info(request, "You are the owner of this property listing.")
        return redirect('properties:detail', pk=prop.pk)

    conv, created = Conversation.objects.get_or_create(
        property=prop,
        renter=request.user,
        defaults={'landlord': prop.landlord}
    )
    if request.method == 'POST':
        initial_text = request.POST.get('initial_message', '').strip()
        if initial_text:
            Message.objects.create(conversation=conv, sender=request.user, body=initial_text[:1500])
            conv.save(update_fields=['updated_at'])
            Notification.objects.create(
                recipient=prop.landlord,
                title=f"New Rental Inquiry from {request.user.display_name}",
                message=f"Regarding: {prop.title}",
                link=f"/dashboard/messages/{conv.pk}/"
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
    conv = get_object_or_404(
        Conversation.objects.select_related('property', 'renter', 'landlord').prefetch_related('property__images'),
        pk=conv_id
    )
    if request.user not in (conv.renter, conv.landlord) and not request.user.is_staff:
        messages.error(request, "You do not have access to this conversation.")
        return redirect('interactions:inbox')

    conv.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)

    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.conversation = conv
            msg.sender = request.user
            msg.save()

            if conv.deal_stage == Conversation.DealStage.INQUIRY and request.user == conv.landlord:
                conv.deal_stage = Conversation.DealStage.DISCUSSING
            conv.save(update_fields=['deal_stage', 'updated_at'])

            recipient = conv.landlord if request.user == conv.renter else conv.renter
            Notification.objects.create(
                recipient=recipient,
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
        status__in=['PENDING', 'APPROVED']
    ).first()

    return render(request, 'interactions/conversation_detail.html', {
        'conversation': conv,
        'all_conversations': all_conversations,
        'upcoming_viewing': upcoming_viewing,
        'chat_messages': conv.messages.select_related('sender').all(),
        'form': form,
    })


@active_user_required
@require_POST
def update_deal_stage_view(request, conv_id):
    conv = get_object_or_404(Conversation, pk=conv_id)
    if request.user not in (conv.renter, conv.landlord):
        messages.error(request, "Unauthorized.")
        return redirect('interactions:inbox')
    new_stage = request.POST.get('deal_stage')
    if new_stage in dict(Conversation.DealStage.choices):
        conv.deal_stage = new_stage
        conv.save(update_fields=['deal_stage', 'updated_at'])
        if new_stage == Conversation.DealStage.DEAL_MADE and request.user == conv.landlord:
            conv.property.availability_status = Property.AvailabilityStatus.RESERVED
            conv.property.save(update_fields=['availability_status'])
        messages.success(request, f"Deal status updated to '{conv.get_deal_stage_display()}'.")
    return redirect('interactions:conversation_detail', conv_id=conv.pk)


@active_user_required
@require_POST
def request_viewing_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id, is_published=True)
    if prop.landlord == request.user:
        messages.error(request, "You cannot book a viewing on your own property.")
        return redirect('properties:detail', pk=prop.pk)

    form = ViewingRequestForm(request.POST)
    if form.is_valid():
        vr = form.save(commit=False)
        vr.property = prop
        vr.renter = request.user
        vr.save()

        conv, _ = Conversation.objects.get_or_create(property=prop, renter=request.user, defaults={'landlord': prop.landlord})
        conv.deal_stage = Conversation.DealStage.VIEWING_ARRANGED
        conv.save(update_fields=['deal_stage', 'updated_at'])

        Message.objects.create(
            conversation=conv,
            sender=request.user,
            body=f"Requested a property viewing on {vr.preferred_date.strftime('%b %d, %Y')} at {vr.preferred_time}. {vr.notes}".strip()
        )
        Notification.objects.create(
            recipient=prop.landlord,
            title="New Viewing Schedule Request",
            message=f"{request.user.display_name} requested to view '{prop.title}' on {vr.preferred_date}.",
            link="/dashboard/landlord/"
        )
        messages.success(request, "Viewing request sent to the landlord!")
    else:
        for err in form.errors.values():
            messages.error(request, err[0])
    return redirect('properties:detail', pk=prop.pk)


@verified_landlord_required
@require_POST
def manage_viewing_view(request, viewing_id):
    vr = get_object_or_404(ViewingRequest, pk=viewing_id, property__landlord=request.user)
    decision = request.POST.get('status')
    if decision in ('APPROVED', 'DECLINED', 'COMPLETED'):
        vr.status = decision
        vr.landlord_note = request.POST.get('landlord_note', '')[:250]
        vr.save(update_fields=['status', 'landlord_note'])
        Notification.objects.create(
            recipient=vr.renter,
            title=f"Viewing Request {vr.get_status_display()}",
            message=f"Your viewing for '{vr.property.title}' on {vr.preferred_date} was marked {vr.get_status_display()}.",
            link="/dashboard/renter/"
        )
        messages.success(request, f"Viewing marked as {vr.get_status_display()}.")
    return redirect('interactions:landlord_dashboard')


@active_user_required
@require_POST
def submit_review_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id, is_published=True)
    if prop.landlord == request.user:
        messages.error(request, "Landlords cannot review their own property.")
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
def report_property_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    form = PropertyReportForm(request.POST)
    if form.is_valid():
        rep = form.save(commit=False)
        rep.property = prop
        rep.reporter = request.user
        rep.save()
        for admin_user in User.objects.filter(is_staff=True):
            Notification.objects.create(
                recipient=admin_user,
                title="Property Listing Reported",
                message=f"'{prop.title}' was reported for {rep.get_reason_display()}.",
                link="/dashboard/admin/"
            )
        messages.warning(request, "Report submitted. Our administrators will review this listing promptly.")
    else:
        messages.error(request, "Please provide valid report details.")
    return redirect('properties:detail', pk=prop.pk)


@active_user_required
def notifications_view(request):
    notifs = Notification.objects.filter(recipient=request.user)
    notifs.filter(is_read=False).update(is_read=True)
    return render(request, 'interactions/notifications.html', {'notifications': notifs})
