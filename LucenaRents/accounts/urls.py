from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('u/<str:username>/', views.public_profile_view, name='public_profile'),
    path('u/<str:username>/block/', views.toggle_block_user_view, name='toggle_block'),
    path('landlord-verification/', views.landlord_verification_view, name='landlord_verification'),
]
