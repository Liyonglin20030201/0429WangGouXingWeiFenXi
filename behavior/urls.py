from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BehaviorEventViewSet, PageVisitSessionViewSet, BehaviorStatisticsViewSet
)

router = DefaultRouter()
router.register(r'events', BehaviorEventViewSet, basename='behavior-event')
router.register(r'sessions', PageVisitSessionViewSet, basename='visit-session')
router.register(r'statistics', BehaviorStatisticsViewSet, basename='behavior-statistics')

urlpatterns = [
    path('', include(router.urls)),
]
