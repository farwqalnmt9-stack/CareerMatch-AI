from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('analyze/', views.analyze, name='analyze'),
    path('analysis/<int:pk>/', views.analysis_detail, name='analysis_detail'),
    path('language/<str:code>/', views.language_switch, name='language_switch'),
]
