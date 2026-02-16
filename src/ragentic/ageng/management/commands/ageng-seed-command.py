"""
Management command to seed the database with sample incidents, logs, and metrics
Enhanced version of the original seed_incidents.py file
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
import json
import random

from ageng.models import (
    Incident, Log, Metric, Runbook, IncidentTemplate, 
    KnowledgeBase, IncidentAction
)


class Command(BaseCommand):
    help = "Seed the database with comprehensive sample incidents, logs, metrics, and runbooks"

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before seeding',
        )
        parser.add_argument(
            '--incidents',
            type=int,
            default=15,
            help='Number of incidents to create (default: 15)',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            Incident.objects.all().delete()
            Log.objects.all().delete()
            Metric.objects.all().delete()
            Runbook.objects.all().delete()
            IncidentTemplate.objects.all().delete()
            KnowledgeBase.objects.all().delete()
            
        # Get or create a default user
        user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@company.com',
                'first_name': 'System',
                'last_name': 'Administrator'
            }
        )
        if created:
            user.set_password('admin123')
            user.is_staff = True
            user.is_superuser = True
            user.save()
        
        self.stdout.write('Creating runbooks...')
        self.create_runbooks(user)
        
        self.stdout.write('Creating incident templates...')
        self.create_incident_templates(user)
        
        self.stdout.write('Creating knowledge base articles...')
        self.create_knowledge_base(user)
        
        self.stdout.write(f'Creating {options["incidents"]} incidents...')
        self.create_incidents(options['incidents'], user)
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully seeded database with sample data!')
        )

    def create_incidents(self, count, user):
        """Create sample incidents with logs and metrics"""
        
        incidents_data = [
            {
                'service': 'auth-service',
                'summary': 'CrashLoopBackOff observed in authentication pods',
                'description': 'Authentication service pods are failing to start and entering CrashLoopBackOff state. This is affecting user login functionality across all applications.',
                'incident_type': 'crashloopbackoff',
                'severity': 'high',
                'priority': 'p1',
                'affected_component': 'auth-service-deployment',
                'namespace': 'auth-system',
                'logs': [
                    {
                        'level': 'error',
                        'message': 'Failed to connect to database: connection timeout',
                        'raw_log': 'ERROR [2024-01-15 10:30:15] auth.service.DatabaseConnector - Failed to establish database connection: java.sql.SQLException: Connection timeout after 30s',
                        'source': 'application'
                    },
                    {
                        'level': 'fatal',
                        'message': 'Application startup failed, exiting',
                        'raw_log': 'FATAL [2024-01-15 10:30:16] auth.service.Application - Application startup failed due to database connectivity issues. Exiting with code 1.',
                        'source': 'application'
                    },
                    {
                        'level': 'warning',
                        'message': 'Pod restart detected - back-off restarting failed container',
                        'raw_log': 'Warning [2024-01-15 10:30:45] kubelet - Back-off restarting failed container auth-service in pod auth-service-7b8c9d-xyz',
                        'source': 'kubectl'
                    }
                ],
                'metrics': {
                    'cpu': [0.1, 0.3, 0.0, 0.1, 0.0],
                    'memory': [0.2, 0.4, 0.0, 0.2, 0.0],
                    'restart_count': [0, 1, 2, 3, 4]
                }
            },
            {
                'service': 'api-gateway',
                'summary': 'High CPU usage causing request throttling',
                'description': 'API Gateway experiencing sustained high CPU utilization leading to increased response latency and request throttling.',
                'incident_type': 'high_cpu',
                'severity': 'medium',
                'priority': 'p2',
                'affected_component': 'nginx-ingress-controller',
                'namespace': 'ingress-system',
                'logs': [
                    {
                        'level': 'warning',
                        'message': 'CPU throttling detected for container nginx-ingress',
                        'raw_log': 'Warning [2024-01-15 11:15:23] kernel - CPU throttling detected: container nginx-ingress exceeded CPU limits',
                        'source': 'system'
                    },
                    {
                        'level': 'error',
                        'message': 'Request latency increased above SLO threshold',
                        'raw_log': 'ERROR [2024-01-15 11:16:45] nginx.ingress - Request processing time 2.5s exceeds SLO threshold of 1s for /api/users endpoint',
                        'source': 'application'
                    }
                ],
                'metrics': {
                    'cpu': [0.7, 0.85, 0.92, 0.95, 0.98],
                    'latency_ms': [120, 300, 500, 800, 1200],
                    'request_rate': [100, 95, 80, 60, 40]
                }
            },
            {
                'service': 'postgres-primary',
                'summary': 'Database disk space critical - write operations failing',
                'description': 'Primary PostgreSQL database node has reached 95% disk utilization causing write operations to fail and potential data loss.',
                'incident_type': 'disk_pressure',
                'severity': 'critical',
                'priority': 'p0',
                'affected_component': 'postgres-primary-0',
                'namespace': 'database',
                'logs': [
                    {
                        'level': 'fatal',
                        'message': 'Could not write to disk - no space left on device',
                        'raw_log': 'FATAL [2024-01-15 09:45:12] postgres - could not write to file \"base/16385/12345\": No space left on device',
                        'source': 'application'
                    },
                    {
                        'level': 'error',
                        'message': 'Transaction log write failed',
                        'raw_log': 'ERROR [2024-01-15 09:45:15] postgres - could not write to transaction log file: disk full',
                        'source': 'application'
                    }
                ],
                'metrics': {
                    'disk_utilization': [0.85, 0.91, 0.95, 0.98, 1.0],
                    'write_iops': [1000, 500, 100, 10, 0],
                    'connection_count': [150, 140, 120, 80, 20]
                }
            },
            # Add more incident templates...
        ]
        
        # Extend incidents_data with more examples
        incidents_data.extend(self.get_additional_incidents())
        
        for i in range(count):
            # Cycle through incident templates or create variations
            base_incident = incidents_data[i % len(incidents_data)]
            
            # Create incident with some randomization
            incident = self.create_single_incident(base_incident, user, i)
            
            # Create logs for the incident
            self.create_logs_for_incident(incident, base_incident['logs'])
            
            # Create metrics for the incident
            self.create_metrics_for_incident(incident, base_incident['metrics'])
            
            # Create some actions
            self.create_actions_for_incident(incident, user)

    def create_single_incident(self, incident_data, user, index):
        """Create a single incident with variations"""
        
        # Add some time variation
        created_time = timezone.now() - timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )
        
        incident = Incident.objects.create(
            service=incident_data['service'],
            summary=incident_data['summary'],
            description=incident_data.get('description', ''),
            incident_type=incident_data['incident_type'],
            severity=incident_data['severity'],
            priority=incident_data['priority'],
            affected_component=incident_data['affected_component'],
            namespace=incident_data.get('namespace'),
            status=random.choice(['open', 'investigating', 'resolved', 'closed']),
            assigned_owner=user if random.choice([True, False]) else None,
            created_at=created_time,
            tags=['auto-generated', f'seed-{index}', incident_data['incident_type']]
        )
        
        # Set resolved_at if status is resolved/closed
        if incident.status in ['resolved', 'closed']:
            incident.resolved_at = created_time + timedelta(
                hours=random.randint(1, 12),
                minutes=random.randint(0, 59)
            )
            incident.root_cause = f\"Root cause analysis for {incident.incident_type} incident\"\
                                f\" - automated seeding data\"\n            incident.save()\n        \n        return incident\n\n    def create_logs_for_incident(self, incident, logs_data):\n        \"\"\"Create log entries for an incident\"\"\"\n        \n        base_time = incident.created_at\n        \n        for i, log_data in enumerate(logs_data):\n            # Spread logs over time\n            log_time = base_time + timedelta(minutes=i * 5 + random.randint(-2, 2))\n            \n            Log.objects.create(\n                incident=incident,\n                source=log_data['source'],\n                log_level=log_data['level'],\n                message=log_data['message'],\n                raw_log=log_data['raw_log'],\n                timestamp=log_time,\n                pod_name=f\"{incident.service}-{random.randint(1000, 9999)}-{''.join(random.choices('abcdef', k=3))}\",\n                namespace=incident.namespace,\n                container_name=incident.service.replace('-', '_'),\n                node_name=f\"worker-{random.randint(1, 5)}\"\n            )\n\n    def create_metrics_for_incident(self, incident, metrics_data):\n        \"\"\"Create metric snapshots for an incident\"\"\"\n        \n        for metric_type, values in metrics_data.items():\n            # Determine if threshold was breached\n            threshold_breached = False\n            if metric_type in ['cpu', 'memory', 'disk_utilization'] and max(values) > 0.8:\n                threshold_breached = True\n            elif metric_type == 'latency_ms' and max(values) > 1000:\n                threshold_breached = True\n            \n            Metric.objects.create(\n                incident=incident,\n                metric_type=metric_type if metric_type in [choice[0] for choice in Metric.METRIC_TYPE_CHOICES] else 'custom',\n                snapshot=values,\n                collected_at=incident.created_at + timedelta(minutes=random.randint(0, 30)),\n                source='prometheus',\n                labels={\n                    'service': incident.service,\n                    'namespace': incident.namespace,\n                    'metric_name': metric_type\n                },\n                threshold_breached=threshold_breached\n            )\n\n    def create_actions_for_incident(self, incident, user):\n        \"\"\"Create some action history for the incident\"\"\"\n        \n        actions = [\n            ('triage', 'Initial incident triage completed'),\n            ('investigation', 'Investigating root cause through log analysis'),\n        ]\n        \n        if incident.status in ['resolved', 'closed']:\n            actions.extend([\n                ('remediation', 'Applied fix based on runbook procedures'),\n                ('resolution', 'Incident resolved - service restored'),\n            ])\n        \n        for i, (action_type, description) in enumerate(actions):\n            action_time = incident.created_at + timedelta(minutes=i * 30 + random.randint(0, 15))\n            \n            IncidentAction.objects.create(\n                incident=incident,\n                action_type=action_type,\n                description=description,\n                performed_by=user,\n                performed_at=action_time,\n                automation_triggered=random.choice([True, False]),\n                result='Action completed successfully' if random.choice([True, True, False]) else 'Action partially completed'\n            )\n\n    def get_additional_incidents(self):\n        \"\"\"Get additional incident templates for variety\"\"\"\n        \n        return [\n            {\n                'service': 'frontend-app',\n                'summary': 'Deployment rollout failed - missing ConfigMap',\n                'description': 'Frontend application deployment failed during rolling update due to missing configuration.',\n                'incident_type': 'failed_deployment',\n                'severity': 'medium',\n                'priority': 'p2',\n                'affected_component': 'frontend-deployment',\n                'namespace': 'web-apps',\n                'logs': [\n                    {\n                        'level': 'error',\n                        'message': 'ConfigMap \"app-config\" not found',\n                        'raw_log': 'ERROR [2024-01-15 14:20:30] deployment-controller - ConfigMap \"app-config\" not found in namespace \"web-apps\"',\n                        'source': 'kubectl'\n                    }\n                ],\n                'metrics': {\n                    'deploy_success_rate': [1.0, 0.5, 0.0, 0.0, 0.0],\n                    'available_replicas': [3, 2, 1, 0, 0]\n                }\n            },\n            {\n                'service': 'payment-processor',\n                'summary': 'Payment service experiencing high latency and timeouts',\n                'description': 'Payment processing service showing increased response times and timeout errors.',\n                'incident_type': 'performance_degradation',\n                'severity': 'high',\n                'priority': 'p1',\n                'affected_component': 'payment-service',\n                'namespace': 'payments',\n                'logs': [\n                    {\n                        'level': 'warning',\n                        'message': 'External API timeout - retrying request',\n                        'raw_log': 'WARN [2024-01-15 16:45:22] payment.external.BankAPI - Request timeout after 30s, attempt 1/3',\n                        'source': 'application'\n                    },\n                    {\n                        'level': 'error', \n                        'message': 'Payment processing failed - gateway timeout',\n                        'raw_log': 'ERROR [2024-01-15 16:45:55] payment.service.PaymentProcessor - Payment ID 12345 failed: gateway timeout',\n                        'source': 'application'\n                    }\n                ],\n                'metrics': {\n                    'latency_ms': [200, 800, 1500, 2000, 3000],\n                    'error_rate': [0.01, 0.05, 0.15, 0.25, 0.40],\n                    'success_rate': [0.99, 0.95, 0.85, 0.75, 0.60]\n                }\n            },\n            {\n                'service': 'redis-cache',\n                'summary': 'Redis cluster node OOMKilled - cache unavailable',\n                'description': 'Redis cache cluster experiencing memory pressure with nodes being terminated.',\n                'incident_type': 'oomkilled',\n                'severity': 'high',\n                'priority': 'p1',\n                'affected_component': 'redis-cluster',\n                'namespace': 'cache-system',\n                'logs': [\n                    {\n                        'level': 'error',\n                        'message': 'Redis server terminated due to OOM',\n                        'raw_log': 'ERROR [2024-01-15 12:30:45] kernel - Out of memory: Kill process 1234 (redis-server) score 900 or sacrifice child',\n                        'source': 'system'\n                    }\n                ],\n                'metrics': {\n                    'memory': [0.7, 0.85, 0.92, 0.98, 1.0],\n                    'connections': [100, 150, 200, 180, 0],\n                    'hit_rate': [0.95, 0.85, 0.70, 0.30, 0.0]\n                }\n            }\n        ]\n\n    def create_runbooks(self, user):\n        \"\"\"Create sample runbooks for different incident types\"\"\"\n        \n        runbooks_data = [\n            {\n                'title': 'CrashLoopBackOff Troubleshooting',\n                'incident_type': 'crashloopbackoff',\n                'content': '''# CrashLoopBackOff Troubleshooting\n\n## Overview\nThis runbook provides steps to diagnose and resolve CrashLoopBackOff incidents in Kubernetes.\n\n## Prerequisites\n- kubectl access to the cluster\n- Appropriate RBAC permissions\n- Access to application logs\n\n## Investigation Steps\n1. Check pod status and events\n2. Examine container logs\n3. Verify resource limits\n4. Check configuration and secrets\n\n## Resolution Actions\n1. Fix configuration issues\n2. Adjust resource limits if needed\n3. Restart deployment if necessary\n''',\n                'steps': [\n                    {\n                        'step': 1,\n                        'title': 'Check Pod Status',\n                        'description': 'Examine the failing pod status and events',\n                        'command': 'kubectl get pods -n <namespace> && kubectl describe pod <pod-name>',\n                        'expected_time': '2 minutes'\n                    },\n                    {\n                        'step': 2,\n                        'title': 'Check Container Logs',\n                        'description': 'Review application logs for errors',\n                        'command': 'kubectl logs <pod-name> -c <container> --previous',\n                        'expected_time': '5 minutes'\n                    },\n                    {\n                        'step': 3,\n                        'title': 'Verify Resources',\n                        'description': 'Check if resource limits are appropriate',\n                        'command': 'kubectl describe pod <pod-name> | grep -A 10 \"Limits\\|Requests\"',\n                        'expected_time': '2 minutes'\n                    }\n                ],\n                'estimated_time': timedelta(minutes=15),\n                'automation_available': True\n            },\n            {\n                'title': 'OOMKilled Container Recovery',\n                'incident_type': 'oomkilled',\n                'content': '''# OOMKilled Container Recovery\n\n## Overview\nSteps to handle containers killed due to memory pressure.\n\n## Quick Actions\n1. Increase memory limits\n2. Check for memory leaks\n3. Scale horizontally if needed\n''',\n                'steps': [\n                    {\n                        'step': 1,\n                        'title': 'Increase Memory Limits',\n                        'description': 'Update deployment with higher memory limits',\n                        'command': 'kubectl patch deployment <name> -p \\'{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"<container>\",\"resources\":{\"limits\":{\"memory\":\"2Gi\"}}}]}}}}\\''',\n                        'expected_time': '5 minutes'\n                    }\n                ],\n                'estimated_time': timedelta(minutes=10),\n                'automation_available': True\n            },\n            {\n                'title': 'High CPU Usage Mitigation',\n                'incident_type': 'high_cpu',\n                'content': '''# High CPU Usage Mitigation\n\n## Immediate Actions\n1. Scale out the application\n2. Check for CPU-intensive processes\n3. Verify CPU limits and requests\n''',\n                'steps': [\n                    {\n                        'step': 1,\n                        'title': 'Scale Application',\n                        'description': 'Increase the number of replicas to distribute load',\n                        'command': 'kubectl scale deployment <name> --replicas=<new-count>',\n                        'expected_time': '3 minutes'\n                    }\n                ],\n                'estimated_time': timedelta(minutes=8),\n                'automation_available': True\n            }\n        ]\n        \n        for rb_data in runbooks_data:\n            Runbook.objects.create(\n                title=rb_data['title'],\n                incident_type=rb_data['incident_type'],\n                content=rb_data['content'],\n                steps=rb_data['steps'],\n                estimated_time=rb_data['estimated_time'],\n                automation_available=rb_data['automation_available'],\n                created_by=user,\n                tags=['kubernetes', 'troubleshooting', rb_data['incident_type']]\n            )\n\n    def create_incident_templates(self, user):\n        \"\"\"Create incident templates for quick incident creation\"\"\"\n        \n        templates_data = [\n            {\n                'name': 'Pod CrashLoopBackOff',\n                'incident_type': 'crashloopbackoff',\n                'summary_template': 'CrashLoopBackOff in {service} - {affected_component}',\n                'description_template': 'Service {service} is experiencing CrashLoopBackOff in component {affected_component}. Pods are failing to start properly.',\n                'default_severity': 'high',\n                'default_priority': 'p1'\n            },\n            {\n                'name': 'Memory Pressure (OOMKilled)',\n                'incident_type': 'oomkilled',\n                'summary_template': 'OOMKilled containers in {service}',\n                'description_template': 'Containers in {service} are being killed due to memory pressure. This indicates insufficient memory allocation.',\n                'default_severity': 'high',\n                'default_priority': 'p1'\n            },\n            {\n                'name': 'High CPU Usage',\n                'incident_type': 'high_cpu',\n                'summary_template': 'High CPU utilization in {service}',\n                'description_template': 'Service {service} is experiencing high CPU utilization leading to performance degradation.',\n                'default_severity': 'medium',\n                'default_priority': 'p2'\n            }\n        ]\n        \n        for template_data in templates_data:\n            IncidentTemplate.objects.create(\n                name=template_data['name'],\n                incident_type=template_data['incident_type'],\n                summary_template=template_data['summary_template'],\n                description_template=template_data['description_template'],\n                default_severity=template_data['default_severity'],\n                default_priority=template_data['default_priority'],\n                created_by=user\n            )\n\n    def create_knowledge_base(self, user):\n        \"\"\"Create knowledge base articles\"\"\"\n        \n        kb_articles = [\n            {\n                'title': 'Understanding Kubernetes Pod Restart Policies',\n                'content': '''# Pod Restart Policies\n\nKubernetes supports three restart policies for pods:\n\n## Always (Default)\n- Pod will be restarted regardless of exit code\n- Suitable for long-running services\n\n## OnFailure \n- Pod restarted only on non-zero exit code\n- Good for batch jobs\n\n## Never\n- Pod never restarted\n- Useful for one-time tasks\n''',\n                'incident_types': ['crashloopbackoff', 'failed_deployment'],\n                'tags': ['kubernetes', 'pods', 'restart-policy']\n            },\n            {\n                'title': 'Memory Management Best Practices',\n                'content': '''# Memory Management in Kubernetes\n\n## Resource Requests vs Limits\n\n### Requests\n- Guaranteed amount of memory\n- Used by scheduler for placement\n\n### Limits\n- Maximum memory allowed\n- Pod killed if exceeded (OOMKilled)\n\n## Best Practices\n1. Always set memory requests\n2. Set limits based on actual usage\n3. Monitor memory usage patterns\n4. Use horizontal scaling for memory-intensive apps\n''',\n                'incident_types': ['oomkilled', 'high_cpu'],\n                'tags': ['kubernetes', 'memory', 'resources']\n            }\n        ]\n        \n        for article_data in kb_articles:\n            KnowledgeBase.objects.create(\n                title=article_data['title'],\n                content=article_data['content'],\n                incident_types=article_data['incident_types'],\n                tags=article_data['tags'],\n                author=user,\n                helpful_votes=random.randint(5, 50)\n            )