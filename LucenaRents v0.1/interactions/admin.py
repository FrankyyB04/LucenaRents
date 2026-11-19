from django.contrib import admin
from .models import ChatMessage, ContactMessage, Conversation, Notification, PropertyReport, ViewingRequest

admin.site.register(Conversation)
admin.site.register(ChatMessage)
admin.site.register(ViewingRequest)
admin.site.register(Notification)
admin.site.register(PropertyReport)
admin.site.register(ContactMessage)
