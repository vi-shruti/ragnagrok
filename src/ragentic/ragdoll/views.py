import json
import logging
# from typing import Dict, List
# from datetime import datetime

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import models
from django.db.models import Q, Count
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404
from django.template.loader import render_to_string
# from django.utils import timezone
# from django.utils.decorators import method_decorator
# from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from ragdoll.models import (DocumentSource, DocumentSection,
                            QueryLog, ProcessingJob)
from ragdoll.utils.query import RAGQueryProcessor, QuestionTemplates
from ragdoll.utils.ingest import ingest_documentation_task
from ragdoll.utils.embed import generate_embeddings_task, rebuild_vector_index_task

logger = logging.getLogger(__name__)

class RAGDashboardView(TemplateView):
    """
    Main dashboard for the RAG demo system
    """
    template_name = 'ragdoll/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get product type distribution
        product_stats = DocumentSource.objects.values('product_type').annotate(
            count=Count('source_id')
        ).order_by('-count')
        context['product_stats'] = product_stats

        # Get system statistics
        context.update({
            'total_documents': DocumentSource.objects.count(),
            'total_sections': DocumentSection.objects.count(),
            'sections_with_embeddings': DocumentSection.objects.filter(
                embedding__isnull=False
            ).count(),
            'recent_queries': QueryLog.objects.order_by('-created_at')[:5],
            'active_jobs': ProcessingJob.objects.filter(
                status__in=['pending', 'running']
            ).count(),
            'question_templates': QuestionTemplates.get_all_templates(),
            'product_stats': product_stats,
        })
        
        return context

class QueryInterfaceView(TemplateView):
    """
    Main query interface with HTMX integration
    """
    template_name = 'ragdoll/query_interface.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Pre-built questions organized by category
        context['question_templates'] = QuestionTemplates.get_all_templates()
        
        # ALTERNATIVELY:
        # templates = QuestionTemplates.get_all_templates()
        # first_category = next(iter(templates.items()))
        # context.update({
        #     "question_templates": templates,
        #     "first_category": first_category,
        # })

        context['recent_queries'] = QueryLog.objects.order_by('-created_at')[:10]
        
        return context

@require_POST
def process_query_ajax(request):
    """
    Process user query via HTMX and return response
    """
    if request.htmx:
        try:
            # Get query from request
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                query = data.get('query', '').strip()
            else:
                query = request.POST.get('query', '').strip()
            
            if not query:
                template_name = 'ragdoll/partials/query_result.html'
                html = render_to_string(request=request, template_name=template_name, context={'error': 'Query cannot be empty'})
                return HttpResponse(html)
            
            # Get session ID for tracking
            session_id = request.session.session_key
            if not session_id:
                request.session.create()
                session_id = request.session.session_key
            
            # Process query
            processor = RAGQueryProcessor()
            result = processor.process_query(query, session_id=session_id)

            # Prepare response data
            response_data = {
                'query': query,
                'response': result['response'],
                'source': result['source'],
                'processing_time': f"{result['processing_time']:.3f}",
                'retrieved_sections': [],
                'query_id': result.get('query_id', '')
            }
            
            # Add retrieved sections info
            for section_data in result['retrieved_sections']:
                section = section_data['section']
                response_data['retrieved_sections'].append({
                    'title': section.title,
                    'similarity_score': f"{section_data['similarity_score']:.3f}",
                    'content_preview': section_data['content_preview'],
                    'source_path': section.source.file_path,
                    'product_type': section.source.product_type,
                })

            template_name = 'ragdoll/partials/query_result.html'
            html = render_to_string(request=request, template_name=template_name, context={'result': response_data})
            return HttpResponse(html)
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            error_response = {
                'error': 'An error occurred while processing your query. Please try again.',
                'query': query if 'query' in locals() else ''
            }
            
            template_name = 'ragdoll/partials/query_result.html'
            html = render_to_string(request=request, template_name=template_name, context={'error': error_response})
            return HttpResponse(html)

def get_question_suggestions(request):
    """
    Return question suggestions based on category (for HTMX)
    """
    category = request.GET.get('category', 'installation')
    questions = QuestionTemplates.get_all_templates().get(category, [])
    
    return render(request, 'ragdoll/partials/question_suggestions.html', {
        'questions': questions,
        'category': category
    })

@login_required
def start_ingestion(request):
    """
    Start document ingestion task
    """
    if request.method == 'POST':
        try:
            repo_path = request.POST.get('repo_path') or settings.OPENSHIFT_DOCS_REPO_PATH
            patterns = request.POST.getlist('patterns') or settings.OPENSHIFT_DOCS_PATTERNS
            
            # Start Celery task
            task = ingest_documentation_task.delay(repo_path, patterns)
            
            if request.htmx:
                context = {
                    'job_type': 'Document Ingestion',
                    'task_id': task.id,
                    'message': 'Document ingestion started successfully.'
                }
                template_name = 'ragdoll/partials/job_started.html'
                html = render_to_string(request=request, template_name=template_name, context=context)
                return HttpResponse(html)
            
            return JsonResponse({
                'success': True,
                'task_id': task.id,
                'message': 'Document ingestion started successfully.'
            })
            
        except Exception as e:
            logger.error(f"Error starting ingestion: {e}")
            error_msg = 'Failed to start document ingestion.'
            
            if request.htmx:
                template_name = 'ragdoll/partials/job_error.html'
                html = render_to_string(request=request, template_name=template_name, context={'error': error_msg})
                return HttpResponse(html)
            
            return JsonResponse({'success': False, 'error': error_msg}, status=500)
    
    return render(request, 'ragdoll/ingestion_form.html')

@login_required 
def start_embedding_generation(request):
    """
    Start embedding generation task
    """
    if request.method == 'POST':
        try:
            # Start Celery task
            task = generate_embeddings_task.delay()
            
            if request.htmx:
                template_name = 'ragdoll/partials/job_started.html'
                context = {
                    'job_type': 'Embedding Generation',
                    'task_id': task.id,
                    'message': 'Embedding generation started successfully.'
                }
                html = render_to_string(request=request, template_name=template_name, context=context)
                return HttpResponse(html)
            
            return JsonResponse({
                'success': True,
                'task_id': task.id,
                'message': 'Embedding generation started successfully.'
            })
            
        except Exception as e:
            logger.error(f"Error starting embedding generation: {e}")
            error_msg = 'Failed to start embedding generation.'
            
            if request.htmx:
                template_name = 'ragdoll/partials/job_error.html'
                html = render_to_string(request=request, template_name=template_name, context={'error': error_msg})
                return HttpResponse(html)
            
            return JsonResponse({'success': False, 'error': error_msg}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

@login_required
def rebuild_vector_index(request):
    """
    Rebuild FAISS vector index
    """
    if request.method == 'POST':
        try:
            # Start Celery task
            task = rebuild_vector_index_task.delay()
            
            if request.htmx:
                template_name = 'ragdoll/partials/job_started.html'
                context = {
                    'job_type': 'Vector Index Rebuild',
                    'task_id': task.id,
                    'message': 'Vector index rebuild started successfully.'
                }
                html = render_to_string(request=request, template_name=template_name, context=context)
                return HttpResponse(html)
            
            return JsonResponse({
                'success': True,
                'task_id': task.id,
                'message': 'Vector index rebuild started successfully.'
            })
            
        except Exception as e:
            logger.error(f"Error starting vector index rebuild: {e}")
            error_msg = 'Failed to start vector index rebuild.'
            
            if request.htmx:
                template_name = 'ragdoll/partials/job_error.html'
                html = render_to_string(request=request, template_name=template_name, context={'error': error_msg})
                return HttpResponse(html)
            
            return JsonResponse({'success': False, 'error': error_msg}, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

def get_job_status(request, job_id):
    """
    Get status of a processing job (for HTMX polling)
    """
    try:
        job = get_object_or_404(ProcessingJob, job_id=job_id)
        
        context = {
            'job': job,
            'progress_percentage': job.progress_percentage,
            'is_complete': job.status in ['completed', 'failed', 'cancelled']
        }
        
        if request.htmx:
            template_name = 'ragdoll/partials/job_status.html'
            html = render_to_string(request=request, template_name=template_name, context=context)
            return HttpResponse(html)
        
        return JsonResponse({
            'status': job.status,
            'progress': job.progress_percentage,
            'processed_items': job.processed_items,
            'total_items': job.total_items,
            'is_complete': context['is_complete']
        })
        
    except ProcessingJob.DoesNotExist:
        return JsonResponse({'error': 'Job not found'}, status=404)

class DocumentBrowserView(TemplateView):
    """
    Browse ingested documents and sections
    """
    template_name = 'ragdoll/document_browser.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get query parameters
        search_query = self.request.GET.get('search', '')
        product_type = self.request.GET.get('product_type', '')
        content_type = self.request.GET.get('content_type', '')
        
        # Build queryset
        sources = DocumentSource.objects.select_related().prefetch_related('sections')
        
        if search_query:
            sources = sources.filter(
                Q(file_name__icontains=search_query) |
                Q(file_path__icontains=search_query)
            )
        
        if product_type:
            sources = sources.filter(product_type=product_type)
            
        if content_type:
            sources = sources.filter(content_type=content_type)
        
        # Pagination
        paginator = Paginator(sources, 20)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        context.update({
            'page_obj': page_obj,
            'search_query': search_query,
            'product_type': product_type,
            'content_type': content_type,
            'product_types': DocumentSource.objects.values_list(
                'product_type', flat=True
            ).distinct(),
            'content_types': DocumentSource.objects.values_list(
                'content_type', flat=True
            ).distinct(),
        })
        
        return context

def document_detail(request, source_id):
    """
    Show details of a specific document
    """
    source = get_object_or_404(DocumentSource, source_id=source_id)
    sections = source.sections.order_by('section_order')
    
    context = {
        'source': source,
        'sections': sections,
        'sections_with_embeddings': sections.filter(embedding__isnull=False).count(),
    }
    
    return render(request, 'ragdoll/document_detail.html', context)

class QueryHistoryView(TemplateView):
    """
    View query history and analytics
    """
    template_name = 'ragdoll/query_history.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get recent queries
        queries = QueryLog.objects.select_related().order_by('-created_at')
        
        # Add filters
        search_query = self.request.GET.get('search', '')
        if search_query:
            queries = queries.filter(
                Q(query_text__icontains=search_query) |
                Q(response_text__icontains=search_query)
            )
        
        # Pagination
        paginator = Paginator(queries, 25)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Analytics
        total_queries = QueryLog.objects.count()
        avg_response_time = QueryLog.objects.filter(
            response_time__isnull=False
        ).aggregate(
            avg_time=models.Avg('response_time')
        )['avg_time'] or 0
        
        context.update({
            'page_obj': page_obj,
            'search_query': search_query,
            'total_queries': total_queries,
            'avg_response_time': f"{avg_response_time:.3f}",
        })
        
        return context

def query_detail(request, query_id):
    """
    Show details of a specific query
    """
    query_log = get_object_or_404(QueryLog, query_id=query_id)
    results = query_log.queryresult_set.select_related('section__source').order_by('rank')
    
    context = {
        'query_log': query_log,
        'results': results,
    }
    
    return render(request, 'ragdoll/query_detail.html', context)

# API Views (if using Django REST Framework)
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

class QueryAPIView(APIView):
    """
    API endpoint for processing queries
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        query = request.data.get('query', '').strip()
        
        if not query:
            return Response(
                {'error': 'Query cannot be empty'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            processor = RAGQueryProcessor()
            result = processor.process_query(
                query, 
                session_id=request.session.session_key
            )
            
            return Response({
                'query': query,
                'response': result['response'],
                'source': result['source'],
                'processing_time': result['processing_time'],
                'retrieved_sections_count': len(result['retrieved_sections']),
                'query_id': result.get('query_id', '')
            })
            
        except Exception as e:
            logger.error(f"API query error: {e}")
            return Response(
                {'error': 'Failed to process query'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class SystemStatusAPIView(APIView):
    """
    API endpoint for system status
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            status_data = {
                'documents': {
                    'total_sources': DocumentSource.objects.count(),
                    'total_sections': DocumentSection.objects.count(),
                    'sections_with_embeddings': DocumentSection.objects.filter(
                        embedding__isnull=False
                    ).count(),
                },
                'queries': {
                    'total_queries': QueryLog.objects.count(),
                    'recent_queries': QueryLog.objects.count() if QueryLog.objects.exists() else 0,
                },
                'jobs': {
                    'active_jobs': ProcessingJob.objects.filter(
                        status__in=['pending', 'running']
                    ).count(),
                    'completed_jobs': ProcessingJob.objects.filter(
                        status='completed'
                    ).count(),
                    'failed_jobs': ProcessingJob.objects.filter(
                        status='failed'
                    ).count(),
                }
            }
            
            return Response(status_data)
            
        except Exception as e:
            logger.error(f"System status error: {e}")
            return Response(
                {'error': 'Failed to get system status'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )