from datetime import datetime, timedelta
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Avg, Count
from .models import (
    UserActivityLog, ProductHotnessLog, 
    FunnelAnalysisLog, DailyStatistics
)
from .serializers import (
    UserActivityLogSerializer, ProductHotnessLogSerializer,
    FunnelAnalysisLogSerializer, DailyStatisticsSerializer,
    AnalysisQuerySerializer, UserActivityQuerySerializer
)
from .data_cleaner import BehaviorDataAnalyzer, UserProfiler
from behavior.models import BehaviorEvent, BehaviorStatistics
from behavior.mongodb_client import mongodb_manager
from products.models import Product
from orders.models import Order
from users.models import User, UserTag
from users.serializers import UserTagSerializer


class UserActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserActivityLogSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return UserActivityLog.objects.all().order_by('-period_end')
    
    @action(detail=False, methods=['get'])
    def analyze(self, request):
        serializer = UserActivityQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        user_id = serializer.validated_data.get('user_id')
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        analyzer = BehaviorDataAnalyzer()
        user_activity = analyzer.calculate_user_activity(start_datetime, end_datetime)
        
        if user_id:
            user_activity = user_activity[user_activity['user_id'] == user_id]
        
        if user_activity.empty:
            return Response({
                'message': '没有找到数据',
                'data': []
            })
        
        user_activity['user_id'] = user_activity['user_id'].astype(int)
        user_activity['first_active_time'] = user_activity['first_active_time'].astype(str)
        user_activity['last_active_time'] = user_activity['last_active_time'].astype(str)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'total_users': len(user_activity),
            'activity_distribution': {
                'low': int((user_activity['activity_level'] == '低活跃').sum()),
                'medium': int((user_activity['activity_level'] == '中活跃').sum()),
                'high': int((user_activity['activity_level'] == '高活跃').sum()),
                'core': int((user_activity['activity_level'] == '核心用户').sum()),
            },
            'data': user_activity.to_dict('records')
        })


class ProductHotnessLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ProductHotnessLogSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return ProductHotnessLog.objects.all().order_by('-period_end', '-hotness_score')
    
    @action(detail=False, methods=['get'])
    def analyze(self, request):
        serializer = AnalysisQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        top_n = serializer.validated_data['top_n']
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        analyzer = BehaviorDataAnalyzer()
        product_hotness = analyzer.calculate_product_hotness(
            start_datetime, end_datetime, top_n
        )
        
        if product_hotness.empty:
            return Response({
                'message': '没有找到数据',
                'data': []
            })
        
        product_ids = product_hotness['product_id'].tolist()
        products = Product.objects.filter(id__in=product_ids)
        product_map = {p.id: p for p in products}
        
        result_data = []
        for _, row in product_hotness.iterrows():
            product = product_map.get(int(row['product_id']))
            item = {
                'product_id': int(row['product_id']),
                'product_name': product.name if product else 'Unknown',
                'product_sku': product.sku if product else 'Unknown',
                'view_count': int(row['view_count']),
                'click_count': int(row['click_count']),
                'favorite_count': int(row['favorite_count']),
                'cart_count': int(row['cart_count']),
                'buy_count': int(row['buy_count']),
                'click_rate': round(float(row['click_rate']), 4),
                'cart_rate': round(float(row['cart_rate']), 4),
                'conversion_rate': round(float(row['conversion_rate']), 4),
                'hotness_score': round(float(row['hotness_score']), 2),
            }
            result_data.append(item)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'top_n': top_n,
            'data': result_data
        })


class FunnelAnalysisLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = FunnelAnalysisLogSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return FunnelAnalysisLog.objects.all().order_by('-period_end')
    
    @action(detail=False, methods=['get'])
    def analyze(self, request):
        serializer = AnalysisQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        analyzer = BehaviorDataAnalyzer()
        funnel_data = analyzer.calculate_funnel_analysis(start_datetime, end_datetime)
        
        return Response(funnel_data)


class DailyStatisticsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = DailyStatisticsSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return DailyStatistics.objects.all().order_by('-date')
    
    @action(detail=False, methods=['get'])
    def trend(self, request):
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=30)
        
        stats = DailyStatistics.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        ).order_by('date')
        
        serializer = self.get_serializer(stats, many=True)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=30)
        
        stats = DailyStatistics.objects.filter(
            date__gte=start_date,
            date__lte=end_date
        )
        
        if not stats.exists():
            return Response({
                'message': '没有找到数据',
                'data': {}
            })
        
        summary = stats.aggregate(
            total_pv=Sum('pv'),
            total_uv=Sum('uv'),
            total_sessions=Sum('sessions'),
            total_new_users=Sum('new_users'),
            total_active_users=Sum('active_users'),
            total_product_views=Sum('product_views'),
            total_cart_adds=Sum('cart_adds'),
            total_order_pays=Sum('order_pays'),
            total_sales=Sum('total_sales'),
            avg_conversion_rate=Avg('conversion_rate'),
            avg_stay_duration=Avg('avg_stay_duration'),
            avg_order_value=Avg('avg_order_value'),
        )
        
        today = timezone.now().date()
        today_stats = stats.filter(date=today).first()
        
        yesterday = today - timedelta(days=1)
        yesterday_stats = stats.filter(date=yesterday).first()
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'summary': {
                'total_pv': summary['total_pv'] or 0,
                'total_uv': summary['total_uv'] or 0,
                'total_sessions': summary['total_sessions'] or 0,
                'total_new_users': summary['total_new_users'] or 0,
                'total_active_users': summary['total_active_users'] or 0,
                'total_product_views': summary['total_product_views'] or 0,
                'total_cart_adds': summary['total_cart_adds'] or 0,
                'total_order_pays': summary['total_order_pays'] or 0,
                'total_sales': float(summary['total_sales']) if summary['total_sales'] else 0,
                'avg_conversion_rate': round(summary['avg_conversion_rate'], 2) if summary['avg_conversion_rate'] else 0,
                'avg_stay_duration': round(summary['avg_stay_duration'], 2) if summary['avg_stay_duration'] else 0,
                'avg_order_value': float(summary['avg_order_value']) if summary['avg_order_value'] else 0,
            },
            'today': DailyStatisticsSerializer(today_stats).data if today_stats else None,
            'yesterday': DailyStatisticsSerializer(yesterday_stats).data if yesterday_stats else None,
        })
    
    @action(detail=False, methods=['get'])
    def hourly(self, request):
        today = timezone.now().date()
        start_datetime = datetime.combine(today, datetime.min.time())
        end_datetime = datetime.combine(today, datetime.max.time())
        
        analyzer = BehaviorDataAnalyzer()
        hourly_trend = analyzer.calculate_hourly_trend(start_datetime, end_datetime)
        
        if hourly_trend.empty:
            return Response({
                'message': '没有找到数据',
                'date': today,
                'data': []
            })
        
        return Response({
            'date': today,
            'data': hourly_trend.to_dict('records')
        })


class UserProfilerViewSet(viewsets.GenericViewSet):
    permission_classes = [permissions.IsAdminUser]
    
    @action(detail=False, methods=['get'])
    def price_sensitivity(self, request):
        serializer = UserActivityQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        user_id = serializer.validated_data.get('user_id')
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        profiler = UserProfiler()
        
        if user_id:
            result = profiler.calculate_price_sensitivity(user_id, start_datetime, end_datetime)
            return Response({
                'period': f'{start_date} 至 {end_date}',
                'user_id': user_id,
                'data': result
            })
        
        users = User.objects.filter(is_active=True)
        results = []
        for user in users[:100]:
            result = profiler.calculate_price_sensitivity(user.id, start_datetime, end_datetime)
            results.append(result)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'sample_users': len(results),
            'data': results
        })
    
    @action(detail=False, methods=['get'])
    def category_preference(self, request):
        serializer = UserActivityQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        user_id = serializer.validated_data.get('user_id')
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        profiler = UserProfiler()
        
        if user_id:
            result = profiler.calculate_category_preference(user_id, start_datetime, end_datetime)
            return Response({
                'period': f'{start_date} 至 {end_date}',
                'user_id': user_id,
                'data': result
            })
        
        users = User.objects.filter(is_active=True)
        results = []
        for user in users[:100]:
            result = profiler.calculate_category_preference(user.id, start_datetime, end_datetime)
            results.append(result)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'sample_users': len(results),
            'data': results
        })
    
    @action(detail=False, methods=['get'])
    def activity_level(self, request):
        serializer = UserActivityQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        
        start_date = serializer.validated_data['start_date']
        end_date = serializer.validated_data['end_date']
        user_id = serializer.validated_data.get('user_id')
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        profiler = UserProfiler()
        
        if user_id:
            result = profiler.calculate_user_activity_level(user_id, start_datetime, end_datetime)
            return Response({
                'period': f'{start_date} 至 {end_date}',
                'user_id': user_id,
                'data': result
            })
        
        users = User.objects.filter(is_active=True)
        results = []
        for user in users[:100]:
            result = profiler.calculate_user_activity_level(user.id, start_datetime, end_datetime)
            results.append(result)
        
        activity_distribution = {
            'core': 0,
            'high': 0,
            'medium': 0,
            'low': 0
        }
        for r in results:
            activity_distribution[r['activity_level']] += 1
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'sample_users': len(results),
            'activity_distribution': activity_distribution,
            'data': results
        })
    
    @action(detail=False, methods=['get', 'post'])
    def generate_tags(self, request):
        if request.method == 'GET':
            serializer = UserActivityQuerySerializer(data=request.query_params)
            serializer.is_valid(raise_exception=True)
            
            start_date = serializer.validated_data['start_date']
            end_date = serializer.validated_data['end_date']
            user_id = serializer.validated_data.get('user_id')
            
            start_datetime = datetime.combine(start_date, datetime.min.time())
            end_datetime = datetime.combine(end_date, datetime.max.time())
            
            profiler = UserProfiler()
            
            if user_id:
                tags = profiler.generate_user_tags(user_id, start_datetime, end_datetime)
                return Response({
                    'period': f'{start_date} 至 {end_date}',
                    'user_id': user_id,
                    'tag_count': len(tags),
                    'tags': tags
                })
            
            return Response({
                'message': '请提供user_id参数查看单个用户标签，或使用POST方法批量生成标签'
            })
        
        else:
            start_date = request.data.get('start_date')
            end_date = request.data.get('end_date')
            
            if not start_date or not end_date:
                return Response({'error': '请提供start_date和end_date参数'}, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            except ValueError:
                return Response({'error': '日期格式错误，请使用 YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)
            
            start_datetime = datetime.combine(start_date, datetime.min.time())
            end_datetime = datetime.combine(end_date, datetime.max.time())
            
            profiler = UserProfiler()
            result = profiler.generate_and_save_tags_for_all_users(start_datetime, end_datetime)
            
            return Response({
                'message': '标签生成任务完成',
                'result': result
            })
    
    @action(detail=False, methods=['get'])
    def user_tags(self, request):
        user_id = request.query_params.get('user_id')
        
        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                return Response({'error': '用户不存在'}, status=status.HTTP_404_NOT_FOUND)
            
            tags = UserTag.objects.filter(user=user)
            serializer = UserTagSerializer(tags, many=True)
            
            return Response({
                'user_id': user_id,
                'username': user.username,
                'tag_count': tags.count(),
                'tags': serializer.data
            })
        
        tags = UserTag.objects.select_related('user').order_by('-confidence')[:500]
        serializer = UserTagSerializer(tags, many=True)
        
        return Response({
            'total_tags': tags.count(),
            'sample_tags': serializer.data
        })
    
    @action(detail=False, methods=['post'])
    def analyze_single_user(self, request):
        user_id = request.data.get('user_id')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        
        if not all([user_id, start_date, end_date]):
            return Response({'error': '请提供user_id、start_date和end_date参数'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': '日期格式错误，请使用 YYYY-MM-DD'}, 
                           status=status.HTTP_400_BAD_REQUEST)
        
        start_datetime = datetime.combine(start_date, datetime.min.time())
        end_datetime = datetime.combine(end_date, datetime.max.time())
        
        profiler = UserProfiler()
        
        activity_data = profiler.calculate_user_activity_level(user_id, start_datetime, end_datetime)
        price_sensitivity = profiler.calculate_price_sensitivity(user_id, start_datetime, end_datetime)
        category_preference = profiler.calculate_category_preference(user_id, start_datetime, end_datetime)
        tags = profiler.generate_user_tags(user_id, start_datetime, end_datetime)
        
        saved_count = profiler.save_user_tags_to_db(user_id, tags, start_datetime, end_datetime)
        
        return Response({
            'period': f'{start_date} 至 {end_date}',
            'user_id': user_id,
            'activity_level': activity_data,
            'price_sensitivity': price_sensitivity,
            'category_preference': category_preference,
            'generated_tags': tags,
            'tags_saved_to_db': saved_count
        })
