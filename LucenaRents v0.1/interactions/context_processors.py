from django.db.models import Q
from .models import ChatMessage, Notification


def global_counts(request):
    if not request.user.is_authenticated:
        return {'unread_notifications_count': 0, 'unread_messages_count': 0}

    unread_notifs = Notification.objects.filter(recipient=request.user, is_read=False).count()
    unread_msgs = (
        ChatMessage.objects.filter(
            Q(conversation__renter=request.user) | Q(conversation__landlord=request.user),
            is_read=False
        )
        .exclude(sender=request.user)
        .count()
    )
    return {'unread_notifications_count': unread_notifs, 'unread_messages_count': unread_msgs}
