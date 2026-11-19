from django.contrib import admin
from .models import Property, PropertyImage, PropertyReview, RecentlyViewed, SavedProperty


class PropertyImageInline(admin.TabularInline):
    model = PropertyImage
    extra = 1


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'barangay', 'property_type', 'monthly_rent', 'availability_status', 'is_approved', 'created_at')
    list_filter = ('availability_status', 'property_type', 'barangay', 'is_approved')
    search_fields = ('title', 'street_address', 'barangay', 'owner__username')
    inlines = [PropertyImageInline]


@admin.register(PropertyReview)
class PropertyReviewAdmin(admin.ModelAdmin):
    list_display = ('property', 'reviewer', 'rating', 'created_at')
    list_filter = ('rating',)


admin.site.register(SavedProperty)
admin.site.register(RecentlyViewed)
