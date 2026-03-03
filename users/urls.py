from django.urls import path
from . import views


urlpatterns = [
    # Agent Management URLs (Admin only)
    path('', views.agent_list, name='agent_list'),
    path('create/', views.agent_create, name='agent_create'),
    path('<int:pk>/edit/', views.agent_edit, name='agent_edit'),
    path('<int:pk>/delete/', views.agent_delete, name='agent_delete'),
]
