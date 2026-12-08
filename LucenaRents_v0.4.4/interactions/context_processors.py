from .models import Message, Notification


def global_counts(request):
    if not request.user.is_authenticated:
        return {'unread_messages_count': 0, 'unread_notifications_count': 0}

    unread_msgs = (
        Message.objects.filter(is_read=False)
        .exclude(sender=request.user)
        .filter(conversation__renter=request.user)
        .count()
        + Message.objects.filter(is_read=False)
        .exclude(sender=request.user)
        .filter(conversation__landlord=request.user)
        .count()
    )
    unread_notifs = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return {
        'unread_messages_count': unread_msgs,
        'unread_notifications_count': unread_notifs,
    }
