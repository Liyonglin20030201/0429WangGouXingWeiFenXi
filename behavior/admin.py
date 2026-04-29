from django.contrib import admin
from .models import PageVisitSession, BehaviorStatistics


class PageVisitSessionAdmin(admin.ModelAdmin):
    list_display = ['session_id', 'user', 'start_time', 'end_time', 
                    'total_stay_duration', 'page_views', 'ip_address']
    list_filter = ['start_time', 'device_info']
    search_fields = ['session_id', 'user__username', 'ip_address', 'user_agent']
    readonly_fields = ['session_id', 'start_time', 'end_time', 'total_stay_duration',
                       'page_views', 'ip_address', 'user_agent', 'device_info']
    date_hierarchy = 'start_time'
    raw_id_fields = ['user']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('session_id', 'user', 'ip_address')
        }),
        ('时间信息', {
            'fields': ('start_time', 'end_time', 'total_stay_duration', 'page_views')
        }),
        ('设备信息', {
            'fields': ('user_agent', 'device_info')
        }),
    )


class BehaviorStatisticsAdmin(admin.ModelAdmin):
    list_display = ['date', 'active_users', 'new_users', 'page_views', 
                    'cart_add_count', 'order_create_count', 'order_pay_count',
                    'total_sales', 'conversion_rate']
    list_filter = ['date']
    search_fields = ['date']
    readonly_fields = ['date', 'total_users', 'active_users', 'new_users',
                       'page_views', 'product_views', 'cart_add_count',
                       'cart_remove_count', 'favorite_count', 'unfavorite_count',
                       'order_create_count', 'order_pay_count', 'order_cancel_count',
                       'total_sales', 'average_stay_duration', 'conversion_rate',
                       'created_at', 'updated_at']
    date_hierarchy = 'date'
    ordering = ['-date']
    
    fieldsets = (
        ('日期', {
            'fields': ('date',)
        }),
        ('用户统计', {
            'fields': ('total_users', 'active_users', 'new_users')
        }),
        ('行为统计', {
            'fields': ('page_views', 'product_views', 'cart_add_count',
                       'cart_remove_count', 'favorite_count', 'unfavorite_count',
                       'order_create_count', 'order_pay_count', 'order_cancel_count')
        }),
        ('销售统计', {
            'fields': ('total_sales', 'average_stay_duration', 'conversion_rate')
        }),
        ('更新时间', {
            'fields': ('created_at', 'updated_at')
        }),
    )


admin.site.register(PageVisitSession, PageVisitSessionAdmin)
admin.site.register(BehaviorStatistics, BehaviorStatisticsAdmin)
