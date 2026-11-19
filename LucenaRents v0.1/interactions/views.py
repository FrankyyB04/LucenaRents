import csv
from django.contrib import messages
from django.db.models import Q, Sum
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import active_user_required, admin_staff_required
from accounts.models import User
from properties.models import Property, SavedProperty
from .forms import ChatReplyForm, InquiryStartForm, PropertyReportForm, ViewingRequestForm
from .models import ChatMessage, ContactMessage, Conversation, Notification, PropertyReport, ViewingRequest


@active_user_required
@require_POST
def start_inquiry_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    if prop.owner == request.user:
        messages.warning(request, "You are the owner of this property listing.")
        return redirect('properties:detail', pk=prop.pk)
    form = InquiryStartForm(request.POST)
    if form.is_valid():
        conv, _ = Conversation.objects.get_or_create(
            property=prop, renter=request.user,
            defaults={'landlord': prop.owner, 'deal_stage': Conversation.DealStage.INQUIRY}
        )
        ChatMessage.objects.create(conversation=conv, sender=request.user, body=form.cleaned_data['message'])
        conv.save()
        Notification.objects.create(
            recipient=prop.owner, title="New Property Inquiry",
            message=f"{request.user.display_name} sent an inquiry regarding '{prop.title}'.",
            link=f"/dashboard/messages/{conv.pk}/"
        )
        messages.success(request, "Your inquiry has been sent to the landlord!")
        return redirect('interactions:conversation_detail', pk=conv.pk)
    for err in form.errors.values():
        messages.error(request, err[0])
    return redirect('properties:detail', pk=prop.pk)


@active_user_required
def messages_inbox_view(request):
    conversations = (
        Conversation.objects.filter(Q(renter=request.user) | Q(landlord=request.user))
        .select_related('property', 'renter', 'landlord')
        .prefetch_related('messages', 'property__images')
    )
    return render(request, 'interactions/messages_inbox.html', {'conversations': conversations})


@active_user_required
def conversation_detail_view(request, pk):
    conv = get_object_or_404(Conversation.objects.select_related('property', 'renter', 'landlord'), pk=pk)
    if request.user not in (conv.renter, conv.landlord) and not request.user.is_staff:
        return HttpResponseForbidden("You do not have access to this conversation.")
    conv.messages.exclude(sender=request.user).filter(is_read=False).update(is_read=True)

    if request.method == 'POST':
        form = ChatReplyForm(request.POST)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.conversation = conv
            msg.sender = request.user
            msg.save()
            if request.user == conv.landlord and conv.deal_stage == Conversation.DealStage.INQUIRY:
                conv.deal_stage = Conversation.DealStage.DISCUSSING
            conv.save()
            recipient = conv.renter if request.user == conv.landlord else conv.landlord
            Notification.objects.create(
                recipient=recipient, title=f"New Message on {conv.property.title}",
                message=f"{request.user.display_name}: {msg.body[:90]}",
                link=f"/dashboard/messages/{conv.pk}/"
            )
            return redirect('interactions:conversation_detail', pk=conv.pk)
    else:
        form = ChatReplyForm()
    return render(request, 'interactions/conversation_detail.html', {
        'conversation': conv, 'chat_messages': conv.messages.select_related('sender').all(), 'form': form
    })


@active_user_required
@require_POST
def update_deal_stage_view(request, pk):
    conv = get_object_or_404(Conversation, pk=pk)
    if request.user not in (conv.renter, conv.landlord):
        return HttpResponseForbidden("Unauthorized.")
    stage = request.POST.get('deal_stage')
    if stage in {c[0] for c in Conversation.DealStage.choices}:
        conv.deal_stage = stage
        conv.save(update_fields=['deal_stage', 'updated_at'])
        other_user = conv.renter if request.user == conv.landlord else conv.landlord
        Notification.objects.create(
            recipient=other_user, title="Deal Stage Updated",
            message=f"{request.user.display_name} updated status on '{conv.property.title}' to: {conv.get_deal_stage_display()}.",
            link=f"/dashboard/messages/{conv.pk}/"
        )
        messages.success(request, f"Conversation stage updated to '{conv.get_deal_stage_display()}'.")
    return redirect('interactions:conversation_detail', pk=conv.pk)


@active_user_required
@require_POST
def request_viewing_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    if prop.owner == request.user:
        messages.error(request, "You cannot request a viewing for your own property.")
        return redirect('properties:detail', pk=prop.pk)
    form = ViewingRequestForm(request.POST)
    if form.is_valid():
        vr = form.save(commit=False)
        vr.property = prop
        vr.renter = request.user
        vr.save()
        conv, _ = Conversation.objects.get_or_create(property=prop, renter=request.user, defaults={'landlord': prop.owner})
        conv.deal_stage = Conversation.DealStage.VIEWING_ARRANGED
        conv.save()
        ChatMessage.objects.create(
            conversation=conv, sender=request.user,
            body=f"[Viewing Request] Date: {vr.preferred_date:%b %d, %Y} at {vr.preferred_time:%I:%M %p} ({vr.occupants_count} occupant(s)). {vr.notes}".strip()
        )
        Notification.objects.create(
            recipient=prop.owner, title="New Property Viewing Request",
            message=f"{request.user.display_name} requested to view '{prop.title}' on {vr.preferred_date:%b %d, %Y}.",
            link="/dashboard/landlord/"
        )
        messages.success(request, "Viewing & reservation request sent! Track its approval in your Renter Dashboard.")
        return redirect('interactions:renter_dashboard')
    for err in form.errors.values():
        messages.error(request, err[0])
    return redirect('properties:detail', pk=prop.pk)


@active_user_required
@require_POST
def respond_viewing_view(request, pk):
    vr = get_object_or_404(ViewingRequest.objects.select_related('property', 'renter'), pk=pk)
    if vr.property.owner != request.user and not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized.")
    action = request.POST.get('action')
    landlord_note = request.POST.get('landlord_note', '').strip()[:250]
    if action == 'ACCEPT':
        vr.status = ViewingRequest.Status.ACCEPTED
        vr.landlord_note = landlord_note
        vr.save()
        Notification.objects.create(recipient=vr.renter, title="Viewing Request Accepted!", message=f"Your viewing for '{vr.property.title}' was accepted.", link="/dashboard/renter/")
        messages.success(request, "Viewing request accepted.")
    elif action == 'DECLINE':
        vr.status = ViewingRequest.Status.DECLINED
        vr.landlord_note = landlord_note
        vr.save()
        Notification.objects.create(recipient=vr.renter, title="Viewing Request Update", message=f"Your viewing request for '{vr.property.title}' was declined.", link="/dashboard/renter/")
        messages.info(request, "Viewing request declined.")
    elif action == 'COMPLETE':
        vr.status = ViewingRequest.Status.COMPLETED
        vr.save()
        Conversation.objects.filter(property=vr.property, renter=vr.renter).update(deal_stage=Conversation.DealStage.DEAL_MADE)
        Notification.objects.create(recipient=vr.renter, title="Deal Marked Complete!", message=f"Landlord marked your rental arrangement for '{vr.property.title}' as completed.", link=f"/property/{vr.property.pk}/")
        messages.success(request, "Marked as Deal Made / Completed!")
    return redirect('interactions:landlord_dashboard')


@active_user_required
def renter_dashboard_view(request):
    viewing_requests = ViewingRequest.objects.filter(renter=request.user).select_related('property', 'property__owner')
    saved_count = SavedProperty.objects.filter(user=request.user).count()
    conversations = Conversation.objects.filter(renter=request.user).select_related('property', 'landlord')[:5]
    return render(request, 'interactions/renter_dashboard.html', {
        'viewing_requests': viewing_requests, 'saved_count': saved_count, 'conversations': conversations
    })


@active_user_required
def landlord_dashboard_view(request):
    my_properties = Property.objects.filter(owner=request.user).prefetch_related('images', 'reviews')
    incoming_requests = ViewingRequest.objects.filter(property__owner=request.user).select_related('property', 'renter')
    conversations = Conversation.objects.filter(landlord=request.user).select_related('property', 'renter')[:6]
    stats = {
        'total_listings': my_properties.count(),
        'available_count': my_properties.filter(availability_status='AVAILABLE').count(),
        'occupied_count': my_properties.filter(availability_status='OCCUPIED').count(),
        'estimated_monthly_income': my_properties.filter(availability_status__in=['OCCUPIED', 'RESERVED']).aggregate(total=Sum('monthly_rent'))['total'] or 0,
    }
    return render(request, 'interactions/landlord_dashboard.html', {
        'my_properties': my_properties, 'incoming_requests': incoming_requests, 'conversations': conversations, 'stats': stats
    })


@admin_staff_required
def admin_dashboard_view(request):
    pending_landlords = User.objects.filter(landlord_status=User.LandlordStatus.PENDING)
    open_reports = PropertyReport.objects.filter(is_resolved=False).select_related('property', 'reporter')
    metrics = {
        'total_users': User.objects.count(),
        'verified_landlords': User.objects.filter(landlord_status='APPROVED').count(),
        'pending_verifications': pending_landlords.count(),
        'total_properties': Property.objects.count(),
        'available_properties': Property.objects.filter(availability_status='AVAILABLE', is_approved=True).count(),
        'open_reports': open_reports.count(),
    }
    return render(request, 'interactions/admin_dashboard.html', {
        'metrics': metrics,
        'pending_landlords': pending_landlords,
        'all_users': User.objects.all()[:30],
        'all_properties': Property.objects.select_related('owner').all()[:30],
        'open_reports': open_reports,
        'contact_messages': ContactMessage.objects.filter(is_resolved=False),
    })


@admin_staff_required
@require_POST
def admin_user_action_view(request, user_id):
    target_user = get_object_or_404(User, pk=user_id)
    action = request.POST.get('action')
    if action == 'APPROVE_LANDLORD':
        target_user.landlord_status = User.LandlordStatus.APPROVED
        target_user.landlord_verified_at = timezone.now()
        target_user.save(update_fields=['landlord_status', 'landlord_verified_at'])
        Notification.objects.create(recipient=target_user, title="Landlord Account Verified!", message="Your landlord account is approved. You can now publish property listings.", link="/property/create/")
        messages.success(request, f"{target_user.display_name} approved as Verified Landlord.")
    elif action == 'REJECT_LANDLORD':
        target_user.landlord_status = User.LandlordStatus.NONE
        target_user.save(update_fields=['landlord_status'])
        messages.info(request, f"Declined landlord application for {target_user.display_name}.")
    elif action == 'SUSPEND' and not target_user.is_superuser:
        target_user.is_account_suspended = True
        target_user.suspension_reason = request.POST.get('reason', 'Policy violation')[:250]
        target_user.save(update_fields=['is_account_suspended', 'suspension_reason'])
        messages.warning(request, f"Suspended account @{target_user.username}.")
    elif action == 'UNSUSPEND':
        target_user.is_account_suspended = False
        target_user.suspension_reason = ''
        target_user.save(update_fields=['is_account_suspended', 'suspension_reason'])
        messages.success(request, f"Restored account @{target_user.username}.")
    return redirect('interactions:admin_dashboard')


@admin_staff_required
@require_POST
def admin_property_action_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    action = request.POST.get('action')
    if action == 'TOGGLE_APPROVE':
        prop.is_approved = not prop.is_approved
        prop.save(update_fields=['is_approved'])
        messages.info(request, f"Updated visibility for '{prop.title}'.")
    elif action == 'DELETE':
        title = prop.title
        prop.delete()
        messages.warning(request, f"Removed listing '{title}'.")
    return redirect('interactions:admin_dashboard')


@active_user_required
@require_POST
def submit_report_view(request, property_id):
    prop = get_object_or_404(Property, pk=property_id)
    form = PropertyReportForm(request.POST)
    if form.is_valid():
        rep = form.save(commit=False)
        rep.property = prop
        rep.reporter = request.user
        rep.save()
        for admin_user in User.objects.filter(is_staff=True):
            Notification.objects.create(recipient=admin_user, title="Listing Flagged for Review", message=f"'{prop.title}' was reported.", link="/dashboard/admin/")
        messages.success(request, "Your report has been forwarded to the LucenaRents moderation team.")
    else:
        for err in form.errors.values():
            messages.error(request, err[0])
    return redirect('properties:detail', pk=prop.pk)


@admin_staff_required
@require_POST
def resolve_report_view(request, report_id):
    rep = get_object_or_404(PropertyReport, pk=report_id)
    rep.is_resolved = True
    rep.save(update_fields=['is_resolved'])
    messages.success(request, "Report marked as resolved.")
    return redirect('interactions:admin_dashboard')


@admin_staff_required
@require_POST
def resolve_contact_view(request, contact_id):
    msg = get_object_or_404(ContactMessage, pk=contact_id)
    msg.is_resolved = True
    msg.save(update_fields=['is_resolved'])
    messages.success(request, "Contact message marked as resolved.")
    return redirect('interactions:admin_dashboard')


@admin_staff_required
def export_admin_csv_view(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="lucenarents_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['ID', 'Title', 'Type', 'Barangay', 'Monthly Rent (PHP)', 'Status', 'Owner', 'Approved', 'Views', 'Created'])
    for p in Property.objects.select_related('owner').all():
        writer.writerow([p.id, p.title, p.get_property_type_display(), p.barangay, p.monthly_rent, p.get_availability_status_display(), p.owner.username, p.is_approved, p.views_count, p.created_at.strftime('%Y-%m-%d')])
    return response


@active_user_required
def notifications_view(request):
    notifs = Notification.objects.filter(recipient=request.user)
    if request.method == 'POST':
        notifs.filter(is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect('interactions:notifications')
    return render(request, 'interactions/notifications.html', {'notifications': notifs})
