import json
import time
import uuid
from datetime import datetime
from django.utils import timezone
from django.contrib.auth import get_user_model
from .tasks import record_behavior_event, update_session_stay_duration
from .models import PageVisitSession, PAGE_TYPES, BEHAVIOR_TYPES, ENTRY_SOURCE_TYPES

User = get_user_model()


class BehaviorTrackingMiddleware:
    IGNORED_PATHS = [
        '/admin/',
        '/static/',
        '/media/',
        '/favicon.ico',
        '/api/behavior/',
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        if self.should_track(request):
            session_id = self.get_or_create_session_id(request)
            page_type = self.detect_page_type(request)
            
            start_time = time.time()
            request._behavior_tracking = {
                'session_id': session_id,
                'page_type': page_type,
                'start_time': start_time,
                'path': request.path,
            }
            
            self.create_or_update_session(request, session_id)
            self.record_page_view(request, session_id, page_type)
        
        response = self.get_response(request)
        
        if hasattr(request, '_behavior_tracking'):
            tracking = request._behavior_tracking
            end_time = time.time()
            stay_duration = int(end_time - tracking['start_time'])
            
            if stay_duration > 0:
                session_id = tracking['session_id']
                self.update_session_duration(session_id, stay_duration)
        
        return response
    
    def should_track(self, request):
        path = request.path
        
        for ignored_path in self.IGNORED_PATHS:
            if path.startswith(ignored_path):
                return False
        
        if path.startswith('/api/') and not path.startswith('/api/products/'):
            if not any(keyword in path for keyword in ['products', 'orders', 'cart', 'favorites']):
                return False
        
        return True
    
    def get_or_create_session_id(self, request):
        session_id = request.session.get('behavior_session_id')
        if not session_id:
            session_id = str(uuid.uuid4())
            request.session['behavior_session_id'] = session_id
        return session_id
    
    def detect_page_type(self, request):
        path = request.path
        
        if path == '/' or path == '/home' or path == '/index':
            return 'home'
        elif '/products/' in path and ('/category/' in path or request.GET.get('category')):
            return 'category'
        elif '/products/' in path and 'search' in path:
            return 'search_result'
        elif '/products/' in path and path.count('/') >= 3:
            return 'product_detail'
        elif '/products/' in path:
            return 'product_list'
        elif '/cart' in path:
            return 'cart'
        elif '/checkout' in path:
            return 'checkout'
        elif '/orders/' in path and path.count('/') >= 3:
            return 'order_detail'
        elif '/orders/' in path:
            return 'order_list'
        elif '/user/' in path or '/profile/' in path:
            return 'user_center'
        
        return 'other'
    
    def detect_entry_source(self, request):
        referrer = request.META.get('HTTP_REFERER', '')
        path = request.path
        query_params = dict(request.GET)
        
        if not referrer:
            return 'direct'
        
        from urllib.parse import urlparse
        referrer_parsed = urlparse(referrer)
        current_host = request.get_host()
        
        if referrer_parsed.netloc and current_host not in referrer_parsed.netloc:
            return 'external'
        
        if 'search' in path or query_params.get('search') or query_params.get('keyword'):
            return 'search'
        
        if 'category' in path or query_params.get('category'):
            return 'category'
        
        if 'featured' in path or '/products/featured' in referrer:
            return 'featured'
        
        if 'hot' in path or '/products/hot' in referrer:
            return 'hot'
        
        if 'new' in path or '/products/new' in referrer:
            return 'new'
        
        if '/recommend' in referrer or 'recommendation' in referrer:
            return 'recommendation'
        
        if path == '/' or path == '/home' or '/home' in referrer:
            return 'home'
        
        if '/cart' in referrer:
            return 'cart'
        
        if '/order' in referrer:
            return 'order'
        
        if '/user' in referrer or '/profile' in referrer:
            return 'user_center'
        
        return 'unknown'
    
    def create_or_update_session(self, request, session_id):
        user = request.user if request.user.is_authenticated else None
        
        try:
            session = PageVisitSession.objects.get(session_id=session_id)
            session.page_views += 1
            session.save(update_fields=['page_views'])
        except PageVisitSession.DoesNotExist:
            ip_address = self.get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            device_info = self.parse_device_info(user_agent)
            
            PageVisitSession.objects.create(
                session_id=session_id,
                user=user,
                ip_address=ip_address,
                user_agent=user_agent,
                device_info=device_info,
            )
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip
    
    def parse_device_info(self, user_agent):
        device_info = {
            'is_mobile': False,
            'is_tablet': False,
            'is_pc': False,
            'browser': '',
            'os': '',
        }
        
        user_agent_lower = user_agent.lower()
        
        if 'mobile' in user_agent_lower:
            device_info['is_mobile'] = True
        elif 'tablet' in user_agent_lower or 'ipad' in user_agent_lower:
            device_info['is_tablet'] = True
        else:
            device_info['is_pc'] = True
        
        if 'chrome' in user_agent_lower:
            device_info['browser'] = 'Chrome'
        elif 'firefox' in user_agent_lower:
            device_info['browser'] = 'Firefox'
        elif 'safari' in user_agent_lower:
            device_info['browser'] = 'Safari'
        elif 'edge' in user_agent_lower:
            device_info['browser'] = 'Edge'
        
        if 'windows' in user_agent_lower:
            device_info['os'] = 'Windows'
        elif 'mac' in user_agent_lower:
            device_info['os'] = 'MacOS'
        elif 'linux' in user_agent_lower:
            device_info['os'] = 'Linux'
        elif 'android' in user_agent_lower:
            device_info['os'] = 'Android'
        elif 'iphone' in user_agent_lower or 'ipad' in user_agent_lower:
            device_info['os'] = 'iOS'
        
        return device_info
    
    def record_page_view(self, request, session_id, page_type):
        user = request.user if request.user.is_authenticated else None
        entry_source = self.detect_entry_source(request)
        
        event_data = {
            'user_id': user.id if user else None,
            'session_id': session_id,
            'behavior_type': 'view',
            'page_type': page_type,
            'entry_source': entry_source,
            'page_url': request.build_absolute_uri(),
            'referrer_url': request.META.get('HTTP_REFERER', ''),
            'ip_address': self.get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'extra_data': {
                'method': request.method,
                'query_params': dict(request.GET),
            },
            'event_time': datetime.now(),
        }
        
        if page_type == 'product_detail':
            path_parts = request.path.strip('/').split('/')
            if len(path_parts) >= 2 and path_parts[-1].isdigit():
                product_id = int(path_parts[-1])
                event_data['product_id'] = product_id
        
        record_behavior_event.delay(event_data)
    
    def update_session_duration(self, session_id, stay_duration):
        update_session_stay_duration.delay(session_id, stay_duration)
