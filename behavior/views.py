from datetime import datetime, timedelta
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.utils import timezone
from .models import (
    BehaviorEvent, PageVisitSession, BehaviorStatistics,
    BEHAVIOR_TYPES, PAGE_TYPES
)
from .serializers import (
    BehaviorEventSerializer, PageVisitSessionSerializer,
    BehaviorStatisticsSerializer, BehaviorQuerySerializer,
    BehaviorFunnelQuerySerializer
)
from .mongodb_client import mongodb_manager
from .tasks import record_behavior_event, aggregate_daily_statistics
from products.models import Product
from orders.models import Order


class BehaviorEventViewSet(viewsets.GenericViewSet):
    serializer_class = BehaviorEventSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=False, methods=['post'])
    def track(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        event_data = serializer.validated_data.copy()
        event_data['user_id'] = request.user.id
        event_data['session_id'] = request.session.get('behavior_session_id')
        event_data['ip_address'] = self.get_client_ip(request)
        event_data['user_agent'] = request.META.get('HTTP_USER_AGENT', '')
        event_data['event_time'] = datetime.now()
        
        if event_data.get('product_id'):
            try:
                product = Product.objects.get(id=event_data['product_id'])
                event_data['product_name'] = product.name
                event_data['product_sku'] = product.sku
                event_data['category_id'] = product.category_id
                event_data['category_name'] = product.category.name if product.category else None
            except Product.DoesNotExist:
                pass
        
        if event_data.get('order_no'):
            try:
                order = Order.objects.get(order_no=event_data['order_no'])
                event_data['order_amount'] = float(order.total_amount)
            except Order.DoesNotExist:
                pass
        
        record_behavior_event.delay(event_data)
        
        return Response({
            'message': '行为事件已记录',
            'event_type': event_data.get('behavior_type')
        }, status=status.HTTP_201_CREATED)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip
    
    @action(detail=False, methods=['get'])
    def my_history(self, request):
        serializer = BehaviorQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        query = {'user_id': request.user.id}
        
        if serializer.validated_data.get('behavior_type'):
            query['behavior_type'] = serializer.validated_data['behavior_type']
        
        if serializer.validated_data.get('page_type'):
            query['page_type'] = serializer.validated_data['page_type']
        
        start_date = serializer.validated_data.get('start_date')
        end_date = serializer.validated_data.get('end_date')
        
        if start_date or end_date:
            date_query = {}
            if start_date:
                date_query['$gte'] = datetime.combine(start_date, datetime.min.time())
            if end_date:
                date_query['$lte'] = datetime.combine(end_date, datetime.max.time())
            query['event_time'] = date_query
        
        limit = serializer.validated_data.get('limit', 100)
        skip = serializer.validated_data.get('skip', 0)
        
        events = mongodb_manager.find(
            BehaviorEvent.COLLECTION_NAME,
            query,
            sort=[('event_time', -1)],
            limit=limit,
            skip=skip
        )
        
        for event in events:
            if '_id' in event:
                event['_id'] = str(event['_id'])
        
        return Response({
            'count': len(events),
            'events': events
        })
    
    @action(detail=False, methods=['get'])
    def behavior_types(self, request):
        return Response({
            'behavior_types': [{'value': t[0], 'label': t[1]} for t in BEHAVIOR_TYPES],
            'page_types': [{'value': t[0], 'label': t[1]} for t in PAGE_TYPES]
        })


class PageVisitSessionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PageVisitSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return PageVisitSession.objects.all()
        return PageVisitSession.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def my_sessions(self, request):
        sessions = self.get_queryset().order_by('-start_time')[:50]
        serializer = self.get_serializer(sessions, many=True)
        return Response(serializer.data)


class BehaviorStatisticsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BehaviorStatisticsSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return BehaviorStatistics.objects.all().order_by('-date')
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=30)
        
        stats = BehaviorStatistics.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')
        
        serializer = self.get_serializer(stats, many=True)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'statistics': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    funnel(self, request):
        serializer = BehaviorFunnelQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        pipeline = [
            {'$match': {
                'event_time': {'$gte': start_datetime, '$lte': end_datetime},
                'behavior_type': {'$in': ['view', 'cart_add', 'order_create', 'order_pay']}
            }},
            {'$group': {
                '_id': '$behavior_type',
                'count': {'$sum': 1},
                'unique_users': {'$addToSet': '$user_id'}
            }}
        ]
        
        results = mongodb_manager.aggregate(BehaviorEvent.COLLECTION_NAME, pipeline)
        
        type_counts = {}
        for item in results:
            type_counts[item['_id']] = {
                'count': item['count'],
                'unique_users': len([u for u in item['unique_users'] if u is not None])
            }
        
        view_count = type_counts.get('view', {}).get('count', 0)
        cart_count = type_counts.get('cart_add', {}).get('count', 0)
        order_create_count = type_counts.get('order_create', {}).get('count', 0)
        order_pay_count = type_counts.get('order_pay', {}).get('count', 0)
        
        funnel_data = [
            {'stage': '浏览商品', 'count': view_count, 'conversion_rate': 100.0},
            {'stage': '加入购物车', 'count': cart_count, 
             'conversion_rate': round(cart_count / view_count * 100, 2) if view_count > 0 else 0},
            {'stage': '创建订单', 'count': order_create_count,
             'conversion_rate': round(order_create_count / cart_count * 100, 2) if cart_count > 0 else 0},
            {'stage': '完成支付', 'count': order_pay_count,
             'conversion_rate': round(order_pay_count / order_create_count * 100, 2) if order_create_count > 0 else 0},
        ]
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'funnel': funnel_data,
            'overall_conversion': round(order_pay_count / view_count * 100, 2) if view_count > 0 else 0
        })
    
    @action(detail=False, methods=['post'])
    def aggregate_daily(self, request):
        date = request.data.get('date')
        if date:
            try:
                date = datetime.strptime(date, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': '日期格式错误，请使用 YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
        
        result = aggregate_daily_statistics.delay(date)
        
        return Response({
            'message': '统计聚合任务已启动',
            'task_id': result.id
        })
