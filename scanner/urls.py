from django.urls import path
from . import views

app_name = 'scanner'

urlpatterns = [
    # This now corresponds to the '/dashboard/' URL
    path('', views.home, name='home'),
    path('profile/', views.profile, name='profile'),
    path('mystery-arena/', views.mystery_arena, name='mystery_arena'), # The arena page itself
    path('mystery-arena/packet-sniper/', views.packet_sniper, name='packet_sniper'),
    path('scan/', views.scanner_page, name='scanner'),
    path('dashboard/', views.home, name='home'), # This is a duplicate of '', but acceptable
    path('network-info/', views.network_info_view, name='networkinfo'),
    path('api/scan', views.api_scan, name='api_scan'),
    path('chatbot/', views.chatbot, name='chatbot'),
    path('api/chat', views.api_chat, name='api_chat'),
    path('api/save-score/', views.save_score, name='save_score'),
    path('history/', views.history, name='history'),
    path('history/<int:scan_id>/', views.scan_detail, name='scan_detail'),
    path('report/<int:scan_id>/', views.report, name='report'),
    path('about/', views.about, name='about'),
    path('tips/', views.tips, name='tips'),
    path('contact/', views.contact, name='contact'),
]
