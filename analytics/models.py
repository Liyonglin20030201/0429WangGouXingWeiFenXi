from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from products.models import Product


class UserActivityLog(models.Model):
    ACTIVITY_LEVEL_CHOICES = [
        ('low', '低活跃'),
        ('medium', '中活跃'),
        ('high', '高活跃'),
        ('core', '核心用户'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='activity_logs',
        verbose_name=_('用户')
    )
    period_start = models.DateField(_('统计周期开始'))
    period_end = models.DateField(_('统计周期结束'))
    total_actions = models.IntegerField(_('总行为数'), default=0)
    session_count = models.IntegerField(_('会话数'), default=0)
    total_stay_duration = models.IntegerField(_('总停留时长(秒)'), default=0)
    activity_level = models.CharField(
        _('活跃等级'), 
        max_length=20, 
        choices=ACTIVITY_LEVEL_CHOICES, 
        default='low'
    )
    view_count = models.IntegerField(_('浏览次数'), default=0)
    click_count = models.IntegerField(_('点击次数'), default=0)
    favorite_count = models.IntegerField(_('收藏次数'), default=0)
    cart_count = models.IntegerField(_('加购次数'), default=0)
    buy_count = models.IntegerField(_('购买次数'), default=0)
    search_count = models.IntegerField(_('搜索次数'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'user_activity_logs'
        verbose_name = _('用户活跃度日志')
        verbose_name_plural = _('用户活跃度日志列表')
        unique_together = ['user', 'period_start', 'period_end']
        ordering = ['-period_end', '-created_at']
    
    def __str__(self):
        return f'{self.user.username} - {self.period_start} 至 {self.period_end}'


class ProductHotnessLog(models.Model):
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE, 
        related_name='hotness_logs',
        verbose_name=_('商品')
    )
    period_start = models.DateField(_('统计周期开始'))
    period_end = models.DateField(_('统计周期结束'))
    view_count = models.IntegerField(_('浏览次数'), default=0)
    click_count = models.IntegerField(_('点击次数'), default=0)
    favorite_count = models.IntegerField(_('收藏次数'), default=0)
    cart_count = models.IntegerField(_('加购次数'), default=0)
    buy_count = models.IntegerField(_('购买次数'), default=0)
    click_rate = models.FloatField(_('点击率'), default=0)
    cart_rate = models.FloatField(_('加购率'), default=0)
    conversion_rate = models.FloatField(_('转化率'), default=0)
    hotness_score = models.FloatField(_('热度得分'), default=0)
    rank = models.IntegerField(_('排名'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'product_hotness_logs'
        verbose_name = _('商品热度日志')
        verbose_name_plural = _('商品热度日志列表')
        unique_together = ['product', 'period_start', 'period_end']
        ordering = ['-period_end', '-hotness_score']
    
    def __str__(self):
        return f'{self.product.name} - {self.period_start} 至 {self.period_end}'


class FunnelAnalysisLog(models.Model):
    period_start = models.DateField(_('统计周期开始'))
    period_end = models.DateField(_('统计周期结束'))
    view_count = models.IntegerField(_('浏览次数'), default=0)
    click_count = models.IntegerField(_('点击次数'), default=0)
    cart_count = models.IntegerField(_('加购次数'), default=0)
    order_create_count = models.IntegerField(_('创建订单次数'), default=0)
    order_pay_count = models.IntegerField(_('支付订单次数'), default=0)
    view_to_click_rate = models.FloatField(_('浏览到点击转化率'), default=0)
    click_to_cart_rate = models.FloatField(_('点击到加购转化率'), default=0)
    cart_to_order_rate = models.FloatField(_('加购到下单转化率'), default=0)
    order_to_pay_rate = models.FloatField(_('下单到支付转化率'), default=0)
    overall_conversion_rate = models.FloatField(_('总体转化率'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'funnel_analysis_logs'
        verbose_name = _('漏斗分析日志')
        verbose_name_plural = _('漏斗分析日志列表')
        unique_together = ['period_start', 'period_end']
        ordering = ['-period_end', '-created_at']
    
    def __str__(self):
        return f'漏斗分析 - {self.period_start} 至 {self.period_end}'


class DailyStatistics(models.Model):
    date = models.DateField(_('统计日期'), unique=True)
    pv = models.IntegerField(_('页面浏览量'), default=0)
    uv = models.IntegerField(_('独立访客数'), default=0)
    sessions = models.IntegerField(_('会话数'), default=0)
    new_users = models.IntegerField(_('新用户数'), default=0)
    active_users = models.IntegerField(_('活跃用户数'), default=0)
    product_views = models.IntegerField(_('商品浏览量'), default=0)
    cart_adds = models.IntegerField(_('加购次数'), default=0)
    cart_removes = models.IntegerField(_('移除购物车次数'), default=0)
    order_creates = models.IntegerField(_('创建订单数'), default=0)
    order_pays = models.IntegerField(_('支付订单数'), default=0)
    total_sales = models.DecimalField(_('总销售额'), max_digits=12, decimal_places=2, default=0)
    avg_order_value = models.DecimalField(_('客单价'), max_digits=10, decimal_places=2, default=0)
    avg_stay_duration = models.FloatField(_('平均停留时长(秒)'), default=0)
    conversion_rate = models.FloatField(_('转化率'), default=0)
    bounce_rate = models.FloatField(_('跳出率'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'daily_statistics'
        verbose_name = _('日统计数据')
        verbose_name_plural = _('日统计数据列表')
        ordering = ['-date']
    
    def __str__(self):
        return str(self.date)
