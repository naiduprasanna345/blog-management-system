from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('register/', views.register_view, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='core/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('generate/', views.generate_post_view, name='generate_post'),
    path('post/<int:post_id>/', views.view_post, name='view_post'),
    path('post/<int:post_id>/edit/', views.edit_post, name='edit_post'),
    path('post/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    path('post/<int:post_id>/save/', views.save_post_content, name='save_post_content'),
    path('post/<int:post_id>/favourite/', views.toggle_favourite, name='toggle_favourite'),
    path('post/<int:post_id>/export/', views.export_post, name='export_post'),
    path('post/create/', views.create_post_manual, name='create_post_manual'),
]
