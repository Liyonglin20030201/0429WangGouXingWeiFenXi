from django.contrib import admin
from .models import (
    UserActivityLog, ProductHotnessLog,
    FunnelAnalysisLog, DailyStatistics
)


class UserActivityLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'period_start', 'period_end', 'activity_level', 
                    'total_actions', 'session_count', 'created_at']
    list_filter = ['activity_level', 'period_start', 'period_end']
    search_fields = ['user__username', 'user__email']
    date_hierarchy = 'period_start'
    raw_id_fields = ['user']
    readonly_fields = ['created_at']


class ProductHotnessLogAdmin(admin.ModelAdmin):
    list_display = ['product', 'period_start', 'period_end', 'rank',
                    'hotness_score', 'view_count', 'buy_count', 'conversion_rate']
    list_filter = ['period_start', 'period_end']
    search_fields = ['product__name', 'product__sku']
    date_hierarchy = 'period_start'
    raw_id_fields = ['product']
    readonly_fields = ['created_at']
    ordering = ['-period_end', '-hotness_score']


class FunnelAnalysisLogAdmin(admin.ModelAdmin):
    list_display = ['period_start', 'period_end', 'view_count', 'click_count', 
                    'cart_count', 'order_pay_count', 'overall_conversion_rate']
    list_filter = ['period_start', 'period_end']
    date_hierarchy = 'period_start'
    readonly_fields = ['created_at']
    ordering = ['-period_end']


class DailyStatisticsAdmin(admin.ModelAdmin):
    list_display = ['date', 'pv', 'uv', 'active_users', 'new_users',
                    'total_sales', 'conversion_rate', 'avg_order_value']
    list_filter = ['date']
    date_hierarchy = 'date'
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-date']


admin.site.register(UserActivityLog, UserActivityLogAdmin)
admin.site.register(ProductHotnessLog, ProductHotnessLogAdmin)
admin.site.register(FunnelAnalysisLog, FunnelAnalysisLogAdmin)
admin.site.register(DailyStatistics, DailyStatisticsAdmin)
