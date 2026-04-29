from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, UserProfile, UserTag


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = _('用户资料')


class UserTagInline(admin.TabularInline):
    model = UserTag
    extra = 0
    verbose_name_plural = _('用户标签')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'phone', 'gender', 'level', 'points', 'is_active', 'is_staff', 'last_login_time']
    list_filter = ['gender', 'level', 'is_active', 'is_staff', 'created_at']
    search_fields = ['username', 'email', 'phone']
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('个人信息'), {'fields': ('first_name', 'last_name', 'email', 'phone', 'avatar', 'gender', 'birthday', 'address')}),
        (_('会员信息'), {'fields': ('level', 'points')}),
        (_('权限'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('重要日期'), {'fields': ('last_login_time', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'phone', 'password1', 'password2'),
        }),
    )
    
    inlines = [UserProfileInline, UserTagInline]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'profession', 'education', 'income_level']
    search_fields = ['user__username', 'user__email', 'profession']
    list_filter = ['education', 'income_level']


@admin.register(UserTag)
class UserTagAdmin(admin.ModelAdmin):
    list_display = ['user', 'tag_name', 'tag_type', 'tag_value', 'confidence', 'created_at']
    search_fields = ['user__username', 'tag_name', 'tag_value']
    list_filter = ['tag_type', 'created_at']
    date_hierarchy = 'created_at'
