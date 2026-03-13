from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('add/', views.add_search, name='add_search'),
    path('profile/', views.profile, name='profile'),
    path('delete/<int:pk>/', views.delete_search, name='delete_search'),
    path('news/', views.news_list, name='news'),
    path('news/<int:pk>/', views.news_detail, name='news_detail'),
    path('news/<int:pk>/like/', views.news_like, name='news_like'),
    path('save-profile/', views.save_profile_stats, name='save_profile_stats'),
    path('inbox/', views.inbox, name='inbox'),
    path('messages/<str:username>/', views.conversation, name='conversation'),
    path('messages/<str:username>/send/', views.send_message, name='send_message'),
    path('messages/<str:username>/poll/', views.poll_messages, name='poll_messages'),
    path('api/unread/', views.unread_count, name='unread_count'),
    path('api/find-user/', views.find_user, name='find_user'),
    path('u/<str:username>/', views.public_profile, name='public_profile'),
    path('staff/', views.staff_panel, name='staff_panel'),
    path('staff/premium/<int:user_id>/', views.staff_toggle_premium, name='staff_toggle_premium'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]
