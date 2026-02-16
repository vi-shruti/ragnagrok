from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django_htmx.http import HttpResponseClientRedirect

import json
import logging
from datetime import datetime, timedelta

from ageng.models import (
    Incident, Log, Metric, Ticket, Runbook, 
    IncidentAction, SlackNotification, IncidentTemplate
)
from ageng.tasks import (
    process_incident_task, 
    send_slack_notification_task,
    create_ticket_task,
    analyze_incident_logs_task
)
from ageng.forms import IncidentForm, IncidentTriggerForm

logger = logging.getLogger(__name__)


@login_required
def dashboard(request):
    """Main dashboard view showing incident overview"""
    
    # Get current active incidents
    active_incidents = Incident.objects.filter(
        status__in=['open', 'investigating', 'identified', 'monitoring']
    ).select_related('assigned_owner')
    
    # Get recent resolved incidents
    recent_resolved = Incident.objects.filter(
        status='resolved',
        resolved_at__gte=timezone.now() - timedelta(days=7)
    ).select_related('assigned_owner')
    
    # Statistics
    stats = {
        'total_active': active_incidents.count(),
        'critical_count': active_incidents.filter(severity='critical').count(),
        'high_count': active_incidents.filter(severity='high').count(),
        'unassigned_count': active_incidents.filter(assigned_owner__isnull=True).count(),
        'resolved_this_week': recent_resolved.count(),
    }
    
    # Group incidents by severity for charts
    severity_breakdown = active_incidents.values('severity').annotate(
        count=Count('id')
    ).order_by('severity')
    
    context = {
        'active_incidents': active_incidents[:10],  # Latest 10
        'recent_resolved': recent_resolved[:5],     # Latest 5
        'stats': stats,
        'severity_breakdown': list(severity_breakdown),
    }
    
    return render(request, 'ageng/dashboard.html', context)


@login_required
def incident_list(request):
    """List all incidents with filtering and pagination"""
    
    incidents = Incident.objects.select_related('assigned_owner').all()
    
    # Filtering
    status_filter = request.GET.get('status')
    severity_filter = request.GET.get('severity')
    service_filter = request.GET.get('service')
    search_query = request.GET.get('q')
    
    if status_filter:
        incidents = incidents.filter(status=status_filter)
    
    if severity_filter:
        incidents = incidents.filter(severity=severity_filter)
    
    if service_filter:
        incidents = incidents.filter(service__icontains=service_filter)
    
    if search_query:
        incidents = incidents.filter(
            Q(summary__icontains=search_query) |
            Q(service__icontains=search_query) |
            Q(affected_component__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(incidents, 25)  # 25 incidents per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get unique services for filter dropdown
    services = Incident.objects.values_list('service', flat=True).distinct()
    
    context = {
        'page_obj': page_obj,
        'services': services,
        'current_filters': {
            'status': status_filter,
            'severity': severity_filter,
            'service': service_filter,
            'search': search_query,
        },
        'status_choices': Incident.STATUS_CHOICES,
        'severity_choices': Incident.SEVERITY_CHOICES,
    }
    
    return render(request, 'ageng/incident_list.html', context)


@login_required
def incident_detail(request, pk):
    """Detailed view of a specific incident"""
    
    incident = get_object_or_404(Incident, pk=pk)
    
    # Get related data
    logs = incident.logs.all()[:50]  # Latest 50 logs
    metrics = incident.metrics.all()[:10]  # Latest 10 metric snapshots
    actions = incident.actions.select_related('performed_by').all()[:20]
    tickets = incident.tickets.all()
    slack_notifications = incident.slack_notifications.all()[:10]
    
    # Get suggested runbooks
    suggested_runbooks = Runbook.objects.filter(
        incident_type=incident.incident_type
    ).order_by('-automation_available', 'title')[:5]
    
    context = {
        'incident': incident,
        'logs': logs,
        'metrics': metrics,
        'actions': actions,
        'tickets': tickets,
        'slack_notifications': slack_notifications,
        'suggested_runbooks': suggested_runbooks,
    }
    
    return render(request, 'ageng/incident_detail.html', context)


@login_required
@require_http_methods(["POST"])
def trigger_agent_analysis(request):
    """Trigger the incident mitigation agent via HTMX"""
    
    try:
        data = json.loads(request.body)
        incident_id = data.get('incident_id')
        query_type = data.get('query_type', 'full_analysis')
        
        if not incident_id:
            return JsonResponse({'error': 'Incident ID required'}, status=400)
        
        incident = get_object_or_404(Incident, pk=incident_id)
        
        # Create action record
        action = IncidentAction.objects.create(
            incident=incident,
            action_type='investigation',
            description=f'Agent analysis triggered: {query_type}',
            performed_by=request.user,
            automation_triggered=True,
            metadata={'query_type': query_type}
        )
        
        # Trigger async task
        task_result = process_incident_task.delay(
            incident_id=incident_id,
            query_type=query_type,
            user_id=request.user.id
        )
        
        # Return HTMX response
        if request.htmx:
            context = {
                'task_id': task_result.id,
                'incident': incident,
                'action': action,
                'query_type': query_type,
            }
            return render(request, 'ageng/partials/analysis_triggered.html', context)
        
        return JsonResponse({
            'status': 'success',
            'task_id': task_result.id,
            'message': 'Agent analysis started'
        })
        
    except Exception as e:
        logger.error(f'Error triggering agent analysis: {str(e)}')
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def check_analysis_status(request, task_id):
    """Check the status of agent analysis task"""
    
    from celery.result import AsyncResult
    
    result = AsyncResult(task_id)
    
    if result.ready():
        if result.successful():
            task_result = result.get()
            
            if request.htmx:
                context = {
                    'analysis_result': task_result,
                    'completed': True,
                }
                return render(request, 'ageng/partials/analysis_result.html', context)
            
            return JsonResponse({
                'status': 'completed',
                'result': task_result
            })
        else:
            return JsonResponse({
                'status': 'failed',
                'error': str(result.info)
            })
    
    # Still processing
    if request.htmx:
        return render(request, 'ageng/partials/analysis_processing.html', {
            'task_id': task_id
        })
    
    return JsonResponse({'status': 'processing'})


@login_required
@require_http_methods(["POST"])
def create_ticket(request, incident_id):
    """Create external ticket for incident"""
    
    incident = get_object_or_404(Incident, pk=incident_id)
    
    try:
        data = json.loads(request.body)
        ticket_system = data.get('ticket_system', 'mock')
        
        # Create action record
        action = IncidentAction.objects.create(
            incident=incident,
            action_type='escalation',
            description=f'Creating ticket in {ticket_system}',
            performed_by=request.user,
            automation_triggered=True
        )
        
        # Trigger async ticket creation
        task_result = create_ticket_task.delay(
            incident_id=incident_id,
            ticket_system=ticket_system,
            user_id=request.user.id
        )
        
        if request.htmx:
            context = {
                'incident': incident,
                'action': action,
                'task_id': task_result.id,
            }
            return render(request, 'ageng/partials/ticket_creating.html', context)
        
        return JsonResponse({
            'status': 'success',
            'task_id': task_result.id,
            'message': 'Ticket creation initiated'
        })
        
    except Exception as e:
        logger.error(f'Error creating ticket: {str(e)}')
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def send_slack_notification(request, incident_id):
    """Send Slack notification for incident"""
    
    incident = get_object_or_404(Incident, pk=incident_id)
    
    try:
        data = json.loads(request.body)
        channel = data.get('channel', '#incidents')
        notification_type = data.get('type', 'status_update')
        custom_message = data.get('message', '')
        
        # Create action record
        action = IncidentAction.objects.create(
            incident=incident,
            action_type='communication',
            description=f'Sending Slack notification to {channel}',
            performed_by=request.user,
            automation_triggered=True,
            metadata={
                'channel': channel,
                'notification_type': notification_type
            }
        )
        
        # Trigger async Slack notification
        task_result = send_slack_notification_task.delay(
            incident_id=incident_id,
            channel=channel,
            notification_type=notification_type,
            custom_message=custom_message,
            user_id=request.user.id
        )
        
        if request.htmx:
            context = {
                'incident': incident,
                'action': action,
                'channel': channel,
                'task_id': task_result.id,
            }
            return render(request, 'ageng/partials/slack_sending.html', context)
        
        return JsonResponse({
            'status': 'success',
            'task_id': task_result.id,
            'message': f'Slack notification sent to {channel}'
        })
        
    except Exception as e:
        logger.error(f'Error sending Slack notification: {str(e)}')
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def update_incident_status(request, incident_id):
    """Update incident status via HTMX"""
    
    incident = get_object_or_404(Incident, pk=incident_id)
    
    try:
        data = json.loads(request.body)
        new_status = data.get('status')
        
        if new_status not in dict(Incident.STATUS_CHOICES):
            return JsonResponse({'error': 'Invalid status'}, status=400)
        
        old_status = incident.status
        incident.status = new_status
        
        # Set resolved timestamp if resolving
        if new_status == 'resolved' and old_status != 'resolved':
            incident.resolved_at = timezone.now()
        
        incident.save()
        
        # Create action record
        IncidentAction.objects.create(
            incident=incident,
            action_type='resolution' if new_status == 'resolved' else 'investigation',
            description=f'Status changed from {old_status} to {new_status}',
            performed_by=request.user,
            result=f'Incident status updated to {new_status}'
        )
        
        if request.htmx:
            context = {
                'incident': incident,
                'status_updated': True,
                'old_status': old_status,
                'new_status': new_status,
            }
            return render(request, 'ageng/partials/status_updated.html', context)
        
        return JsonResponse({
            'status': 'success',
            'message': f'Status updated to {new_status}'
        })
        
    except Exception as e:
        logger.error(f'Error updating incident status: {str(e)}')
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def runbook_detail(request, pk):
    """Display runbook details"""
    
    runbook = get_object_or_404(Runbook, pk=pk)
    
    context = {
        'runbook': runbook,
    }
    
    return render(request, 'ageng/runbook_detail.html', context)


@login_required
def runbook_list(request):
    """List all runbooks"""
    
    runbooks = Runbook.objects.select_related('created_by').all()
    
    # Filter by incident type if provided
    incident_type_filter = request.GET.get('incident_type')
    if incident_type_filter:
        runbooks = runbooks.filter(incident_type=incident_type_filter)
    
    context = {
        'runbooks': runbooks,
        'incident_types': Incident.INCIDENT_TYPE_CHOICES,
        'current_filter': incident_type_filter,
    }
    
    return render(request, 'ageng/runbook_list.html', context)


@login_required
def api_incident_queries(request):
    """API endpoint for pre-built incident queries dropdown"""
    
    queries = [
        {
            'id': 'full_analysis',
            'title': 'Full Incident Analysis',
            'description': 'Comprehensive analysis with root cause and next steps'
        },
        {
            'id': 'triage_assessment',
            'title': 'Triage Assessment',
            'description': 'Quick triage with severity and priority recommendations'
        },
        {
            'id': 'log_analysis',
            'title': 'Log Analysis',
            'description': 'Deep dive into logs and error patterns'
        },
        {
            'id': 'metric_analysis',
            'title': 'Metrics Analysis',
            'description': 'Analyze performance metrics and trends'
        },
        {
            'id': 'remediation_suggestions',
            'title': 'Remediation Suggestions',
            'description': 'Get specific remediation steps and runbooks'
        },
        {
            'id': 'impact_assessment',
            'title': 'Impact Assessment',
            'description': 'Assess business and technical impact'
        },
    ]
    
    return JsonResponse({'queries': queries})


# Health check endpoints
@require_http_methods(["GET"])
def health_check(request):
    """Health check endpoint"""
    return JsonResponse({'status': 'healthy', 'timestamp': timezone.now().isoformat()})


@require_http_methods(["GET"])
def agent_health(request):
    """Check agent system health"""
    
    try:
        # Check Celery workers
        from celery import current_app
        inspect = current_app.control.inspect()
        stats = inspect.stats()
        
        # Check Redis connectivity
        from django.core.cache import cache
        cache.set('health_check', 'ok', 10)
        redis_ok = cache.get('health_check') == 'ok'
        
        # Check database connectivity
        db_ok = Incident.objects.exists() or True  # Will raise exception if DB is down
        
        health_status = {
            'status': 'healthy' if all([stats, redis_ok, db_ok]) else 'degraded',
            'celery_workers': len(stats) if stats else 0,
            'redis_connected': redis_ok,
            'database_connected': db_ok,
            'timestamp': timezone.now().isoformat()
        }
        
        return JsonResponse(health_status)
        
    except Exception as e:
        return JsonResponse({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        }, status=503)
