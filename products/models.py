from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings


class Category(models.Model):
    name = models.CharField(_('分类名称'), max_length=100)
    parent = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='children',
        verbose_name=_('父级分类')
    )
    description = models.TextField(_('分类描述'), blank=True, null=True)
    icon = models.ImageField(_('分类图标'), upload_to='categories/', blank=True, null=True)
    sort_order = models.IntegerField(_('排序'), default=0)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'categories'
        verbose_name = _('商品分类')
        verbose_name_plural = _('商品分类列表')
        ordering = ['sort_order', '-created_at']
    
    def __str__(self):
        return self.name
    
    @property
    def full_path(self):
        if self.parent:
            return f'{self.parent.full_path} > {self.name}'
        return self.name


class Brand(models.Model):
    name = models.CharField(_('品牌名称'), max_length=100, unique=True)
    logo = models.ImageField(_('品牌Logo'), upload_to='brands/', blank=True, null=True)
    description = models.TextField(_('品牌描述'), blank=True, null=True)
    website = models.URLField(_('官方网站'), blank=True, null=True)
    country = models.CharField(_('所属国家'), max_length=50, blank=True, null=True)
    is_active = models.BooleanField(_('是否启用'), default=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'brands'
        verbose_name = _('品牌')
        verbose_name_plural = _('品牌列表')
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Product(models.Model):
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('active', '上架'),
        ('inactive', '下架'),
        ('out_of_stock', '缺货'),
    ]
    
    name = models.CharField(_('商品名称'), max_length=200)
    sku = models.CharField(_('商品编码'), max_length=50, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products', verbose_name=_('商品分类'))
    brand = models.ForeignKey(Brand, on_delete=models.SET_NULL, null=True, blank=True, related_name='products', verbose_name=_('品牌'))
    description = models.TextField(_('商品描述'), blank=True, null=True)
    short_description = models.CharField(_('简短描述'), max_length=500, blank=True, null=True)
    original_price = models.DecimalField(_('原价'), max_digits=10, decimal_places=2, default=0)
    current_price = models.DecimalField(_('现价'), max_digits=10, decimal_places=2, default=0)
    stock = models.IntegerField(_('库存数量'), default=0)
    sold_count = models.IntegerField(_('已售数量'), default=0)
    view_count = models.IntegerField(_('浏览次数'), default=0)
    favorite_count = models.IntegerField(_('收藏次数'), default=0)
    cart_count = models.IntegerField(_('加购次数'), default=0)
    status = models.CharField(_('商品状态'), max_length=20, choices=STATUS_CHOICES, default='draft')
    is_featured = models.BooleanField(_('是否推荐'), default=False)
    weight = models.DecimalField(_('重量(kg)'), max_digits=8, decimal_places=2, default=0, blank=True, null=True)
    dimensions = models.CharField(_('尺寸'), max_length=100, blank=True, null=True)
    keywords = models.CharField(_('关键词'), max_length=500, blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    
    class Meta:
        db_table = 'products'
        verbose_name = _('商品')
        verbose_name_plural = _('商品列表')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['sku']),
            models.Index(fields=['category']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return self.name
    
    @property
    def discount_rate(self):
        if self.original_price > 0:
            return round((1 - self.current_price / self.original_price) * 100, 1)
        return 0


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images', verbose_name=_('商品'))
    image = models.ImageField(_('商品图片'), upload_to='products/')
    alt_text = models.CharField(_('图片描述'), max_length=200, blank=True, null=True)
    is_primary = models.BooleanField(_('是否主图'), default=False)
    sort_order = models.IntegerField(_('排序'), default=0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'product_images'
        verbose_name = _('商品图片')
        verbose_name_plural = _('商品图片列表')
        ordering = ['sort_order']
    
    def __str__(self):
        return f'{self.product.name} - 图片{self.sort_order}'


class ProductAttribute(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='attributes', verbose_name=_('商品'))
    attribute_name = models.CharField(_('属性名称'), max_length=100)
    attribute_value = models.CharField(_('属性值'), max_length=500)
    sort_order = models.IntegerField(_('排序'), default=0)
    
    class Meta:
        db_table = 'product_attributes'
        verbose_name = _('商品属性')
        verbose_name_plural = _('商品属性列表')
        ordering = ['sort_order']
        unique_together = ['product', 'attribute_name']
    
    def __str__(self):
        return f'{self.product.name} - {self.attribute_name}: {self.attribute_value}'


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorites', verbose_name=_('用户'))
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='favorited_by', verbose_name=_('商品'))
    created_at = models.DateTimeField(_('收藏时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'favorites'
        verbose_name = _('收藏')
        verbose_name_plural = _('收藏列表')
        unique_together = ['user', 'product']
        ordering = ['-created_at']
    
    def __str__(self):
        return f'{self.user.username} 收藏了 {self.product.name}'
