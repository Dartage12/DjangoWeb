from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Основные URL
    path('', views.home, name='home'),
    path('search/', views.search, name='search'),
    path('park/<int:pk>/', views.skatepark_detail, name='skatepark_detail'),
    path('event/<int:pk>/', views.event_detail, name='event_detail'),
    
    # Действия пользователей
    path('toggle-favorite/<int:park_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('event/<int:event_id>/join/', views.join_event, name='join_event'),
    path('event/<int:event_id>/leave/', views.leave_event, name='leave_event'),
    
    # Система ролей и модерации
    path('moderation/content/', views.ContentModerationView.as_view(), name='content_moderation'),
    path('admin/users/', views.UserManagementView.as_view(), name='user_management'),
    path('post/<int:pk>/delete/', views.delete_post, name='delete_post'),
    path('review/<int:review_id>/delete/', views.delete_review, name='delete_review'),
    
    # Профили пользователей
    path('user/<str:username>/', views.user_profile, name='user_profile'),
    path('my/favorites/', views.my_favorites, name='my_favorites'),
    path('switch-user/<int:user_id>/', views.switch_user, name='switch_user'),
    path('switch-back/', views.switch_back, name='switch_back'),
    
    # Аутентификация
    path('logout/', views.simple_logout, name='logout'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
]