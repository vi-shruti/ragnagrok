# from django.core.management.base import BaseCommand
# from agent.models import Incident, Log, Metric
# import json
# import datetime

# class Command(BaseCommand):
#     help = "Seed the database with sample incidents, logs, and metrics"

#     def handle(self, *args, **kwargs):
#         Incident.objects.all().delete()
#         Log.objects.all().delete()
#         Metric.objects.all().delete()

#         incidents = [
#             {
#                 "service": "auth-service",
#                 "summary": "CrashLoopBackOff observed",
#                 "severity": "high",
#                 "logs": [
#                     "Error: OOMKilled. Container terminated.",
#                     "Back-off restarting failed container."
#                 ],
#                 "metrics": {"cpu": [0.7, 0.8, 0.95], "memory": [0.6, 0.9, 1.0]}
#             },
#             {
#                 "service": "api-gateway",
#                 "summary": "High CPU usage throttling requests",
#                 "severity": "medium",
#                 "logs": [
#                     "Warning: CPU throttling detected.",
#                     "Request latency increased above SLO."
#                 ],
#                 "metrics": {"cpu": [0.9, 0.95, 0.98], "latency_ms": [120, 300, 500]}
#             },
#             {
#                 "service": "db-service",
#                 "summary": "PVC full, write operations failing",
#                 "severity": "critical",
#                 "logs": [
#                     "FATAL: could not write to file 'base/pgsql_tmp': No space left on device",
#                     "Error: disk pressure on node worker-2"
#                 ],
#                 "metrics": {"disk_utilization": [0.85, 0.95, 1.0]}
#             },
#             {
#                 "service": "frontend",
#                 "summary": "Deployment failed during rollout",
#                 "severity": "medium",
#                 "logs": [
#                     "kubectl rollout status: failed due to missing ConfigMap",
#                     "Error: CrashLoopBackOff on init container."
#                 ],
#                 "metrics": {"deploy_success_rate": [1.0, 0.5, 0.0]}
#             },
#             {
#                 "service": "payments",
#                 "summary": "Latency spike in checkout flow",
#                 "severity": "high",
#                 "logs": [
#                     "Warning: 503 Service Unavailable",
#                     "Timeout exceeded while calling external API"
#                 ],
#                 "metrics": {"latency_ms": [200, 800, 1500], "errors": [0, 2, 5]}
#             },
#             {
#                 "service": "monitoring",
#                 "summary": "Prometheus scraping failed",
#                 "severity": "low",
#                 "logs": [
#                     "Error: target down (node-exporter:9100)",
#                     "context deadline exceeded"
#                 ],
#                 "metrics": {"scrape_success": [1, 0, 0]}
#             },
#             {
#                 "service": "cache",
#                 "summary": "Redis pod OOMKilled",
#                 "severity": "high",
#                 "logs": [
#                     "OOMKilled: redis-server terminated.",
#                     "CrashLoopBackOff restarting container."
#                 ],
#                 "metrics": {"memory": [0.85, 0.95, 1.0]}
#             },
#             {
#                 "service": "logging",
#                 "summary": "Fluentd crash due to config error",
#                 "severity": "medium",
#                 "logs": [
#                     "error parsing config file at line 12",
#                     "failed to start fluentd service"
#                 ],
#                 "metrics": {"log_ingest_rate": [500, 0, 0]}
#             },
#             {
#                 "service": "networking",
#                 "summary": "Ingress controller returning 502 errors",
#                 "severity": "critical",
#                 "logs": [
#                     "nginx ingress: upstream connection failed",
#                     "502 Bad Gateway returned to client"
#                 ],
#                 "metrics": {"error_rate": [0.01, 0.2, 0.5]}
#             },
#             {
#                 "service": "ml-service",
#                 "summary": "Model server timeout during inference",
#                 "severity": "medium",
#                 "logs": [
#                     "Error: inference request timed out after 30s",
#                     "Connection reset by peer"
#                 ],
#                 "metrics": {"latency_ms": [1000, 2000, 3000]}
#             }
#         ]

#         for i, inc in enumerate(incidents, start=1):
#             incident = Incident.objects.create(
#                 id=i,
#                 service=inc["service"],
#                 summary=inc["summary"],
#                 severity=inc["severity"],
#                 status="open",
#                 created_at=datetime.datetime.utcnow()
#             )
#             for log in inc["logs"]:
#                 Log.objects.create(incident=incident, message=log)
#             Metric.objects.create(incident=incident, snapshot=json.dumps(inc["metrics"]))

#         self.stdout.write(self.style.SUCCESS("Seeded 10 incidents successfully."))
