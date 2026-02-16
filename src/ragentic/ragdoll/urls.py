from django.urls import path    # , include
from ragdoll import views

app_name = 'rag'

urlpatterns = [
    # Main views
    path('', views.RAGDashboardView.as_view(), name='dashboard'),
    path('query/', views.QueryInterfaceView.as_view(), name='query_interface'),
    path('documents/', views.DocumentBrowserView.as_view(), name='document_browser'),
    path('documents/<uuid:source_id>/', views.document_detail, name='document_detail'),
    path('history/', views.QueryHistoryView.as_view(), name='query_history'),
    path('history/<uuid:query_id>/', views.query_detail, name='query_detail'),
    
    # AJAX/HTMX endpoints
    path('ajax/query/', views.process_query_ajax, name='process_query_ajax'),
    path('ajax/questions/', views.get_question_suggestions, name='get_question_suggestions'),
    path('ajax/job/<uuid:job_id>/status/', views.get_job_status, name='get_job_status'),
    
    # Admin operations
    path('admin/ingest/', views.start_ingestion, name='start_ingestion'),
    path('admin/embed/', views.start_embedding_generation, name='start_embedding_generation'),
    path('admin/reindex/', views.rebuild_vector_index, name='rebuild_vector_index'),
    
    # API endpoints (if using Django REST Framework)
    path('api/query/', views.QueryAPIView.as_view(), name='api_query'),
    path('api/status/', views.SystemStatusAPIView.as_view(), name='api_status'),
]