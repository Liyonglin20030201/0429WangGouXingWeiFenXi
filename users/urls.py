from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserRegistrationView, user_login, user_logout,
    UserViewSet, UserTagViewSet
)

router = DefaultRouter()
router.register(r'register', UserRegistrationView, basename='register')
router.register(r'', UserViewSet, basename='users')
router.register(r'tags', UserTagViewSet, basename='user-tags')

urlpatterns = [
    path('login/', user_login, name='login'),
    path('logout/', user_logout, name='logout'),
    path('', include(router.urls)),
]
