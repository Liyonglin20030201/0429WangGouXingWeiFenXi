from rest_framework import serializers
from .models import (
    BEHAVIOR_TYPES, PAGE_TYPES, 
    PageVisitSession, BehaviorStatistics
)


class BehaviorEventSerializer(serializers.Serializer):
    behavior_type = serializers.ChoiceField(choices=BEHAVIOR_TYPES)
    page_type = serializers.ChoiceField(choices=PAGE_TYPES, required=False)
    page_url = serializers.URLField(required=False, allow_blank=True)
    referrer_url = serializers.URLField(required=False, allow_blank=True)
    product_id = serializers.IntegerField(required=False, allow_null=True)
    product_name = serializers.CharField(required=False, allow_blank=True)
    product_sku = serializers.CharField(required=False, allow_blank=True)
    category_id = serializers.IntegerField(required=False, allow_null=True)
    category_name = serializers.CharField(required=False, allow_blank=True)
    search_keyword = serializers.CharField(required=False, allow_blank=True)
    cart_quantity = serializers.IntegerField(required=False, allow_null=True)
    order_no = serializers.CharField(required=False, allow_blank=True)
    order_amount = serializers.DecimalField(required=False, allow_null=True, max_digits=12, decimal_places=2)
    stay_duration = serializers.IntegerField(required=False, allow_null=True)
    click_element = serializers.CharField(required=False, allow_blank=True)
    click_position = serializers.JSONField(required=False)
    device_info = serializers.JSONField(required=False)
    extra_data = serializers.JSONField(required=False)


class PageVisitSessionSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = PageVisitSession
        fields = [
            'id', 'session_id', 'user', 'username', 'start_time', 'end_time',
            'total_stay_duration', 'page_views', 'ip_address', 'user_agent',
            'device_info'
        ]
        read_only_fields = ['id', 'session_id', 'start_time', 'end_time']


class BehaviorStatisticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = BehaviorStatistics
        fields = [
            'id', 'date', 'total_users', 'active_users', 'new_users',
            'page_views', 'product_views', 'cart_add_count', 'cart_remove_count',
            'favorite_count', 'unfavorite_count', 'order_create_count',
            'order_pay_count', 'order_cancel_count', 'total_sales',
            'average_stay_duration', 'conversion_rate', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class BehaviorQuerySerializer(serializers.Serializer):
    user_id = serializers.IntegerField(required=False, allow_null=True)
    behavior_type = serializers.CharField(required=False, allow_blank=True)
    page_type = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField(required=False, allow_null=True)
    end_date = serializers.DateField(required=False, allow_null=True)
    product_id = serializers.IntegerField(required=False, allow_null=True)
    search_keyword = serializers.CharField(required=False, allow_blank=True)
    limit = serializers.IntegerField(required=False, default=100, max_value=1000)
    skip = serializers.IntegerField(required=False, default=0)


class BehaviorFunnelQuerySerializer(serializers.Serializer):
    start_date = serializers.DateField(required=True)
    end_date = serializers.DateField(required=True)
