import uuid
from datetime import datetime
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction, models
from django.utils import timezone
from .models import (
    Cart, CartItem, Address, Order, OrderItem, OrderStatusHistory
)
from .serializers import (
    CartSerializer, CartItemSerializer, AddressSerializer,
    OrderSerializer, OrderCreateSerializer, OrderSimpleSerializer
)
from products.models import Product


class CartViewSet(viewsets.GenericViewSet):
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)
    
    def get_or_create_cart(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return cart
    
    @action(detail=False, methods=['get'])
    def info(self, request):
        cart = self.get_or_create_cart()
        serializer = self.get_serializer(cart)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def add(self, request):
        cart = self.get_or_create_cart()
        serializer = CartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        product_id = serializer.validated_data['product_id']
        quantity = serializer.validated_data['quantity']
        
        try:
            product = Product.objects.get(id=product_id, status='active')
        except Product.DoesNotExist:
            return Response({'error': '商品不存在或已下架'}, status=status.HTTP_400_BAD_REQUEST)
        
        if product.stock < quantity:
            return Response({'error': f'库存不足，当前库存：{product.stock}'}, status=status.HTTP_400_BAD_REQUEST)
        
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )
        
        if not created:
            new_quantity = cart_item.quantity + quantity
            if product.stock < new_quantity:
                return Response({'error': f'库存不足，当前库存：{product.stock}'}, status=status.HTTP_400_BAD_REQUEST)
            cart_item.quantity = new_quantity
            cart_item.save()
        
        Product.objects.filter(id=product_id).update(cart_count=models.F('cart_count') + 1)
        
        return Response({
            'message': '添加成功',
            'cart_item': CartItemSerializer(cart_item).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['put'])
    def update_quantity(self, request):
        cart = self.get_or_create_cart()
        cart_item_id = request.data.get('cart_item_id')
        quantity = request.data.get('quantity')
        
        if not cart_item_id or not quantity:
            return Response({'error': '请提供购物车商品ID和数量'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            cart_item = CartItem.objects.get(id=cart_item_id, cart=cart)
        except CartItem.DoesNotExist:
            return Response({'error': '购物车商品不存在'}, status=status.HTTP_404_NOT_FOUND)
        
        if quantity <= 0:
            return Response({'error': '数量必须大于0'}, status=status.HTTP_400_BAD_REQUEST)
        
        if cart_item.product.stock < quantity:
            return Response({'error': f'库存不足，当前库存：{cart_item.product.stock}'}, status=status.HTTP_400_BAD_REQUEST)
        
        cart_item.quantity = quantity
        cart_item.save()
        
        return Response(CartItemSerializer(cart_item).data)
    
    @action(detail=False, methods=['delete'])
    def remove(self, request):
        cart = self.get_or_create_cart()
        cart_item_ids = request.data.get('cart_item_ids', [])
        
        if not cart_item_ids:
            return Response({'error': '请提供要删除的购物车商品ID列表'}, status=status.HTTP_400_BAD_REQUEST)
        
        deleted_count, _ = CartItem.objects.filter(id__in=cart_item_ids, cart=cart).delete()
        
        return Response({
            'message': f'成功删除 {deleted_count} 个商品',
            'deleted_count': deleted_count
        })
    
    @action(detail=False, methods=['delete'])
    def clear(self, request):
        cart = self.get_or_create_cart()
        deleted_count, _ = CartItem.objects.filter(cart=cart).delete()
        
        return Response({
            'message': f'购物车已清空，删除了 {deleted_count} 个商品',
            'deleted_count': deleted_count
        })


class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def set_default(self, request, pk=None):
        address = self.get_object()
        address.is_default = True
        address.save()
        return Response({'message': '设置成功'})
    
    @action(detail=False, methods=['get'])
    def default(self, request):
        address = self.get_queryset().filter(is_default=True).first()
        if address:
            serializer = self.get_serializer(address)
            return Response(serializer.data)
        return Response({'message': '暂无默认地址'}, status=status.HTTP_404_NOT_FOUND)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return Order.objects.all().order_by('-created_at')
        return Order.objects.filter(user=self.request.user).order_by('-created_at')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return OrderSimpleSerializer
        return OrderSerializer
    
    def generate_order_no(self):
        return datetime.now().strftime('%Y%m%d%H%M%S') + str(uuid.uuid4().hex[:6]).upper()
    
    @transaction.atomic
    @action(detail=False, methods=['post'])
    def create_order(self, request):
        serializer = OrderCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        cart_item_ids = serializer.validated_data['cart_item_ids']
        address_id = serializer.validated_data['address_id']
        payment_method = serializer.validated_data.get('payment_method')
        remark = serializer.validated_data.get('remark', '')
        
        address = Address.objects.get(id=address_id, user=request.user)
        cart = Cart.objects.get(user=request.user)
        cart_items = CartItem.objects.filter(id__in=cart_item_ids, cart=cart)
        
        if not cart_items.exists():
            return Response({'error': '没有有效的商品'}, status=status.HTTP_400_BAD_REQUEST)
        
        order_no = self.generate_order_no()
        while Order.objects.filter(order_no=order_no).exists():
            order_no = self.generate_order_no()
        
        subtotal = 0
        order_items_data = []
        
        for cart_item in cart_items:
            product = cart_item.product
            if product.stock < cart_item.quantity:
                return Response(
                    {'error': f'商品 {product.name} 库存不足'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            item_subtotal = product.current_price * cart_item.quantity
            subtotal += item_subtotal
            
            primary_image = product.images.filter(is_primary=True).first()
            image_url = primary_image.image.url if primary_image else None
            
            order_items_data.append({
                'product': product,
                'product_name': product.name,
                'product_sku': product.sku,
                'product_image': image_url,
                'original_price': product.original_price,
                'current_price': product.current_price,
                'quantity': cart_item.quantity,
                'subtotal': item_subtotal,
            })
        
        shipping_fee = 0
        discount = 0
        total_amount = subtotal + shipping_fee - discount
        
        order = Order.objects.create(
            order_no=order_no,
            user=request.user,
            status='pending',
            payment_method=payment_method,
            receiver_name=address.receiver_name,
            receiver_phone=address.receiver_phone,
            receiver_address=address.full_address,
            subtotal=subtotal,
            shipping_fee=shipping_fee,
            discount=discount,
            total_amount=total_amount,
            paid_amount=0,
            remark=remark,
        )
        
        for item_data in order_items_data:
            product = item_data.pop('product')
            OrderItem.objects.create(order=order, **item_data)
            
            product.stock -= item_data['quantity']
            product.sold_count += item_data['quantity']
            product.save()
        
        OrderStatusHistory.objects.create(
            order=order,
            status='pending',
            description='订单创建成功，等待支付',
            operator=request.user.username
        )
        
        cart_items.delete()
        
        return Response({
            'message': '订单创建成功',
            'order': OrderSerializer(order).data
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def pay(self, request, pk=None):
        order = self.get_object()
        
        if order.status != 'pending':
            return Response({'error': '订单状态不允许支付'}, status=status.HTTP_400_BAD_REQUEST)
        
        order.status = 'paid'
        order.paid_at = timezone.now()
        order.paid_amount = order.total_amount
        order.save()
        
        OrderStatusHistory.objects.create(
            order=order,
            status='paid',
            description='订单支付成功',
            operator=request.user.username
        )
        
        return Response({
            'message': '支付成功',
            'order': OrderSerializer(order).data
        })
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        order = self.get_object()
        
        if order.status not in ['pending']:
            return Response({'error': '订单状态不允许取消'}, status=status.HTTP_400_BAD_REQUEST)
        
        cancelled_reason = request.data.get('reason', '用户主动取消')
        
        order.status = 'cancelled'
        order.cancelled_at = timezone.now()
        order.cancelled_reason = cancelled_reason
        order.save()
        
        for item in order.items.all():
            item.product.stock += item.quantity
            item.product.sold_count -= item.quantity
            item.product.save()
        
        OrderStatusHistory.objects.create(
            order=order,
            status='cancelled',
            description=f'订单已取消：{cancelled_reason}',
            operator=request.user.username
        )
        
        return Response({
            'message': '订单已取消',
            'order': OrderSerializer(order).data
        })
    
    @action(detail=True, methods=['post'])
    def confirm_receipt(self, request, pk=None):
        order = self.get_object()
        
        if order.status != 'shipped':
            return Response({'error': '订单状态不允许确认收货'}, status=status.HTTP_400_BAD_REQUEST)
        
        order.status = 'delivered'
        order.delivered_at = timezone.now()
        order.save()
        
        OrderStatusHistory.objects.create(
            order=order,
            status='delivered',
            description='用户确认收货',
            operator=request.user.username
        )
        
        return Response({
            'message': '确认收货成功',
            'order': OrderSerializer(order).data
        })
    
    @action(detail=False, methods=['get'])
    def my_orders(self, request):
        status_filter = request.query_params.get('status')
        queryset = self.get_queryset()
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
