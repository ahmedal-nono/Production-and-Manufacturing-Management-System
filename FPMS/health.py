"""Lightweight readiness probe for deployments and uptime monitors.

``GET /health`` (and ``/health/``) stays public so a load balancer can call it
without credentials. It only reports whether the database answers a trivial
query; it never exposes settings or data.
"""

from django.db import connection
from django.http import JsonResponse


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except Exception:
        return JsonResponse(
            {'status': 'error', 'database': 'unavailable'}, status=503)
    return JsonResponse({'status': 'ok', 'database': 'ok'})
