import json
from datetime import datetime
from celery import shared_task
from django.utils import timezone
from .mongodb_client import mongodb_manager
from .models import BehaviorEvent, PageVisitSession, BehaviorStatistics
from products.models import Product
from orders.models import Order
from users.models import User


@shared_task
def record_behavior_event(event_data):
    if 'event_time' not in event_data or not event_data['event_time']:
        event_data['event_time'] = datetime.now()
    
    mongodb_manager.insert_one(BehaviorEvent.COLLECTION_NAME, event_data)
    
    if event_data.get('product_id'):
        try:
            product = Product.objects.get(id=event_data['product_id'])
            behavior_type = event_data.get('behavior_type')
            
            if behavior_type == 'view':
                product.view_count += 1
            elif behavior_type == 'favorite':
                product.favorite_count += 1
            elif behavior_type == 'unfavorite':
                product.favorite_count = max(0, product.favorite_count - 1)
            elif behavior_type == 'cart_add':
                product.cart_count += 1
            
            product.save(update_fields=['view_count', 'favorite_count', 'cart_count'])
        except Product.DoesNotExist:
            pass
    
    return f"Behavior event recorded: {event_data.get('behavior_type')}"


@shared_task
def update_session_stay_duration(session_id, stay_duration):
    try:
        session = PageVisitSession.objects.get(session_id=session_id)
        session.total_stay_duration = stay_duration
        session.end_time = timezone.now()
        session.save(update_fields=['total_stay_duration', 'end_time'])
        
        record_behavior_event.delay({
            'user_id': session.user.id if session.user else None,
            'session_id': session_id,
            'behavior_type': 'view',
            'stay_duration': stay_duration,
            'ip_address': session.ip_address,
            'user_agent': session.user_agent,
            'device_info': session.device_info,
            'event_time': datetime.now(),
        })
        
        return f"Session {session_id} stay duration updated: {stay_duration}s"
    except PageVisitSession.DoesNotExist:
        return f"Session {session_id} not found"


@shared_task
def batch_record_behavior_events(events_data):
    if not events_data:
        return "No events to record"
    
    for event in events_data:
        if 'event_time' not in event or not event['event_time']:
            event['event_time'] = datetime.now()
    
    mongodb_manager.insert_many(BehaviorEvent.COLLECTION_NAME, events_data)
    
    return f"Batch recorded {len(events_data)} behavior events"


@shared_task
def clean_old_behavior_data(days_to_keep=90):
    from datetime import timedelta
    
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    
    query = {
        'event_time': {'$lt': cutoff_date}
    }
    
    result = mongodb_manager.delete_many(BehaviorEvent.COLLECTION_NAME, query)
    
    return f"Cleaned {result.deleted_count} old behavior events"


@shared_task
def aggregate_daily_statistics(date=None):
    if date is None:
        date = timezone.now().date()
    
    from datetime import timedelta
    
    start_datetime = datetime.combine(date, datetime.min.time())
    end_datetime = start_datetime + timedelta(days=1)
    
    pipeline = [
        {'$match': {
            'event_time': {'$gte': start_datetime, '$lt': end_datetime}
        }},
        {'$group': {
            '_id': '$behavior_type',
            'count': {'$sum': 1}
        }}
    ]
    
    results = mongodb_manager.aggregate(BehaviorEvent.COLLECTION_NAME, pipeline)
    
    type_counts = {}
    for item in results:
        type_counts[item['_id']] = item['count']
    
    user_pipeline = [
        {'$match': {
            'event_time': {'$gte': start_datetime, '$lt': end_datetime},
            'user_id': {'$ne': None}
        }},
        {'$group': {
            '_id': '$user_id'
        }},
        {'$count': 'active_users'}
    ]
    
    user_results = mongodb_manager.aggregate(BehaviorEvent.COLLECTION_NAME, user_pipeline)
    active_users = user_results[0]['active_users'] if user_results else 0
    
    duration_pipeline = [
        {'$match': {
            'event_time': {'$gte': start_datetime, '$lt': end_datetime},
            'stay_duration': {'$gt': 0}
        }},
        {'$group': {
            '_id': None,
            'avg_duration': {'$avg': '$stay_duration'},
            'count': {'$sum': 1}
        }}
    ]
    
    duration_results = mongodb_manager.aggregate(BehaviorEvent.COLLECTION_NAME, duration_pipeline)
    avg_stay_duration = duration_results[0]['avg_duration'] if duration_results else 0
    
    order_create_count = type_counts.get('order_create', 0)
    product_view_count = type_counts.get('view', 0)
    conversion_rate = (order_create_count / product_view_count * 100) if product_view_count > 0 else 0
    
    from django.db.models import Sum
    orders = Order.objects.filter(
        status__in=['paid', 'shipped', 'delivered', 'completed'],
        paid_at__gte=start_datetime,
        paid_at__lt=end_datetime
    )
    total_sales = orders.aggregate(total=Sum('paid_amount'))['total'] or 0
    
    new_users = User.objects.filter(
        created_at__gte=start_datetime,
        created_at__lt=end_datetime
    ).count()
    
    stats, created = BehaviorStatistics.objects.update_or_create(
        date=date,
        defaults={
            'active_users': active_users,
            'new_users': new_users,
            'page_views': type_counts.get('view', 0),
            'product_views': type_counts.get('view', 0),
            'cart_add_count': type_counts.get('cart_add', 0),
            'cart_remove_count': type_counts.get('cart_remove', 0),
            'favorite_count': type_counts.get('favorite', 0),
            'unfavorite_count': type_counts.get('unfavorite', 0),
            'order_create_count': order_create_count,
            'order_pay_count': type_counts.get('order_pay', 0),
            'order_cancel_count': type_counts.get('order_cancel', 0),
            'total_sales': total_sales,
            'average_stay_duration': round(avg_stay_duration, 2) if avg_stay_duration else 0,
            'conversion_rate': round(conversion_rate, 2),
        }
    )
    
    return f"Daily statistics for {date} updated: {stats.id}"
