from django.urls import path
from . import views

app_name = 'interactions'

urlpatterns = [
    path('renter/', views.renter_dashboard_view, name='renter_dashboard'),
    path('landlord/', views.landlord_dashboard_view, name='landlord_dashboard'),
    path('admin/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/user/<int:user_id>/action/', views.admin_user_action_view, name='admin_user_action'),
    path('admin/property/<int:property_id>/action/', views.admin_property_action_view, name='admin_property_action'),
    path('admin/report/<int:report_id>/resolve/', views.resolve_report_view, name='resolve_report'),
    path('admin/contact/<int:contact_id>/resolve/', views.resolve_contact_view, name='resolve_contact'),
    path('admin/export-csv/', views.export_admin_csv_view, name='export_admin_csv'),
    path('messages/', views.messages_inbox_view, name='messages_inbox'),
    path('messages/<int:pk>/', views.conversation_detail_view, name='conversation_detail'),
    path('messages/<int:pk>/stage/', views.update_deal_stage_view, name='update_deal_stage'),
    path('property/<int:property_id>/inquire/', views.start_inquiry_view, name='start_inquiry'),
    path('property/<int:property_id>/viewing/', views.request_viewing_view, name='request_viewing'),
    path('property/<int:property_id>/report/', views.submit_report_view, name='submit_report'),
    path('viewing/<int:pk>/respond/', views.respond_viewing_view, name='respond_viewing'),
    path('notifications/', views.notifications_view, name='notifications'),
]
