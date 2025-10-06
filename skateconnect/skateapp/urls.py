from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('search/', views.search, name='search'),
    path('park/<int:pk>/', views.skatepark_detail, name='skatepark_detail'),
    path('event/<int:pk>/', views.event_detail, name='event_detail'),
    path('toggle-favorite/<int:park_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('event/<int:event_id>/join/', views.join_event, name='join_event'),
    path('event/<int:event_id>/leave/', views.leave_event, name='leave_event'),
]