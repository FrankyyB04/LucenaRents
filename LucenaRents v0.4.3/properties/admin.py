from django.contrib import admin
from .models import HiddenListing, Property, PropertyImage, SavedProperty, RecentlyViewed


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'landlord', 'barangay', 'property_type', 'monthly_rent', 'availability_status', 'is_published', 'is_archived', 'created_at')
    list_filter = ('availability_status', 'property_type', 'barangay', 'is_published', 'is_archived')
    search_fields = ('title', 'street_address', 'barangay', 'landmark', 'landlord__username')
    inlines = [PropertyImageInline]


admin.site.register(SavedProperty)
admin.site.register(RecentlyViewed)
admin.site.register(HiddenListing)
