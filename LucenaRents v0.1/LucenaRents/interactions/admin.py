from django.contrib import admin
from .models import ContactMessage, Conversation, Message, Notification, PropertyReport, Review, ViewingRequest

admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(ViewingRequest)
admin.site.register(Review)
admin.site.register(Notification)
admin.site.register(PropertyReport)
admin.site.register(ContactMessage)
