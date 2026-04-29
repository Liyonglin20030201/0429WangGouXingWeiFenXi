from django.contrib import admin
from .models import (
    Category, Brand, Product, ProductImage, 
    ProductAttribute, Favorite
)


class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'sort_order', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['sort_order', 'created_at']
    list_editable = ['sort_order', 'is_active']


class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'country', 'is_active', 'created_at']
    list_filter = ['is_active', 'country', 'created_at']
    search_fields = ['name', 'description', 'country']
    ordering = ['name']
    list_editable = ['is_active']


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'is_primary', 'sort_order']


class ProductAttributeInline(admin.TabularInline):
    model = ProductAttribute
    extra = 1
    fields = ['attribute_name', 'attribute_value', 'sort_order']


class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'category', 'brand', 'current_price', 
                    'original_price', 'stock', 'sold_count', 'view_count', 
                    'status', 'is_featured', 'created_at']
    list_filter = ['status', 'is_featured', 'category', 'brand', 'created_at']
    search_fields = ['name', 'sku', 'description', 'keywords']
    readonly_fields = ['view_count', 'favorite_count', 'cart_count', 'sold_count']
    inlines = [ProductImageInline, ProductAttributeInline]
    list_editable = ['status', 'is_featured', 'current_price', 'original_price', 'stock']
    date_hierarchy = 'created_at'
    raw_id_fields = ['category', 'brand']
    autocomplete_fields = ['category', 'brand']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('name', 'sku', 'category', 'brand')
        }),
        ('描述信息', {
            'fields': ('short_description', 'description')
        }),
        ('价格与库存', {
            'fields': ('original_price', 'current_price', 'stock')
        }),
        ('统计信息', {
            'fields': ('sold_count', 'view_count', 'favorite_count', 'cart_count'),
            'classes': ('collapse',)
        }),
        ('状态设置', {
            'fields': ('status', 'is_featured')
        }),
        ('其他信息', {
            'fields': ('weight', 'dimensions', 'keywords'),
            'classes': ('collapse',)
        }),
    )


class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'product__name']
    date_hierarchy = 'created_at'
    raw_id_fields = ['user', 'product']


admin.site.register(Category, CategoryAdmin)
admin.site.register(Brand, BrandAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(Favorite, FavoriteAdmin)
