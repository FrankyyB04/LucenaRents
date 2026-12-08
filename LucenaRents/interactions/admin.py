from django.contrib import admin
from .models import (
    ContactMessage, Conversation, Message, Notification,
    PropertyReport, RentalRecord, Review, UserReview, ViewingRequest
)

admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(ViewingRequest)
admin.site.register(Review)
admin.site.register(UserReview)
admin.site.register(RentalRecord)
admin.site.register(Notification)
admin.site.register(PropertyReport)
admin.site.register(ContactMessage)
