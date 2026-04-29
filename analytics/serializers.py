from rest_framework import serializers
from .models import (
    UserActivityLog, ProductHotnessLog, 
    FunnelAnalysisLog, DailyStatistics
)


class UserActivityLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = UserActivityLog
        fields = [
            'id', 'user', 'username', 'period_start', 'period_end',
            'total_actions', 'session_count', 'total_stay_duration',
            'activity_level', 'view_count', 'click_count', 'favorite_count',
            'cart_count', 'buy_count', 'search_count', 'created_at'
        ]


class ProductHotnessLogSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    
    class Meta:
        model = ProductHotnessLog
        fields = [
            'id', 'product', 'product_name', 'product_sku',
            'period_start', 'period_end', 'view_count', 'click_count',
            'favorite_count', 'cart_count', 'buy_count', 'click_rate',
            'cart_rate', 'conversion_rate', 'hotness_score', 'rank', 'created_at'
        ]


class FunnelAnalysisLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = FunnelAnalysisLog
        fields = [
            'id', 'period_start', 'period_end',
            'view_count', 'click_count', 'cart_count', 
            'order_create_count', 'order_pay_count',
            'view_to_click_rate', 'click_to_cart_rate',
            'cart_to_order_rate', 'order_to_pay_rate',
            'overall_conversion_rate', 'created_at'
        ]


class DailyStatisticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyStatistics
        fields = [
            'id', 'date', 'pv', 'uv', 'sessions', 'new_users',
            'active_users', 'product_views', 'cart_adds', 'cart_removes',
            'order_creates', 'order_pays', 'total_sales', 'avg_order_value',
            'avg_stay_duration', 'conversion_rate', 'bounce_rate',
            'created_at', 'updated_at'
        ]


class AnalysisQuerySerializer(serializers.Serializer):
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=True)
    top_n = serializers.IntegerField(required=False, default=20, max_value=100)


class UserActivityQuerySerializer(serializers.Serializer):
    user_id = serializers.IntegerField(required=False, allow_null=True)
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=True)


class RealtimeStatisticsSerializer(serializers.Serializer):
    date = serializers.DateField(required=False)
