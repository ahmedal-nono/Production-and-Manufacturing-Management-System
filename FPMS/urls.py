"""
URL configuration for FPMS project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from FPMS import settings
from FPMS.health import health
from administration import views
from rest_framework.authtoken.views import obtain_auth_token
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    re_path(r'^health/?$', health, name='health'),
    path('api-token-auth/', obtain_auth_token, name='api-token-auth'),
    path('', include('administration.urls')),
    path('api/workcentre/', include('workcentre.urls')),
    path('api/', include('workflow.urls')),
    path('api/', include('work_instructions.urls')),
    path('api/', include('quality_control.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/inventory/', include('inventory.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
