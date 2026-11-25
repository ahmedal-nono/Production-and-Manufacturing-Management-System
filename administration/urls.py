
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from administration import views
from administration.views import profile_view, change_password
from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

router = DefaultRouter()
router.register(r'users', views.UserViewSet)
router.register(r'departments', views.DepartmentViewSet)
router.register(r'roles', views.RoleViewSet)
router.register(r'backup-configs', views.BackupConfigViewSet)
router.register(r'backups', views.BackupRecordViewSet, basename='backup')
router.register(r'settings', views.SystemSettingViewSet)
router.register(r'health-metrics', views.HealthMetricViewSet)
router.register(r'activity-logs', views.ActivityLogViewSet)
router.register(r'notifications', views.NotificationViewSet)
router.register(r'rum', views.RumMetricViewSet, basename='rum')
router.register(r'jobs', views.BackgroundJobViewSet, basename='backgroundjob')

urlpatterns = [
    # Branding routes come first so they never depend on router resolution.
    path('api/branding/', views.PublicBrandingView.as_view()),
    path('api/admin/branding/', views.AdminBrandingView.as_view()),
    path('api/admin/branding/logo/', views.AdminBrandingLogoView.as_view()),
    path('', include(router.urls)),
    path('api/admin/', include(router.urls)),
    # path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('profile/<int:user_id>/', profile_view), 
    path('change-password/<int:user_id>/', change_password),
    # ...
]
