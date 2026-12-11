from django.urls import path
from . import views

app_name = 'interactions'

urlpatterns = [
    path('renter/', views.renter_dashboard_view, name='renter_dashboard'),
    path('landlord/', views.landlord_dashboard_view, name='landlord_dashboard'),
    path('rental/<int:rental_id>/end/', views.end_rental_record_view, name='end_rental_record'),
    path('rental/<int:rental_id>/end/', views.end_rental_record_view, name='end_rental_record'),
    path('rental/<int:rental_id>/request-end/', views.request_end_lease_view, name='request_end_lease'),
    path('admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/landlord/<int:user_id>/', views.admin_approve_landlord_view, name='admin_approve_landlord'),
    path('admin/user/<int:user_id>/suspend/', views.admin_toggle_suspend_user_view, name='admin_toggle_suspend_user'),
    path('admin/report/<int:report_id>/', views.admin_resolve_report_view, name='admin_resolve_report'),
    path('admin/contact/<int:contact_id>/resolve/', views.admin_resolve_contact_view, name='admin_resolve_contact'),
    path('admin/property/<int:property_id>/toggle-publish/', views.admin_toggle_property_publish_view, name='admin_toggle_property_publish'),
    path('messages/', views.inbox_view, name='inbox'),
    path('messages/start/<int:property_id>/', views.start_conversation_view, name='start_conversation'),
    path('messages/<int:conv_id>/', views.conversation_detail_view, name='conversation_detail'),
    path('messages/<int:conv_id>/stage/', views.update_deal_stage_view, name='update_deal_stage'),
    path('viewing/request/<int:property_id>/', views.request_viewing_view, name='request_viewing'),
    path('viewing/<int:viewing_id>/manage/', views.manage_viewing_view, name='manage_viewing'),
    path('review/<int:property_id>/', views.submit_review_view, name='submit_review'),
    path('user/<str:username>/review/', views.submit_user_review_view, name='submit_user_review'),
    path('report/<int:property_id>/', views.report_property_view, name='report_property'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:notif_id>/open/', views.open_notification_view, name='open_notification'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read_view, name='mark_all_notifications_read'),
]
