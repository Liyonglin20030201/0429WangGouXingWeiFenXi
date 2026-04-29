from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from products.models import Product


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='cart',
        verbose_name=_('用户')
    )
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'carts'
        verbose_name = _('购物车')
        verbose_name_plural = _('购物车列表')
    
    def __str__(self):
        return f'{self.user.username}的购物车'
    
    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())
    
    @property
    def total_price(self):
        return sum(item.subtotal for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items', verbose_name=_('购物车'))
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_items', verbose_name=_('商品'))
    quantity = models.IntegerField(_('数量'), default=1)
    added_at = models.DateTimeField(_('添加时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'cart_items'
        verbose_name = _('购物车商品')
        verbose_name_plural = _('购物车商品列表')
        unique_together = ['cart', 'product']
        ordering = ['-added_at']
    
    def __str__(self):
        return f'{self.product.name} x {self.quantity}'
    
    @property
    def subtotal(self):
        return self.product.current_price * self.quantity


class Address(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='addresses',
        verbose_name=_('用户')
    )
    receiver_name = models.CharField(_('收货人姓名'), max_length=50)
    receiver_phone = models.CharField(_('收货人电话'), max_length=20)
    province = models.CharField(_('省份'), max_length=50)
    city = models.CharField(_('城市'), max_length=50)
    district = models.CharField(_('区/县'), max_length=50)
    detail_address = models.CharField(_('详细地址'), max_length=200)
    postal_code = models.CharField(_('邮政编码'), max_length=10, blank=True, null=True)
    is_default = models.BooleanField(_('是否默认'), default=False)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'addresses'
        verbose_name = _('收货地址')
        verbose_name_plural = _('收货地址列表')
        ordering = ['-is_default', '-created_at']
    
    def __str__(self):
        return f'{self.receiver_name} {self.receiver_phone} - {self.full_address}'
    
    @property
    def full_address(self):
        return f'{self.province}{self.city}{self.district}{self.detail_address}'
    
    def save(self, *args, **kwargs):
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).update(is_default=False)
        super().save(*args, **kwargs)


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', '待支付'),
        ('paid', '已支付'),
        ('shipped', '已发货'),
        ('delivered', '已收货'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
        ('refunded', '已退款'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('alipay', '支付宝'),
        ('wechat', '微信支付'),
        ('card', '银行卡'),
        ('cash', '货到付款'),
    ]
    
    order_no = models.CharField(_('订单号'), max_length=50, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.PROTECT, 
        related_name='orders',
        verbose_name=_('用户')
    )
    status = models.CharField(_('订单状态'), max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_method = models.CharField(_('支付方式'), max_length=20, choices=PAYMENT_METHOD_CHOICES, blank=True, null=True)
    paid_at = models.DateTimeField(_('支付时间'), blank=True, null=True)
    shipped_at = models.DateTimeField(_('发货时间'), blank=True, null=True)
    delivered_at = models.DateTimeField(_('收货时间'), blank=True, null=True)
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)
    cancelled_at = models.DateTimeField(_('取消时间'), blank=True, null=True)
    cancelled_reason = models.TextField(_('取消原因'), blank=True, null=True)
    
    receiver_name = models.CharField(_('收货人姓名'), max_length=50)
    receiver_phone = models.CharField(_('收货人电话'), max_length=20)
    receiver_address = models.TextField(_('收货地址'))
    
    subtotal = models.DecimalField(_('商品金额'), max_digits=12, decimal_places=2, default=0)
    shipping_fee = models.DecimalField(_('运费'), max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(_('优惠金额'), max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(_('订单总金额'), max_digits=12, decimal_places=2, default=0)
    paid_amount = models.DecimalField(_('实付金额'), max_digits=12, decimal_places=2, default=0)
    
    remark = models.TextField(_('订单备注'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'orders'
        verbose_name = _('订单')
        verbose_name_plural = _('订单列表')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order_no']),
            models.Index(fields=['user']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return self.order_no
    
    def save(self, *args, **kwargs):
        self.total_amount = self.subtotal + self.shipping_fee - self.discount
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items', verbose_name=_('订单'))
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='order_items', verbose_name=_('商品'))
    product_name = models.CharField(_('商品名称'), max_length=200)
    product_sku = models.CharField(_('商品编码'), max_length=50)
    product_image = models.CharField(_('商品图片'), max_length=500, blank=True, null=True)
    original_price = models.DecimalField(_('原价'), max_digits=10, decimal_places=2)
    current_price = models.DecimalField(_('成交价'), max_digits=10, decimal_places=2)
    quantity = models.IntegerField(_('购买数量'), default=1)
    subtotal = models.DecimalField(_('小计'), max_digits=12, decimal_places=2)
    
    class Meta:
        db_table = 'order_items'
        verbose_name = _('订单商品')
        verbose_name_plural = _('订单商品列表')
    
    def __str__(self):
        return f'{self.order.order_no} - {self.product_name} x {self.quantity}'


class OrderStatusHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='status_history', verbose_name=_('订单'))
    status = models.CharField(_('状态'), max_length=20, choices=Order.STATUS_CHOICES)
    description = models.TextField(_('描述'), blank=True, null=True)
    operator = models.CharField(_('操作人'), max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'order_status_history'
        verbose_name = _('订单状态历史')
        verbose_name_plural = _('订单状态历史列表')
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.order.order_no} - {self.get_status_display()}'
