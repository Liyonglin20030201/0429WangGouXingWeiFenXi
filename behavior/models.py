from django.db import models
from django.conf import settings


BEHAVIOR_TYPES = [
    ('view', '页面浏览'),
    ('click', '点击'),
    ('search', '搜索'),
    ('favorite', '收藏'),
    ('unfavorite', '取消收藏'),
    ('cart_add', '加入购物车'),
    ('cart_remove', '从购物车移除'),
    ('cart_update', '购物车数量修改'),
    ('order_create', '创建订单'),
    ('order_pay', '支付订单'),
    ('order_cancel', '取消订单'),
    ('login', '登录'),
    ('logout', '登出'),
    ('register', '注册'),
]

PAGE_TYPES = [
    ('home', '首页'),
    ('product_list', '商品列表页'),
    ('product_detail', '商品详情页'),
    ('cart', '购物车页面'),
    ('checkout', '结算页面'),
    ('order_list', '订单列表页'),
    ('order_detail', '订单详情页'),
    ('user_center', '用户中心'),
    ('search_result', '搜索结果页'),
    ('category', '分类页面'),
    ('other', '其他页面'),
]

ENTRY_SOURCE_TYPES = [
    ('search', '搜索入口'),
    ('category', '分类入口'),
    ('recommendation', '推荐入口'),
    ('home', '首页入口'),
    ('hot', '热门商品入口'),
    ('featured', '推荐商品入口'),
    ('new', '新品入口'),
    ('cart', '购物车入口'),
    ('order', '订单入口'),
    ('user_center', '用户中心入口'),
    ('direct', '直接访问'),
    ('external', '外部链接'),
    ('unknown', '未知来源'),
]


class BehaviorEvent:
    COLLECTION_NAME = 'behavior_events'
    
    def __init__(
        self,
        user_id=None,
        session_id=None,
        behavior_type=None,
        page_type=None,
        page_url=None,
        referrer_url=None,
        entry_source=None,
        product_id=None,
        product_name=None,
        product_sku=None,
        category_id=None,
        category_name=None,
        search_keyword=None,
        cart_quantity=None,
        order_no=None,
        order_amount=None,
        stay_duration=None,
        click_element=None,
        click_position=None,
        device_info=None,
        ip_address=None,
        user_agent=None,
        extra_data=None,
        event_time=None,
    ):
        self.user_id = user_id
        self.session_id = session_id
        self.behavior_type = behavior_type
        self.page_type = page_type
        self.page_url = page_url
        self.referrer_url = referrer_url
        self.entry_source = entry_source
        self.product_id = product_id
        self.product_name = product_name
        self.product_sku = product_sku
        self.category_id = category_id
        self.category_name = category_name
        self.search_keyword = search_keyword
        self.cart_quantity = cart_quantity
        self.order_no = order_no
        self.order_amount = order_amount
        self.stay_duration = stay_duration
        self.click_element = click_element
        self.click_position = click_position
        self.device_info = device_info or {}
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.extra_data = extra_data or {}
        self.event_time = event_time
    
    def to_dict(self):
        return {
            'user_id': self.user_id,
            'session_id': self.session_id,
            'behavior_type': self.behavior_type,
            'page_type': self.page_type,
            'page_url': self.page_url,
            'referrer_url': self.referrer_url,
            'entry_source': self.entry_source,
            'product_id': self.product_id,
            'product_name': self.product_name,
            'product_sku': self.product_sku,
            'category_id': self.category_id,
            'category_name': self.category_name,
            'search_keyword': self.search_keyword,
            'cart_quantity': self.cart_quantity,
            'order_no': self.order_no,
            'order_amount': self.order_amount,
            'stay_duration': self.stay_duration,
            'click_element': self.click_element,
            'click_position': self.click_position,
            'device_info': self.device_info,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'extra_data': self.extra_data,
            'event_time': self.event_time,
        }


class PageVisitSession(models.Model):
    session_id = models.CharField(_('会话ID'), max_length=100, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='visit_sessions',
        verbose_name=_('用户')
    )
    start_time = models.DateTimeField(_('开始时间'), auto_now_add=True)
    end_time = models.DateTimeField(_('结束时间'), null=True, blank=True)
    total_stay_duration = models.IntegerField(_('总停留时长(秒)'), default=0)
    page_views = models.IntegerField(_('页面浏览数'), default=1)
    ip_address = models.CharField(_('IP地址'), max_length=50, blank=True, null=True)
    user_agent = models.TextField(_('用户代理'), blank=True, null=True)
    device_info = models.JSONField(_('设备信息'), default=dict, blank=True)
    
    class Meta:
        db_table = 'page_visit_sessions'
        verbose_name = _('页面访问会话')
        verbose_name_plural = _('页面访问会话列表')
        ordering = ['-start_time']
    
    def __str__(self):
        return self.session_id


class BehaviorStatistics(models.Model):
    date = models.DateField(_('统计日期'), unique=True)
    total_users = models.IntegerField(_('总用户数'), default=0)
    active_users = models.IntegerField(_('活跃用户数'), default=0)
    new_users = models.IntegerField(_('新用户数'), default=0)
    page_views = models.IntegerField(_('页面浏览量'), default=0)
    product_views = models.IntegerField(_('商品浏览量'), default=0)
    cart_add_count = models.IntegerField(_('加购次数'), default=0)
    cart_remove_count = models.IntegerField(_('移除购物车次数'), default=0)
    favorite_count = models.IntegerField(_('收藏次数'), default=0)
    unfavorite_count = models.IntegerField(_('取消收藏次数'), default=0)
    order_create_count = models.IntegerField(_('创建订单数'), default=0)
    order_pay_count = models.IntegerField(_('支付订单数'), default=0)
    order_cancel_count = models.IntegerField(_('取消订单数'), default=0)
    total_sales = models.DecimalField(_('总销售额'), max_digits=12, decimal_places=2, default=0)
    average_stay_duration = models.FloatField(_('平均停留时长(秒)'), default=0)
    conversion_rate = models.FloatField(_('转化率'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'behavior_statistics'
        verbose_name = _('行为统计')
        verbose_name_plural = _('行为统计列表')
        ordering = ['-date']
    
    def __str__(self):
        return str(self.date)
