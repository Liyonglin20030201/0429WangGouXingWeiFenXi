import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from behavior.mongodb_client import mongodb_manager
from behavior.models import BehaviorEvent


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
                'stages': [],
                'conversion_rates': {},
                'overall_conversion': 0
            }
        
        funnel_stages = [
            ('view', '浏览商品'),
            ('click', '点击商品'),
            ('cart_add', '加入购物车'),
            ('order_create', '创建订单'),
            ('order_pay', '完成支付')
        ]
        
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
            'overall_conversion': overall_conversion,
            'period': f'{start_date.date()} 至 {end_date.date()}'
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
