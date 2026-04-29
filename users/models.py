from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    GENDER_CHOICES = [
        ('M', '男'),
        ('F', '女'),
        ('U', '未知'),
    ]
    
    phone = models.CharField(_('手机号'), max_length=11, blank=True, null=True, unique=True)
    avatar = models.ImageField(_('头像'), upload_to='avatars/', blank=True, null=True)
    gender = models.CharField(_('性别'), max_length=1, choices=GENDER_CHOICES, default='U')
    birthday = models.DateField(_('生日'), blank=True, null=True)
    address = models.TextField(_('收货地址'), blank=True, null=True)
    level = models.IntegerField(_('用户等级'), default=1)
    points = models.IntegerField(_('积分'), default=0)
    created_at = models.DateTimeField(_('注册时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    last_login_time = models.DateTimeField(_('最后登录时间'), blank=True, null=True)
    
    class Meta:
        db_table = 'users'
        verbose_name = _('用户')
        verbose_name_plural = _('用户列表')
    
    def __str__(self):
        return self.username


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name=_('用户'))
    profession = models.CharField(_('职业'), max_length=50, blank=True, null=True)
    education = models.CharField(_('学历'), max_length=50, blank=True, null=True)
    income_level = models.CharField(_('收入水平'), max_length=50, blank=True, null=True)
    interests = models.TextField(_('兴趣爱好'), blank=True, null=True)
    shopping_preferences = models.TextField(_('购物偏好'), blank=True, null=True)
    
    class Meta:
        db_table = 'user_profiles'
        verbose_name = _('用户资料')
        verbose_name_plural = _('用户资料列表')
    
    def __str__(self):
        return f'{self.user.username}的资料'


class UserTag(models.Model):
    TAG_TYPE_CHOICES = [
        ('price', '价格敏感型'),
        ('category', '品类偏好型'),
        ('frequency', '购买频率型'),
        ('activity', '活跃程度型'),
        ('loyalty', '忠诚度型'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tags', verbose_name=_('用户'))
    tag_name = models.CharField(_('标签名称'), max_length=100)
    tag_type = models.CharField(_('标签类型'), max_length=20, choices=TAG_TYPE_CHOICES)
    tag_value = models.CharField(_('标签值'), max_length=100, blank=True, null=True)
    confidence = models.FloatField(_('置信度'), default=0.0)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    
    class Meta:
        db_table = 'user_tags'
        verbose_name = _('用户标签')
        verbose_name_plural = _('用户标签列表')
        unique_together = ['user', 'tag_name']
    
    def __str__(self):
        return f'{self.user.username} - {self.tag_name}'
