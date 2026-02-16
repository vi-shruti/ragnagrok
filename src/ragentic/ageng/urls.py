from django.urls import path
from ageng import views

app_name = 'ageng'

urlpatterns = [
    # Dashboard and main views
    path('', views.dashboard, name='dashboard'),
    path('incidents/', views.incident_list, name='incident_list'),
    path('incidents/<int:pk>/', views.incident_detail, name='incident_detail'),
    
    # Agent actions (HTMX endpoints)
    path('api/trigger-analysis/', views.trigger_agent_analysis, name='trigger_analysis'),
    path('api/analysis-status/<str:task_id>/', views.check_analysis_status, name='analysis_status'),
    path('api/incidents/<int:incident_id>/create-ticket/', views.create_ticket, name='create_ticket'),
    path('api/incidents/<int:incident_id>/slack-notify/', views.send_slack_notification, name='slack_notify'),
    path('api/incidents/<int:incident_id>/update-status/', views.update_incident_status, name='update_status'),
    
    # Runbooks
    path('runbooks/', views.runbook_list, name='runbook_list'),
    path('runbooks/<int:pk>/', views.runbook_detail, name='runbook_detail'),
    
    # API endpoints
    path('api/incident-queries/', views.api_incident_queries, name='api_incident_queries'),
    
    # Health checks
    path('health/', views.health_check, name='health_check'),
    path('health/agent/', views.agent_health, name='agent_health'),
]