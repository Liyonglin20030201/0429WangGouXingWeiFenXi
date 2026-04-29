from django.contrib import admin
from .models import (
    Cart, CartItem, Address, Order, OrderItem, OrderStatusHistory
)


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    raw_id_fields = ['product']
    readonly_fields = ['subtotal']


class CartAdmin(admin.ModelAdmin):
    list_display = ['user', 'total_items', 'total_price', 'created_at', 'updated_at']
    search_fields = ['user__username', 'user__email']
    inlines = [CartItemInline]
    readonly_fields = ['total_items', 'total_price']
    date_hierarchy = 'created_at'


class AddressAdmin(admin.ModelAdmin):
    list_display = ['user', 'receiver_name', 'receiver_phone', 'province', 'city', 'is_default', 'created_at']
    list_filter = ['is_default', 'province', 'city']
    search_fields = ['user__username', 'receiver_name', 'receiver_phone', 'detail_address']
    date_hierarchy = 'created_at'
    raw_id_fields = ['user']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_sku', 'original_price', 'current_price', 'quantity', 'subtotal']
    can_delete = False


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ['status', 'description', 'operator', 'created_at']
    can_delete = False


class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_no', 'user', 'status', 'total_amount', 'paid_amount', 
                    'receiver_name', 'receiver_phone', 'created_at', 'paid_at']
    list_filter = ['status', 'payment_method', 'created_at', 'paid_at']
    search_fields = ['order_no', 'user__username', 'receiver_name', 'receiver_phone']
    readonly_fields = ['order_no', 'subtotal', 'shipping_fee', 'discount', 'total_amount']
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    date_hierarchy = 'created_at'
    raw_id_fields = ['user']
    actions = ['mark_as_shipped', 'mark_as_delivered', 'mark_as_completed']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('order_no', 'user', 'status', 'payment_method')
        }),
        ('时间信息', {
            'fields': ('paid_at', 'shipped_at', 'delivered_at', 'completed_at', 'cancelled_at')
        }),
        ('收货信息', {
            'fields': ('receiver_name', 'receiver_phone', 'receiver_address')
        }),
        ('金额信息', {
            'fields': ('subtotal', 'shipping_fee', 'discount', 'total_amount', 'paid_amount')
        }),
        ('其他', {
            'fields': ('remark', 'cancelled_reason')
        }),
    )
    
    def mark_as_shipped(self, request, queryset):
        from django.utils import timezone
        for order in queryset:
            if order.status == 'paid':
                order.status = 'shipped'
                order.shipped_at = timezone.now()
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='shipped',
                    description='订单已发货',
                    operator=request.user.username
                )
        self.message_user(request, f'已发货 {queryset.count()} 个订单')
    mark_as_shipped.short_description = '标记为已发货'
    
    def mark_as_delivered(self, request, queryset):
        from django.utils import timezone
        for order in queryset:
            if order.status == 'shipped':
                order.status = 'delivered'
                order.delivered_at = timezone.now()
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='delivered',
                    description='订单已送达',
                    operator=request.user.username
                )
        self.message_user(request, f'已送达 {queryset.count()} 个订单')
    mark_as_delivered.short_description = '标记为已送达'
    
    def mark_as_completed(self, request, queryset):
        from django.utils import timezone
        for order in queryset:
            if order.status == 'delivered':
                order.status = 'completed'
                order.completed_at = timezone.now()
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    status='completed',
                    description='订单已完成',
                    operator=request.user.username
                )
        self.message_user(request, f'已完成 {queryset.count()} 个订单')
    mark_as_completed.short_description = '标记为已完成'


admin.site.register(Cart, CartAdmin)
admin.site.register(Address, AddressAdmin)
admin.site.register(Order, OrderAdmin)
