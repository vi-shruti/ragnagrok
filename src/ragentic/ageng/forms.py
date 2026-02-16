from django import forms
from django.contrib.auth.models import User
from .models import Incident, IncidentAction, Runbook


class IncidentForm(forms.ModelForm):
    """Form for creating and editing incidents"""
    
    class Meta:
        model = Incident
        fields = [
            'service', 'summary', 'description', 'incident_type',
            'severity', 'priority', 'affected_component', 'namespace',
            'assigned_owner', 'tags'
        ]
        widgets = {
            'summary': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'service': forms.TextInput(attrs={'class': 'form-control'}),
            'affected_component': forms.TextInput(attrs={'class': 'form-control'}),
            'namespace': forms.TextInput(attrs={'class': 'form-control'}),
            'incident_type': forms.Select(attrs={'class': 'form-select'}),
            'severity': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'assigned_owner': forms.Select(attrs={'class': 'form-select'}),
            'tags': forms.HiddenInput(),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limit assigned_owner to staff users
        self.fields['assigned_owner'].queryset = User.objects.filter(is_staff=True)
        self.fields['assigned_owner'].empty_label = "-- Unassigned --"
        
        # Add help text
        self.fields['service'].help_text = "Name of the affected service or application"
        self.fields['namespace'].help_text = "Kubernetes namespace (if applicable)"
        self.fields['affected_component'].help_text = "Specific component or deployment affected"


class IncidentTriggerForm(forms.Form):
    """Form for triggering agent analysis on incidents"""
    
    QUERY_TYPE_CHOICES = [
        ('full_analysis', 'Full Incident Analysis'),
        ('triage_assessment', 'Triage Assessment'),
        ('log_analysis', 'Log Analysis'),
        ('metric_analysis', 'Metrics Analysis'),
        ('remediation_suggestions', 'Remediation Suggestions'),
        ('impact_assessment', 'Impact Assessment'),
    ]
    
    incident_id = forms.IntegerField(widget=forms.HiddenInput())
    query_type = forms.ChoiceField(
        choices=QUERY_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='full_analysis'
    )
    
    def clean_incident_id(self):
        incident_id = self.cleaned_data['incident_id']
        try:
            Incident.objects.get(pk=incident_id)
        except Incident.DoesNotExist:
            raise forms.ValidationError("Invalid incident ID")
        return incident_id


class IncidentActionForm(forms.ModelForm):
    """Form for adding actions to incidents"""
    
    class Meta:
        model = IncidentAction
        fields = ['action_type', 'description', 'result']
        widgets = {
            'action_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'result': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['result'].required = False
        self.fields['result'].help_text = "Result or outcome of the action (optional)"


class IncidentFilterForm(forms.Form):
    """Form for filtering incidents in list view"""
    
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Incident.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    severity = forms.ChoiceField(
        choices=[('', 'All Severities')] + Incident.SEVERITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    incident_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Incident.INCIDENT_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    service = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Filter by service name...'
        })
    )
    
    assigned_owner = forms.ModelChoiceField(
        queryset=User.objects.filter(is_staff=True),
        required=False,
        empty_label="All Assignees",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search incidents...'
        })
    )


class SlackNotificationForm(forms.Form):
    """Form for sending Slack notifications"""
    
    CHANNEL_CHOICES = [
        ('#incidents', '#incidents'),
        ('#critical-incidents', '#critical-incidents'),
        ('#sre-team', '#sre-team'),
        ('#dev-alerts', '#dev-alerts'),
    ]
    
    NOTIFICATION_TYPE_CHOICES = [
        ('incident_created', 'Incident Created'),
        ('status_update', 'Status Update'),
        ('severity_changed', 'Severity Changed'),
        ('resolution', 'Incident Resolved'),
        ('escalation', 'Escalation'),
    ]
    
    channel = forms.ChoiceField(
        choices=CHANNEL_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    notification_type = forms.ChoiceField(
        choices=NOTIFICATION_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    custom_message = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'form-control',
            'placeholder': 'Additional message (optional)...'
        })
    )


class TicketCreationForm(forms.Form):
    """Form for creating external tickets"""
    
    TICKET_SYSTEM_CHOICES = [
        ('mock', 'Mock System (Demo)'),
        ('jira', 'Jira'),
        ('servicenow', 'ServiceNow'),
        ('github', 'GitHub Issues'),
    ]
    
    ticket_system = forms.ChoiceField(
        choices=TICKET_SYSTEM_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='mock'
    )
    
    priority = forms.ChoiceField(
        choices=Incident.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    additional_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'form-control',
            'placeholder': 'Additional context for the ticket...'
        })
    )
