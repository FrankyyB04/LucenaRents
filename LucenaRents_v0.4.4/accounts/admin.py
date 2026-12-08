from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils import timezone
from .models import User, UserBlock


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'role', 'email', 'phone_number', 'barangay', 'landlord_status', 'is_account_suspended', 'is_staff')
    list_filter = ('role', 'landlord_status', 'is_account_suspended', 'barangay', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'phone_number')
    actions = ['approve_landlords', 'suspend_accounts', 'unsuspend_accounts']

    fieldsets = UserAdmin.fieldsets + (
        ('LucenaRents Profile & Verification', {
            'fields': (
                'role', 'phone_number', 'barangay', 'bio', 'avatar',
                'landlord_status', 'government_id_type', 'government_id_number',
                'government_id_document', 'landlord_verified_at',
                'is_account_suspended', 'suspension_reason', 'terms_accepted',
            )
        }),
    )

    @admin.action(description="Approve selected users as Verified Listers")
    def approve_landlords(self, request, queryset):
        queryset.update(landlord_status=User.LandlordStatus.APPROVED, landlord_verified_at=timezone.now())

    @admin.action(description="Suspend selected user accounts")
    def suspend_accounts(self, request, queryset):
        queryset.update(is_account_suspended=True)

    @admin.action(description="Restore/Unsuspend selected user accounts")
    def unsuspend_accounts(self, request, queryset):
        queryset.update(is_account_suspended=False, suspension_reason='')


admin.site.register(UserBlock)
