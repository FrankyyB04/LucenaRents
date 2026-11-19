from django.urls import path
from . import views

app_name = 'properties'

urlpatterns = [
    path('', views.landing_view, name='landing'),
    path('timeline/', views.timeline_view, name='timeline'),
    path('property/<int:pk>/', views.property_detail_view, name='detail'),
    path('property/create/', views.property_create_view, name='create'),
    path('property/<int:pk>/edit/', views.property_edit_view, name='edit'),
    path('property/<int:pk>/delete/', views.property_delete_view, name='delete'),
    path('property/<int:pk>/status/', views.property_update_status_view, name='update_status'),
    path('property/<int:pk>/save/', views.toggle_save_property_view, name='toggle_save'),
    path('property/<int:pk>/review/', views.submit_review_view, name='submit_review'),
    path('property/image/<int:image_id>/delete/', views.property_delete_image_view, name='delete_image'),
    path('property/image/<int:image_id>/primary/', views.property_set_primary_image_view, name='set_primary_image'),
    path('saved-homes/', views.saved_homes_view, name='saved_homes'),
    path('recently-viewed/', views.recently_viewed_view, name='recently_viewed'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),
]
