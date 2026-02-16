"""
Incident Management System
Comprehensive incident mitigation assistant for OpenShift/Kubernetes environments
"""

from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
import json


class BaseTimestampedModel(models.Model):
    """Abstract base model with timestamp fields"""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True


# class Incident(models.Model):
#     service = models.CharField(max_length=100)
#     summary = models.TextField()
#     severity = models.CharField(max_length=20)
#     status = models.CharField(max_length=20, default="open")
#     created_at = models.DateTimeField(auto_now_add=True)

class Incident(BaseTimestampedModel):
    """Main incident model representing a cluster/service issue"""
    
    SEVERITY_CHOICES = [
        ('critical', 'Critical (SEV0)'),
        ('high', 'High (SEV1)'),
        ('medium', 'Medium (SEV2)'),
        ('low', 'Low (SEV3)'),
    ]
    
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('investigating', 'Investigating'),
        ('identified', 'Identified'),
        ('monitoring', 'Monitoring'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    PRIORITY_CHOICES = [
        ('p0', 'P0 - Drop Everything'),
        ('p1', 'P1 - High Priority'),
        ('p2', 'P2 - Medium Priority'),
        ('p3', 'P3 - Low Priority'),
    ]
    
    INCIDENT_TYPE_CHOICES = [
        ('crashloopbackoff', 'CrashLoopBackOff'),
        ('oomkilled', 'OOMKilled'),
        ('high_cpu', 'High CPU Usage'),
        ('disk_pressure', 'Disk Pressure'),
        ('failed_deployment', 'Failed Deployment'),
        ('network_issue', 'Network Issue'),
        ('storage_issue', 'Storage Issue'),
        ('security_breach', 'Security Breach'),
        ('performance_degradation', 'Performance Degradation'),
        ('service_unavailable', 'Service Unavailable'),
        ('configuration_error', 'Configuration Error'),
        ('other', 'Other'),
    ]
    
    # Basic incident information
    service = models.CharField(max_length=100, help_text="Affected service name")
    summary = models.TextField(help_text="Brief incident summary")
    description = models.TextField(blank=True, null=True, help_text="Detailed incident description")
    
    # Classification
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='p2')
    incident_type = models.CharField(max_length=50, choices=INCIDENT_TYPE_CHOICES)
    
    # Technical details
    affected_component = models.CharField(max_length=200, help_text="Component/service affected")
    namespace = models.CharField(max_length=100, blank=True, null=True, help_text="Kubernetes namespace")
    node_name = models.CharField(max_length=100, blank=True, null=True, help_text="Affected node")
    
    # Assignment and resolution
    assigned_owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_incidents')
    root_cause = models.TextField(blank=True, null=True, help_text="Root cause analysis")
    resolution_notes = models.TextField(blank=True, null=True, help_text="Resolution details")
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    tags = models.JSONField(default=list, help_text="Flexible tagging system")
    external_ticket_id = models.CharField(max_length=100, blank=True, null=True, help_text="External ticket system ID")
    sla_breach = models.BooleanField(default=False, help_text="Whether SLA was breached")
    
    # Computed fields
    @property
    def duration(self):
        """Calculate incident duration"""
        end_time = self.resolved_at or timezone.now()
        return end_time - self.created_at
    
    @property
    def is_active(self):
        """Check if incident is still active"""
        return self.status not in ['resolved', 'closed']
    
    @property
    def severity_color(self):
        """Return color code for severity"""
        colors = {
            'critical': '#FF0000',
            'high': '#FF8800',
            'medium': '#FFAA00',
            'low': '#00AA00',
        }
        return colors.get(self.severity, '#666666')
    
    def __str__(self):
        return f"[{self.severity.upper()}] {self.service}: {self.summary[:50]}"
    
    def get_absolute_url(self):
        return reverse('ageng:incident_detail', kwargs={'pk': self.pk})
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'severity']),
            models.Index(fields=['service', 'created_at']),
            models.Index(fields=['incident_type']),
        ]


# class Log(models.Model):
#     incident = models.ForeignKey(Incident, on_delete=models.CASCADE)
#     message = models.TextField()

class Log(BaseTimestampedModel):
    """Log entries associated with incidents"""
    
    LOG_LEVEL_CHOICES = [
        ('debug', 'Debug'),
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
        ('fatal', 'Fatal'),
    ]
    
    SOURCE_CHOICES = [
        ('kubectl', 'kubectl logs'),
        ('application', 'Application logs'),
        ('system', 'System logs'),
        ('audit', 'Audit logs'),
        ('event', 'Kubernetes events'),
        ('prometheus', 'Prometheus logs'),
    ]
    
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='logs')
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='kubectl')
    log_level = models.CharField(max_length=20, choices=LOG_LEVEL_CHOICES, default='info')
    message = models.TextField(help_text="Log message summary")
    raw_log = models.TextField(help_text="Full raw log content")
    timestamp = models.DateTimeField(help_text="Log timestamp from source")
    
    # Kubernetes-specific fields
    node_name = models.CharField(max_length=100, blank=True, null=True)
    pod_name = models.CharField(max_length=100, blank=True, null=True)
    namespace = models.CharField(max_length=100, blank=True, null=True)
    container_name = models.CharField(max_length=100, blank=True, null=True)
    
    def __str__(self):
        return f"{self.timestamp} [{self.log_level.upper()}] {self.message[:50]}"
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['incident', 'timestamp']),
            models.Index(fields=['log_level']),
            models.Index(fields=['pod_name', 'namespace']),
        ]



# class Metric(models.Model):
#     incident = models.ForeignKey(Incident, on_delete=models.CASCADE)
#     snapshot = models.JSONField()

class Metric(BaseTimestampedModel):
    """Metrics snapshots associated with incidents"""
    
    METRIC_TYPE_CHOICES = [
        ('cpu', 'CPU Usage'),
        ('memory', 'Memory Usage'),
        ('disk', 'Disk Usage'),
        ('network', 'Network I/O'),
        ('latency', 'Response Latency'),
        ('throughput', 'Request Throughput'),
        ('error_rate', 'Error Rate'),
        ('custom', 'Custom Metric'),
    ]
    
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='metrics')
    metric_type = models.CharField(max_length=50, choices=METRIC_TYPE_CHOICES)
    snapshot = models.JSONField(help_text="Time-series data points as array")
    collected_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=100, default='prometheus', help_text="Metric collection source")
    labels = models.JSONField(default=dict, help_text="Metric labels/tags")
    threshold_breached = models.BooleanField(default=False, help_text="Whether metric exceeded threshold")
    
    def __str__(self):
        return f"{self.metric_type} metrics for {self.incident.service}"
    
    @property
    def latest_value(self):
        """Get the latest metric value"""
        if isinstance(self.snapshot, list) and self.snapshot:
            return self.snapshot[-1]
        return None
    
    class Meta:
        ordering = ['-collected_at']
        indexes = [
            models.Index(fields=['incident', 'metric_type']),
            models.Index(fields=['threshold_breached']),
        ]

# class Ticket(models.Model):
#     incident = models.ForeignKey(Incident, on_delete=models.CASCADE)
#     ticket_url = models.CharField(max_length=200)
#     created_at = models.DateTimeField(auto_now_add=True)

class Ticket(BaseTimestampedModel):
    """External ticket system integration"""
    
    TICKET_SYSTEM_CHOICES = [
        ('jira', 'Jira'),
        ('servicenow', 'ServiceNow'),
        ('github', 'GitHub Issues'),
        ('linear', 'Linear'),
        ('mock', 'Mock System'),
    ]
    
    TICKET_STATUS_CHOICES = [
        ('created', 'Created'),
        ('in_progress', 'In Progress'),
        ('pending', 'Pending'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='tickets')
    ticket_system = models.CharField(max_length=50, choices=TICKET_SYSTEM_CHOICES, default='mock')
    ticket_id = models.CharField(max_length=100, help_text="External ticket ID")
    ticket_url = models.URLField(help_text="Link to external ticket")
    status = models.CharField(max_length=20, choices=TICKET_STATUS_CHOICES, default='created')
    
    def __str__(self):
        return f"{self.ticket_system.upper()}-{self.ticket_id}"
    
    class Meta:
        unique_together = ['ticket_system', 'ticket_id']
        indexes = [
            models.Index(fields=['incident']),
            models.Index(fields=['ticket_system', 'status']),
        ]


class Runbook(BaseTimestampedModel):
    """Reusable remediation procedures"""
    
    title = models.CharField(max_length=200, help_text="Runbook title")
    incident_type = models.CharField(max_length=50, choices=Incident.INCIDENT_TYPE_CHOICES)
    severity_applicable = models.CharField(
        max_length=20, 
        choices=Incident.SEVERITY_CHOICES, 
        blank=True, 
        null=True,
        help_text="Applicable severity level (optional)"
    )
    content = models.TextField(help_text="Markdown content of the runbook")
    steps = models.JSONField(help_text="Structured remediation steps")
    prerequisites = models.TextField(blank=True, null=True, help_text="Prerequisites before execution")
    estimated_time = models.DurationField(
        blank=True, 
        null=True, 
        help_text="Estimated execution time"
    )
    automation_available = models.BooleanField(default=False, help_text="Can be automated")
    tags = models.JSONField(default=list, help_text="Tags for categorization")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    version = models.IntegerField(default=1, help_text="Runbook version")
    
    def __str__(self):
        return f"{self.title} (v{self.version})"
    
    @property
    def steps_count(self):
        """Count of remediation steps"""
        if isinstance(self.steps, list):
            return len(self.steps)
        return 0
    
    class Meta:
        ordering = ['incident_type', 'title']
        indexes = [
            models.Index(fields=['incident_type', 'severity_applicable']),
            models.Index(fields=['automation_available']),
        ]


class IncidentAction(BaseTimestampedModel):
    """Audit trail of actions taken during incident response"""
    
    ACTION_TYPE_CHOICES = [
        ('triage', 'Incident Triage'),
        ('investigation', 'Investigation'),
        ('containment', 'Containment'),
        ('remediation', 'Remediation'),
        ('communication', 'Communication'),
        ('escalation', 'Escalation'),
        ('resolution', 'Resolution'),
        ('post_mortem', 'Post-mortem'),
    ]
    
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='actions')
    action_type = models.CharField(max_length=50, choices=ACTION_TYPE_CHOICES)
    description = models.TextField(help_text="Description of action taken")
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    performed_at = models.DateTimeField(auto_now_add=True)
    automation_triggered = models.BooleanField(default=False, help_text="Was this automated?")
    result = models.TextField(blank=True, null=True, help_text="Result of the action")
    metadata = models.JSONField(default=dict, help_text="Additional action metadata")
    
    def __str__(self):
        return f"{self.action_type}: {self.description[:50]}"
    
    class Meta:
        ordering = ['-performed_at']
        indexes = [
            models.Index(fields=['incident', 'performed_at']),
            models.Index(fields=['action_type']),
            models.Index(fields=['automation_triggered']),
        ]


class SlackNotification(BaseTimestampedModel):
    """Slack notification tracking"""
    
    NOTIFICATION_TYPE_CHOICES = [
        ('incident_created', 'Incident Created'),
        ('severity_changed', 'Severity Changed'),
        ('status_update', 'Status Update'),
        ('resolution', 'Incident Resolved'),
        ('escalation', 'Escalation'),
        ('reminder', 'Reminder'),
    ]
    
    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name='slack_notifications')
    channel = models.CharField(max_length=100, help_text="Slack channel name")
    message_ts = models.CharField(max_length=50, help_text="Slack message timestamp")
    message_content = models.TextField(help_text="Message content sent")
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPE_CHOICES)
    sent_at = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True, null=True, help_text="Error message if failed")
    
    def __str__(self):
        return f"Slack: {self.notification_type} to #{self.channel}"
    
    class Meta:
        ordering = ['-sent_at']
        indexes = [
            models.Index(fields=['incident', 'sent_at']),
            models.Index(fields=['success']),
        ]


# Additional utility models

class IncidentTemplate(BaseTimestampedModel):
    """Templates for quick incident creation"""
    
    name = models.CharField(max_length=200, help_text="Template name")
    incident_type = models.CharField(max_length=50, choices=Incident.INCIDENT_TYPE_CHOICES)
    summary_template = models.TextField(help_text="Summary template with placeholders")
    description_template = models.TextField(help_text="Description template")
    default_severity = models.CharField(max_length=20, choices=Incident.SEVERITY_CHOICES)
    default_priority = models.CharField(max_length=20, choices=Incident.PRIORITY_CHOICES)
    suggested_runbooks = models.ManyToManyField(Runbook, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Template: {self.name}"
    
    class Meta:
        ordering = ['name']


class KnowledgeBase(BaseTimestampedModel):
    """Knowledge base articles for incident resolution"""
    
    title = models.CharField(max_length=200)
    content = models.TextField(help_text="Markdown content")
    incident_types = models.JSONField(default=list, help_text="Applicable incident types")
    tags = models.JSONField(default=list)
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    views = models.IntegerField(default=0)
    helpful_votes = models.IntegerField(default=0)
    is_published = models.BooleanField(default=True)
    
    def __str__(self):
        return self.title
    
    class Meta:
        ordering = ['-helpful_votes', '-views']



