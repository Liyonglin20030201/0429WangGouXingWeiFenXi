from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserActivityLogViewSet, ProductHotnessLogViewSet,
    FunnelAnalysisLogViewSet, DailyStatisticsViewSet,
    UserProfilerViewSet
)

router = DefaultRouter()
router.register(r'activity-logs', UserActivityLogViewSet, basename='activity-log')
router.register(r'product-hotness', ProductHotnessLogViewSet, basename='product-hotness')
router.register(r'funnel', FunnelAnalysisLogViewSet, basename='funnel')
router.register(r'daily-stats', DailyStatisticsViewSet, basename='daily-stats')
router.register(r'profiler', UserProfilerViewSet, basename='user-profiler')

urlpatterns = [
    path('', include(router.urls)),
]
