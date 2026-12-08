from django.urls import path
from . import views

app_name = 'properties'

urlpatterns = [
    path('', views.landing_view, name='landing'),
    path('browse/', views.timeline_view, name='timeline'),
    path('property/create/', views.property_create_view, name='create'),
    path('property/<int:pk>/', views.property_detail_view, name='detail'),
    path('property/<int:pk>/edit/', views.property_edit_view, name='edit'),
    path('property/<int:pk>/delete/', views.property_delete_view, name='delete'),
    path('property/<int:pk>/archive/', views.toggle_archive_property_view, name='toggle_archive'),
    path('property/<int:pk>/status/', views.property_status_update_view, name='status_update'),
    path('property/image/<int:image_id>/delete/', views.property_image_delete_view, name='image_delete'),
    path('property/<int:pk>/save/', views.toggle_save_view, name='toggle_save'),
    path('property/<int:pk>/hide/', views.toggle_hide_listing_view, name='toggle_hide'),
    path('saved/', views.saved_homes_view, name='saved'),
    path('recently-viewed/', views.recently_viewed_view, name='recently_viewed'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
]
