from rest_framework import serializers
from django.utils import timezone
from .models import (
    Cart, CartItem, Address, Order, OrderItem, OrderStatusHistory
)
from products.serializers import ProductListSerializer, ProductSimpleSerializer


class CartItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)
    subtotal = serializers.DecimalField(read_only=True, max_digits=12, decimal_places=2)
    
    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_id', 'quantity', 'subtotal', 'added_at']
        read_only_fields = ['id', 'added_at']
    
    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError('数量必须大于0')
        return value


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_items = serializers.IntegerField(read_only=True)
    total_price = serializers.DecimalField(read_only=True, max_digits=12, decimal_places=2)
    
    class Meta:
        model = Cart
        fields = ['id', 'items', 'total_items', 'total_price', 'updated_at']


class AddressSerializer(serializers.ModelSerializer):
    full_address = serializers.CharField(read_only=True)
    
    class Meta:
        model = Address
        fields = [
            'id', 'receiver_name', 'receiver_phone', 
            'province', 'city', 'district', 'detail_address',
            'postal_code', 'is_default', 'full_address'
        ]
    
    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            'id', 'product_name', 'product_sku', 'product_image',
            'original_price', 'current_price', 'quantity', 'subtotal'
        ]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = OrderStatusHistory
        fields = ['id', 'status', 'status_display', 'description', 'operator', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_no', 'status', 'status_display',
            'payment_method', 'payment_method_display',
            'paid_at', 'shipped_at', 'delivered_at', 'completed_at',
            'receiver_name', 'receiver_phone', 'receiver_address',
            'subtotal', 'shipping_fee', 'discount', 'total_amount', 'paid_amount',
            'remark', 'items', 'status_history', 'created_at'
        ]
        read_only_fields = [
            'id', 'order_no', 'status', 'paid_at', 'shipped_at', 
            'delivered_at', 'completed_at', 'subtotal', 'shipping_fee',
            'discount', 'total_amount', 'paid_amount', 'items', 'status_history'
        ]


class OrderCreateSerializer(serializers.Serializer):
    cart_item_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True
    )
    address_id = serializers.IntegerField(required=True)
    payment_method = serializers.ChoiceField(
        choices=Order.PAYMENT_METHOD_CHOICES,
        required=False
    )
    remark = serializers.CharField(required=False, allow_blank=True)
    
    def validate_cart_item_ids(self, value):
        if not value:
            raise serializers.ValidationError('请选择要购买的商品')
        return value
    
    def validate_address_id(self, value):
        try:
            address = Address.objects.get(id=value, user=self.context['request'].user)
        except Address.DoesNotExist:
            raise serializers.ValidationError('收货地址不存在')
        return value


class OrderSimpleSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'order_no', 'status', 'status_display',
            'total_amount', 'created_at'
        ]
