from rest_framework import serializers
from .models import (
    Category, Brand, Product, ProductImage, 
    ProductAttribute, Favorite
)


class CategorySerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'parent', 'description', 'icon', 'sort_order', 'is_active', 'children']
    
    def get_children(self, obj):
        children = obj.children.filter(is_active=True)
        return CategorySerializer(children, many=True).data


class CategorySimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ['id', 'name', 'logo', 'description', 'website', 'country', 'is_active']


class BrandSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ['id', 'name', 'logo']


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_primary', 'sort_order']


class ProductAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductAttribute
        fields = ['id', 'attribute_name', 'attribute_value', 'sort_order']


class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySimpleSerializer(read_only=True)
    brand = BrandSimpleSerializer(read_only=True)
    primary_image = serializers.SerializerMethodField()
    discount_rate = serializers.FloatField(read_only=True)
    
    class Meta:
        model = Product
        fields = [
            'id', 'name', 'sku', 'category', 'brand', 'short_description',
            'original_price', 'current_price', 'sold_count', 'view_count',
            'favorite_count', 'status', 'is_featured', 'primary_image',
            'discount_rate', 'created_at'
        ]
    
    def get_primary_image(self, obj):
        primary_image = obj.images.filter(is_primary=True).first()
        if primary_image:
            return ProductImageSerializer(primary_image).data
        first_image = obj.images.first()
        if first_image:
            return ProductImageSerializer(first_image).data
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySimpleSerializer(read_only=True)
    brand = BrandSimpleSerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    attributes = ProductAttributeSerializer(many=True, read_only=True)
    discount_rate = serializers.FloatField(read_only=True)
    is_favorited = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = [
            'id', 'name', 'sku', 'category', 'brand', 'description', 
            'short_description', 'original_price', 'current_price', 
            'stock', 'sold_count', 'view_count', 'favorite_count', 
            'cart_count', 'status', 'is_featured', 'weight', 'dimensions',
            'keywords', 'images', 'attributes', 'discount_rate', 
            'is_favorited', 'created_at', 'updated_at'
        ]
    
    def get_is_favorited(self, obj):
        user = self.context.get('request').user if self.context.get('request') else None
        if user and user.is_authenticated:
            return Favorite.objects.filter(user=user, product=obj).exists()
        return False


class ProductCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'category', 'brand', 'description', 
            'short_description', 'original_price', 'current_price', 
            'stock', 'status', 'is_featured', 'weight', 'dimensions',
            'keywords'
        ]


class FavoriteSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)
    product_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Favorite
        fields = ['id', 'product', 'product_id', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def create(self, validated_data):
        product_id = validated_data.pop('product_id')
        from products.models import Product
        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            raise serializers.ValidationError({'product_id': '商品不存在'})
        
        favorite, created = Favorite.objects.get_or_create(
            user=validated_data['user'],
            product=product
        )
        if not created:
            raise serializers.ValidationError({'error': '已收藏该商品'})
        return favorite
