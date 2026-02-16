from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    Incident, Log, Metric, Ticket, Runbook, 
    IncidentAction, SlackNotification, IncidentTemplate,
    KnowledgeBase
)


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'service', 'severity_badge', 'status_badge', 'incident_type',
        'assigned_owner', 'created_at', 'duration_display', 'actions_link'
    ]
    list_filter = [
        'severity', 'status', 'incident_type', 'created_at', 
        'assigned_owner', 'sla_breach'
    ]
    search_fields = ['service', 'summary', 'affected_component']
    readonly_fields = ['created_at', 'updated_at', 'duration_display']
    raw_id_fields = ['assigned_owner']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('service', 'summary', 'description', 'incident_type')
        }),
        ('Classification', {
            'fields': ('severity', 'status', 'priority')
        }),
        ('Technical Details', {
            'fields': ('affected_component', 'namespace', 'node_name')
        }),
        ('Assignment & Resolution', {
            'fields': ('assigned_owner', 'root_cause', 'resolution_notes', 'resolved_at')
        }),
        ('Metadata', {
            'fields': ('tags', 'external_ticket_id', 'sla_breach')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'duration_display'),
            'classes': ('collapse',)
        })
    )
    
    def severity_badge(self, obj):
        colors = {
            'critical': 'danger',
            'high': 'warning', 
            'medium': 'info',
            'low': 'success'
        }
        color = colors.get(obj.severity, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color, obj.severity.upper()
        )
    severity_badge.short_description = 'Severity'
    
    def status_badge(self, obj):
        colors = {
            'open': 'danger',
            'investigating': 'warning',
            'identified': 'info', 
            'monitoring': 'primary',
            'resolved': 'success',
            'closed': 'secondary'
        }
        color = colors.get(obj.status, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color, obj.status.title()
        )
    status_badge.short_description = 'Status'
    
    def duration_display(self, obj):
        return str(obj.duration)
    duration_display.short_description = 'Duration'
    
    def actions_link(self, obj):
        url = reverse('admin:ageng_incidentaction_changelist')
        return format_html(
            '<a href="{}?incident__id={}">View Actions</a>',
            url, obj.id
        )
    actions_link.short_description = 'Actions'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('assigned_owner')


class LogInline(admin.TabularInline):
    model = Log
    extra = 0
    readonly_fields = ['timestamp', 'created_at']
    fields = ['source', 'log_level', 'message', 'timestamp', 'pod_name', 'namespace']


class MetricInline(admin.TabularInline):
    model = Metric
    extra = 0
    readonly_fields = ['collected_at', 'created_at']
    fields = ['metric_type', 'threshold_breached', 'source', 'collected_at']


class IncidentActionInline(admin.TabularInline):
    model = IncidentAction
    extra = 0
    readonly_fields = ['performed_at', 'performed_by']
    fields = ['action_type', 'description', 'performed_by', 'automation_triggered', 'performed_at']


@admin.register(Log)
class LogAdmin(admin.ModelAdmin):
    list_display = ['incident', 'log_level', 'source', 'message_preview', 'timestamp', 'pod_name']
    list_filter = ['log_level', 'source', 'timestamp', 'namespace']
    search_fields = ['message', 'raw_log', 'pod_name', 'namespace']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['incident']
    
    def message_preview(self, obj):
        return obj.message[:100] + '...' if len(obj.message) > 100 else obj.message
    message_preview.short_description = 'Message'


@admin.register(Metric)
class MetricAdmin(admin.ModelAdmin):
    list_display = ['incident', 'metric_type', 'threshold_breached', 'source', 'collected_at']
    list_filter = ['metric_type', 'threshold_breached', 'source', 'collected_at']
    search_fields = ['incident__service', 'labels']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['incident']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('incident')


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['incident', 'ticket_system', 'ticket_id', 'status', 'created_at']
    list_filter = ['ticket_system', 'status', 'created_at']
    search_fields = ['ticket_id', 'incident__service']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['incident']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('incident')


@admin.register(Runbook)
class RunbookAdmin(admin.ModelAdmin):
    list_display = ['title', 'incident_type', 'automation_available', 'steps_count', 'created_by', 'created_at']
    list_filter = ['incident_type', 'automation_available', 'created_at']
    search_fields = ['title', 'content', 'tags']
    readonly_fields = ['created_at', 'updated_at', 'steps_count']
    raw_id_fields = ['created_by']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'incident_type', 'severity_applicable')
        }),
        ('Content', {
            'fields': ('content', 'steps', 'prerequisites')
        }),
        ('Metadata', {
            'fields': ('estimated_time', 'automation_available', 'tags', 'version')
        }),
        ('Attribution', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(IncidentAction)
class IncidentActionAdmin(admin.ModelAdmin):
    list_display = ['incident', 'action_type', 'description_preview', 'performed_by', 'automation_triggered', 'performed_at']
    list_filter = ['action_type', 'automation_triggered', 'performed_at']
    search_fields = ['description', 'result', 'incident__service']
    readonly_fields = ['performed_at', 'created_at', 'updated_at']
    raw_id_fields = ['incident', 'performed_by']
    
    def description_preview(self, obj):
        return obj.description[:100] + '...' if len(obj.description) > 100 else obj.description
    description_preview.short_description = 'Description'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('incident', 'performed_by')


@admin.register(SlackNotification)
class SlackNotificationAdmin(admin.ModelAdmin):
    list_display = ['incident', 'channel', 'notification_type', 'success', 'sent_at']
    list_filter = ['notification_type', 'success', 'sent_at', 'channel']
    search_fields = ['message_content', 'incident__service', 'channel']
    readonly_fields = ['sent_at', 'created_at', 'updated_at']
    raw_id_fields = ['incident']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('incident')


@admin.register(IncidentTemplate)
class IncidentTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'incident_type', 'default_severity', 'default_priority', 'is_active', 'created_at']
    list_filter = ['incident_type', 'default_severity', 'is_active', 'created_at']
    search_fields = ['name', 'summary_template', 'description_template']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['created_by']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(KnowledgeBase)
class KnowledgeBaseAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'views', 'helpful_votes', 'is_published', 'created_at']
    list_filter = ['is_published', 'created_at', 'incident_types']
    search_fields = ['title', 'content', 'tags']
    readonly_fields = ['views', 'created_at', 'updated_at']
    raw_id_fields = ['author']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('author')


# Customize admin site
admin.site.site_header = "AgEng - Incident Management Admin"
admin.site.site_title = "AgEng Admin"
admin.site.index_title = "Welcome to AgEng Administration"




