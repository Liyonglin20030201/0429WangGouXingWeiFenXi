import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from decimal import Decimal
from behavior.mongodb_client import mongodb_manager
from behavior.models import BehaviorEvent
from users.models import User, UserTag
from products.models import Product, Category
from orders.models import Order, OrderItem


class DataCleaner:
    
    @staticmethod
    def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        
        duplicates_before = len(df)
        df = df.drop_duplicates(subset=['user_id', 'session_id', 'behavior_type', 'event_time'], 
                                 keep='first')
        duplicates_after = len(df)
        
        return df
    
    @staticmethod
    def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        
        if 'user_id' in df.columns:
            df['user_id'] = df['user_id'].fillna(0)
        
        if 'session_id' in df.columns:
            df['session_id'] = df['session_id'].fillna('unknown')
        
        if 'stay_duration' in df.columns:
            df['stay_duration'] = df['stay_duration'].fillna(0)
        
        if 'product_id' in df.columns:
            df['product_id'] = df['product_id'].fillna(0)
        
        return df
    
    @staticmethod
    def validate_behavior_types(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty or 'behavior_type' not in df.columns:
            return df
        
        valid_types = [
            'view', 'click', 'search', 'favorite', 'unfavorite',
            'cart_add', 'cart_remove', 'cart_update',
            'order_create', 'order_pay', 'order_cancel',
            'login', 'logout', 'register'
        ]
        
        df = df[df['behavior_type'].isin(valid_types)]
        
        return df
    
    @staticmethod
    def validate_timestamps(df: pd.DataFrame, 
                            start_date: Optional[datetime] = None,
                            end_date: Optional[datetime] = None) -> pd.DataFrame:
        if df.empty or 'event_time' not in df.columns:
            return df
        
        df['event_time'] = pd.to_datetime(df['event_time'])
        
        if start_date:
            df = df[df['event_time'] >= start_date]
        
        if end_date:
            df = df[df['event_time'] <= end_date]
        
        return df
    
    @staticmethod
    def remove_anomalies(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        
        if 'stay_duration' in df.columns:
            df = df[(df['stay_duration'] >= 0) & (df['stay_duration'] <= 86400)]
        
        if 'cart_quantity' in df.columns:
            df = df[df['cart_quantity'].between(0, 1000, inclusive='both')]
        
        if 'order_amount' in df.columns:
            df = df[df['order_amount'] >= 0]
        
        return df
    
    @staticmethod
    def add_derived_fields(df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        
        if 'event_time' in df.columns:
            df['event_time'] = pd.to_datetime(df['event_time'])
            df['date'] = df['event_time'].dt.date
            df['hour'] = df['event_time'].dt.hour
            df['day_of_week'] = df['event_time'].dt.dayofweek
            df['is_weekend'] = df['day_of_week'].isin([5, 6])
        
        if 'page_url' in df.columns:
            df['page_path'] = df['page_url'].apply(lambda x: x.split('?')[0] if pd.notna(x) else x)
        
        return df
    
    @classmethod
    def clean_data(cls, df: pd.DataFrame, 
                    start_date: Optional[datetime] = None,
                    end_date: Optional[datetime] = None) -> pd.DataFrame:
        if df.empty:
            return df
        
        df = cls.remove_duplicates(df)
        df = cls.handle_missing_values(df)
        df = cls.validate_behavior_types(df)
        df = cls.validate_timestamps(df, start_date, end_date)
        df = cls.remove_anomalies(df)
        df = cls.add_derived_fields(df)
        
        return df


class BehaviorDataAnalyzer:
    
    def __init__(self):
        self.mongodb = mongodb_manager
    
    def get_behavior_data(self, 
                           start_date: datetime, 
                           end_date: datetime,
                           behavior_type: Optional[str] = None,
                           user_id: Optional[int] = None,
                           product_id: Optional[int] = None) -> pd.DataFrame:
        query = {
            'event_time': {
                '$gte': start_date,
                '$lte': end_date
            }
        }
        
        if behavior_type:
            query['behavior_type'] = behavior_type
        
        if user_id:
            query['user_id'] = user_id
        
        if product_id:
            query['product_id'] = product_id
        
        data = self.mongodb.find(BehaviorEvent.COLLECTION_NAME, query)
        
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        
        df = DataCleaner.clean_data(df, start_date, end_date)
        
        return df
    
    def calculate_user_activity(self, 
                                  start_date: datetime, 
                                  end_date: datetime) -> pd.DataFrame:
        df = self.get_behavior_data(start_date, end_date)
        
        if df.empty:
            return pd.DataFrame()
        
        user_activity = df.groupby('user_id').agg({
            'behavior_type': 'count',
            'event_time': ['min', 'max'],
            'session_id': 'nunique',
            'stay_duration': 'sum'
        }).reset_index()
        
        user_activity.columns = [
            'user_id', 'total_actions', 'first_active_time', 
            'last_active_time', 'session_count', 'total_stay_duration'
        ]
        
        user_activity['activity_level'] = pd.cut(
            user_activity['total_actions'],
            bins=[0, 10, 50, 100, np.inf],
            labels=['低活跃', '中活跃', '高活跃', '核心用户']
        )
        
        return user_activity
    
    def calculate_product_hotness(self, 
                                    start_date: datetime, 
                                    end_date: datetime,
                                    top_n: int = 100) -> pd.DataFrame:
        df = self.get_behavior_data(start_date, end_date)
        
        if df.empty or 'product_id' not in df.columns:
            return pd.DataFrame()
        
        product_df = df[df['product_id'] > 0].copy()
        
        if product_df.empty:
            return pd.DataFrame()
        
        product_stats = product_df.groupby('product_id').agg({
            'behavior_type': lambda x: pd.Series([
                (x == 'view').sum(),
                (x == 'click').sum(),
                (x == 'favorite').sum(),
                (x == 'cart_add').sum(),
                (x == 'order_pay').sum()
            ])
        }).reset_index()
        
        product_stats[['view_count', 'click_count', 'favorite_count', 'cart_count', 'buy_count']] = (
            pd.DataFrame(product_stats['behavior_type'].tolist(), index=product_stats.index)
        )
        product_stats = product_stats.drop(columns=['behavior_type'])
        
        product_stats['click_rate'] = product_stats.apply(
            lambda x: x['click_count'] / x['view_count'] if x['view_count'] > 0 else 0, axis=1
        )
        
        product_stats['cart_rate'] = product_stats.apply(
            lambda x: x['cart_count'] / x['view_count'] if x['view_count'] > 0 else 0, axis=1
        )
        
        product_stats['conversion_rate'] = product_stats.apply(
            lambda x: x['buy_count'] / x['view_count'] if x['view_count'] > 0 else 0, axis=1
        )
        
        product_stats['hotness_score'] = (
            product_stats['view_count'] * 0.1 +
            product_stats['click_count'] * 0.2 +
            product_stats['favorite_count'] * 0.3 +
            product_stats['cart_count'] * 0.4 +
            product_stats['buy_count'] * 1.0
        )
        
        product_stats = product_stats.sort_values('hotness_score', ascending=False)
        
        return product_stats.head(top_n)
    
    def calculate_funnel_analysis(self, 
                                    start_date: datetime, 
                                    end_date: datetime) -> Dict[str, Any]:
        df = self.get_behavior_data(start_date, end_date)
        
        if df.empty:
            return {
                'overall': {
                    'stages': [],
                    'conversion_rates': {},
                    'overall_conversion': 0
                },
                'by_source': [],
                'period': f'{start_date.date()} 至 {end_date.date()}'
            }
        
        funnel_stages = [
            ('view', '浏览商品'),
            ('click', '点击商品'),
            ('cart_add', '加入购物车'),
            ('order_create', '创建订单'),
            ('order_pay', '完成支付')
        ]
        
        entry_sources = [
            ('search', '搜索入口'),
            ('category', '分类入口'),
            ('recommendation', '推荐入口'),
            ('home', '首页入口'),
            ('hot', '热门商品入口'),
            ('featured', '推荐商品入口'),
            ('new', '新品入口'),
            ('direct', '直接访问'),
            ('external', '外部链接'),
            ('unknown', '未知来源'),
        ]
        
        overall_stats = self._calculate_funnel_for_group(df, funnel_stages)
        
        source_funnel_data = []
        for source_code, source_name in entry_sources:
            source_df = df[df['entry_source'] == source_code] if 'entry_source' in df.columns else df
            if not source_df.empty:
                source_stats = self._calculate_funnel_for_group(source_df, funnel_stages)
                source_funnel_data.append({
                    'source_code': source_code,
                    'source_name': source_name,
                    'stages': source_stats['stages'],
                    'conversion_rates': source_stats['conversion_rates'],
                    'overall_conversion': source_stats['overall_conversion']
                })
        
        return {
            'overall': overall_stats,
            'by_source': source_funnel_data,
            'period': f'{start_date.date()} 至 {end_date.date()}'
        }
    
    def _calculate_funnel_for_group(self, df: pd.DataFrame, 
                                       funnel_stages: List[Tuple[str, str]]) -> Dict[str, Any]:
        if df.empty:
            return {
                'stages': [],
                'conversion_rates': {},
                'overall_conversion': 0
            }
        
        stage_stats = []
        for stage_code, stage_name in funnel_stages:
            stage_df = df[df['behavior_type'] == stage_code]
            count = len(stage_df)
            unique_users = stage_df['user_id'].nunique()
            unique_sessions = stage_df['session_id'].nunique()
            
            stage_stats.append({
                'stage_code': stage_code,
                'stage_name': stage_name,
                'count': count,
                'unique_users': unique_users,
                'unique_sessions': unique_sessions
            })
        
        conversion_rates = {}
        for i in range(1, len(stage_stats)):
            prev_count = stage_stats[i-1]['count']
            current_count = stage_stats[i]['count']
            
            if prev_count > 0:
                conversion_rate = round(current_count / prev_count * 100, 2)
            else:
                conversion_rate = 0
            
            conversion_rates[f"{stage_stats[i-1]['stage_code']}_to_{stage_stats[i]['stage_code']}"] = conversion_rate
            stage_stats[i]['conversion_from_prev'] = conversion_rate
        
        view_count = stage_stats[0]['count'] if stage_stats else 0
        pay_count = stage_stats[-1]['count'] if len(stage_stats) > 0 else 0
        overall_conversion = round(pay_count / view_count * 100, 2) if view_count > 0 else 0
        
        return {
            'stages': stage_stats,
            'conversion_rates': conversion_rates,
            'overall_conversion': overall_conversion
        }
    
    def calculate_hourly_trend(self, 
                                 start_date: datetime, 
                                 end_date: datetime) -> pd.DataFrame:
        df = self.get_behavior_data(start_date, end_date)
        
        if df.empty:
            return pd.DataFrame()
        
        df['hour'] = df['event_time'].dt.hour
        
        hourly_stats = df.groupby('hour').agg({
            'behavior_type': 'count',
            'user_id': 'nunique',
            'session_id': 'nunique'
        }).reset_index()
        
        hourly_stats.columns = ['hour', 'total_actions', 'active_users', 'active_sessions']
        
        for behavior_type in ['view', 'click', 'cart_add', 'order_pay']:
            type_counts = df[df['behavior_type'] == behavior_type].groupby('hour').size()
            hourly_stats[f'{behavior_type}_count'] = hourly_stats['hour'].map(type_counts).fillna(0)
        
        return hourly_stats
    
    def calculate_daily_trend(self, 
                                start_date: datetime, 
                                end_date: datetime) -> pd.DataFrame:
        df = self.get_behavior_data(start_date, end_date)
        
        if df.empty:
            return pd.DataFrame()
        
        df['date'] = df['event_time'].dt.date
        
        daily_stats = df.groupby('date').agg({
            'behavior_type': 'count',
            'user_id': 'nunique',
            'session_id': 'nunique',
            'stay_duration': 'sum'
        }).reset_index()
        
        daily_stats.columns = [
            'date', 'total_actions', 'active_users', 
            'active_sessions', 'total_stay_duration'
        ]
        
        for behavior_type in ['view', 'click', 'favorite', 'cart_add', 'order_pay']:
            type_counts = df[df['behavior_type'] == behavior_type].groupby('date').size()
            daily_stats[f'{behavior_type}_count'] = daily_stats['date'].map(type_counts).fillna(0)
        
        return daily_stats


class UserProfiler:
    
    def __init__(self):
        self.mongodb = mongodb_manager
    
    def calculate_price_sensitivity(self, user_id: int, 
                                      start_date: datetime, 
                                      end_date: datetime) -> Dict[str, Any]:
        orders = Order.objects.filter(
            user_id=user_id,
            status__in=['paid', 'shipped', 'delivered', 'completed'],
            paid_at__gte=start_date,
            paid_at__lte=end_date
        )
        
        if not orders.exists():
            return {
                'user_id': user_id,
                'is_price_sensitive': False,
                'sensitivity_level': 'low',
                'sensitivity_score': 0,
                'metrics': {}
            }
        
        order_items = OrderItem.objects.filter(order__in=orders).select_related('product')
        
        if not order_items.exists():
            return {
                'user_id': user_id,
                'is_price_sensitive': False,
                'sensitivity_level': 'low',
                'sensitivity_score': 0,
                'metrics': {}
            }
        
        discount_rates = []
        price_ranges = []
        original_prices = []
        current_prices = []
        
        for item in order_items:
            if item.original_price > 0:
                discount_rate = (1 - float(item.current_price) / float(item.original_price)) * 100
                discount_rates.append(discount_rate)
            
            original_prices.append(float(item.original_price))
            current_prices.append(float(item.current_price))
            price_ranges.append(float(item.current_price))
        
        avg_discount_rate = np.mean(discount_rates) if discount_rates else 0
        avg_price = np.mean(current_prices) if current_prices else 0
        discount_purchase_ratio = sum(1 for dr in discount_rates if dr > 0) / len(discount_rates) if discount_rates else 0
        
        behavior_query = {
            'user_id': user_id,
            'event_time': {'$gte': start_date, '$lte': end_date},
            'behavior_type': {'$in': ['view', 'click', 'cart_add', 'order_pay']}
        }
        
        behavior_data = self.mongodb.find(BehaviorEvent.COLLECTION_NAME, behavior_query)
        
        view_count = 0
        cart_count = 0
        buy_count = 0
        
        for event in behavior_data:
            behavior_type = event.get('behavior_type')
            if behavior_type == 'view':
                view_count += 1
            elif behavior_type == 'cart_add':
                cart_count += 1
            elif behavior_type == 'order_pay':
                buy_count += 1
        
        view_to_buy_ratio = buy_count / view_count if view_count > 0 else 0
        
        sensitivity_score = 0
        
        if avg_discount_rate >= 30:
            sensitivity_score += 30
        elif avg_discount_rate >= 15:
            sensitivity_score += 15
        
        if discount_purchase_ratio >= 0.7:
            sensitivity_score += 25
        elif discount_purchase_ratio >= 0.4:
            sensitivity_score += 10
        
        if view_to_buy_ratio < 0.05:
            sensitivity_score += 20
        elif view_to_buy_ratio < 0.1:
            sensitivity_score += 10
        
        if avg_price < 50:
            sensitivity_score += 25
        elif avg_price < 100:
            sensitivity_score += 10
        
        if sensitivity_score >= 60:
            sensitivity_level = 'high'
            is_price_sensitive = True
        elif sensitivity_score >= 30:
            sensitivity_level = 'medium'
            is_price_sensitive = True
        else:
            sensitivity_level = 'low'
            is_price_sensitive = False
        
        return {
            'user_id': user_id,
            'is_price_sensitive': is_price_sensitive,
            'sensitivity_level': sensitivity_level,
            'sensitivity_score': sensitivity_score,
            'metrics': {
                'avg_discount_rate': round(avg_discount_rate, 2),
                'discount_purchase_ratio': round(discount_purchase_ratio, 2),
                'avg_purchase_price': round(avg_price, 2),
                'view_count': view_count,
                'cart_count': cart_count,
                'buy_count': buy_count,
                'view_to_buy_ratio': round(view_to_buy_ratio, 4),
                'total_orders': orders.count(),
                'total_items': order_items.count()
            }
        }
    
    def calculate_category_preference(self, user_id: int, 
                                        start_date: datetime, 
                                        end_date: datetime) -> Dict[str, Any]:
        orders = Order.objects.filter(
            user_id=user_id,
            status__in=['paid', 'shipped', 'delivered', 'completed'],
            paid_at__gte=start_date,
            paid_at__lte=end_date
        )
        
        behavior_query = {
            'user_id': user_id,
            'event_time': {'$gte': start_date, '$lte': end_date},
            'behavior_type': {'$in': ['view', 'click', 'cart_add', 'favorite']},
            'product_id': {'$exists': True, '$ne': 0}
        }
        
        behavior_data = self.mongodb.find(BehaviorEvent.COLLECTION_NAME, behavior_query)
        
        category_stats = {}
        
        product_ids_from_behavior = []
        for event in behavior_data:
            pid = event.get('product_id')
            if pid:
                product_ids_from_behavior.append(pid)
        
        if orders.exists():
            order_items = OrderItem.objects.filter(order__in=orders).select_related('product', 'product__category')
            for item in order_items:
                if item.product and item.product.category:
                    category_id = item.product.category.id
                    category_name = item.product.category.name
                    if category_id not in category_stats:
                        category_stats[category_id] = {
                            'category_id': category_id,
                            'category_name': category_name,
                            'purchase_count': 0,
                            'purchase_quantity': 0,
                            'purchase_amount': 0,
                            'view_count': 0,
                            'click_count': 0,
                            'cart_count': 0,
                            'favorite_count': 0
                        }
                    category_stats[category_id]['purchase_count'] += 1
                    category_stats[category_id]['purchase_quantity'] += item.quantity
                    category_stats[category_id]['purchase_amount'] += float(item.subtotal)
        
        all_product_ids = product_ids_from_behavior.copy()
        if orders.exists():
            order_items = OrderItem.objects.filter(order__in=orders)
            for item in order_items:
                all_product_ids.append(item.product_id)
        
        all_product_ids = list(set(all_product_ids))
        if all_product_ids:
            products = Product.objects.filter(id__in=all_product_ids).select_related('category')
            product_category_map = {p.id: p.category for p in products if p.category}
            
            for event in behavior_data:
                pid = event.get('product_id')
                if pid in product_category_map:
                    category = product_category_map[pid]
                    category_id = category.id
                    category_name = category.name
                    
                    if category_id not in category_stats:
                        category_stats[category_id] = {
                            'category_id': category_id,
                            'category_name': category_name,
                            'purchase_count': 0,
                            'purchase_quantity': 0,
                            'purchase_amount': 0,
                            'view_count': 0,
                            'click_count': 0,
                            'cart_count': 0,
                            'favorite_count': 0
                        }
                    
                    behavior_type = event.get('behavior_type')
                    if behavior_type == 'view':
                        category_stats[category_id]['view_count'] += 1
                    elif behavior_type == 'click':
                        category_stats[category_id]['click_count'] += 1
                    elif behavior_type == 'cart_add':
                        category_stats[category_id]['cart_count'] += 1
                    elif behavior_type == 'favorite':
                        category_stats[category_id]['favorite_count'] += 1
        
        category_list = list(category_stats.values())
        
        for cat in category_list:
            total_engagement = (
                cat['view_count'] + cat['click_count'] * 2 + 
                cat['cart_count'] * 5 + cat['favorite_count'] * 3 +
                cat['purchase_count'] * 10
            )
            cat['engagement_score'] = total_engagement
        
        category_list.sort(key=lambda x: x['engagement_score'], reverse=True)
        
        preferred_category = category_list[0] if category_list else None
        
        return {
            'user_id': user_id,
            'preferred_category': preferred_category,
            'all_categories': category_list,
            'has_category_preference': len(category_list) > 0,
            'category_count': len(category_list)
        }
    
    def calculate_user_activity_level(self, user_id: int, 
                                        start_date: datetime, 
                                        end_date: datetime) -> Dict[str, Any]:
        behavior_query = {
            'user_id': user_id,
            'event_time': {'$gte': start_date, '$lte': end_date}
        }
        
        behavior_data = self.mongodb.find(BehaviorEvent.COLLECTION_NAME, behavior_query)
        
        behavior_counts = {
            'view': 0,
            'click': 0,
            'search': 0,
            'favorite': 0,
            'cart_add': 0,
            'order_create': 0,
            'order_pay': 0
        }
        
        session_ids = set()
        
        for event in behavior_data:
            behavior_type = event.get('behavior_type')
            if behavior_type in behavior_counts:
                behavior_counts[behavior_type] += 1
            
            session_id = event.get('session_id')
            if session_id:
                session_ids.add(session_id)
        
        total_actions = sum(behavior_counts.values())
        session_count = len(session_ids)
        
        if total_actions >= 100:
            activity_level = 'core'
            activity_name = '核心用户'
        elif total_actions >= 50:
            activity_level = 'high'
            activity_name = '高活跃'
        elif total_actions >= 10:
            activity_level = 'medium'
            activity_name = '中活跃'
        else:
            activity_level = 'low'
            activity_name = '低活跃'
        
        days_in_period = (end_date - start_date).days + 1
        avg_daily_actions = total_actions / days_in_period if days_in_period > 0 else 0
        
        return {
            'user_id': user_id,
            'activity_level': activity_level,
            'activity_name': activity_name,
            'total_actions': total_actions,
            'session_count': session_count,
            'avg_daily_actions': round(avg_daily_actions, 2),
            'behavior_breakdown': behavior_counts,
            'period_days': days_in_period
        }
    
    def generate_user_tags(self, user_id: int, 
                           start_date: datetime, 
                           end_date: datetime) -> List[Dict[str, Any]]:
        activity_data = self.calculate_user_activity_level(user_id, start_date, end_date)
        price_sensitivity = self.calculate_price_sensitivity(user_id, start_date, end_date)
        category_preference = self.calculate_category_preference(user_id, start_date, end_date)
        
        tags = []
        
        activity_level = activity_data['activity_level']
        activity_name = activity_data['activity_name']
        
        if price_sensitivity['is_price_sensitive']:
            sensitivity_tag = {
                'tag_name': f'{activity_name}-价格敏感',
                'tag_type': 'price',
                'tag_value': price_sensitivity['sensitivity_level'],
                'confidence': price_sensitivity['sensitivity_score'] / 100,
                'source': 'activity_price_combined'
            }
            tags.append(sensitivity_tag)
        
        if category_preference['has_category_preference']:
            preferred = category_preference['preferred_category']
            if preferred:
                category_tag = {
                    'tag_name': f'{activity_name}-品类偏好-{preferred["category_name"]}',
                    'tag_type': 'category',
                    'tag_value': preferred['category_name'],
                    'confidence': min(1.0, preferred['engagement_score'] / 100),
                    'source': 'activity_category_combined'
                }
                tags.append(category_tag)
        
        activity_tag = {
            'tag_name': f'活跃等级-{activity_name}',
            'tag_type': 'activity',
            'tag_value': activity_level,
            'confidence': 1.0,
            'source': 'activity_analysis'
        }
        tags.append(activity_tag)
        
        if price_sensitivity['is_price_sensitive']:
            price_tag = {
                'tag_name': '价格敏感度-' + ('高' if price_sensitivity['sensitivity_level'] == 'high' 
                                             else '中' if price_sensitivity['sensitivity_level'] == 'medium' 
                                             else '低'),
                'tag_type': 'price',
                'tag_value': price_sensitivity['sensitivity_level'],
                'confidence': price_sensitivity['sensitivity_score'] / 100,
                'source': 'price_analysis'
            }
            tags.append(price_tag)
        
        if category_preference['has_category_preference']:
            for i, cat in enumerate(category_preference['all_categories'][:3]):
                if i == 0:
                    pref_level = '首选'
                elif i == 1:
                    pref_level = '次选'
                else:
                    pref_level = '备选'
                
                cat_tag = {
                    'tag_name': f'品类偏好-{pref_level}-{cat["category_name"]}',
                    'tag_type': 'category',
                    'tag_value': cat['category_name'],
                    'confidence': min(1.0, cat['engagement_score'] / 100),
                    'source': 'category_analysis'
                }
                tags.append(cat_tag)
        
        return tags
    
    def save_user_tags_to_db(self, user_id: int, 
                               tags: List[Dict[str, Any]],
                               start_date: datetime,
                               end_date: datetime) -> int:
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return 0
        
        saved_count = 0
        
        for tag_data in tags:
            tag, created = UserTag.objects.update_or_create(
                user=user,
                tag_name=tag_data['tag_name'],
                defaults={
                    'tag_type': tag_data['tag_type'],
                    'tag_value': tag_data.get('tag_value'),
                    'confidence': tag_data.get('confidence', 0.0)
                }
            )
            if created:
                saved_count += 1
        
        return saved_count
    
    def generate_and_save_tags_for_all_users(self, 
                                               start_date: datetime, 
                                               end_date: datetime) -> Dict[str, Any]:
        users = User.objects.filter(is_active=True)
        
        total_users = users.count()
        processed_users = 0
        tags_created = 0
        
        for user in users:
            try:
                tags = self.generate_user_tags(user.id, start_date, end_date)
                if tags:
                    saved = self.save_user_tags_to_db(user.id, tags, start_date, end_date)
                    tags_created += saved
                processed_users += 1
            except Exception as e:
                print(f"Error processing user {user.id}: {e}")
                continue
        
        return {
            'total_users': total_users,
            'processed_users': processed_users,
            'tags_created': tags_created,
            'period': f'{start_date.date()} 至 {end_date.date()}'
        }

