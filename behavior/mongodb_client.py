import pymongo
from django.conf import settings


class MongoDBManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._connect()
    
    def _connect(self):
        config = settings.MONGODB_CONFIG
        connection_kwargs = {
            'host': config['host'],
            'port': config['port'],
        }
        if config.get('username') and config.get('password'):
            connection_kwargs['username'] = config['username']
            connection_kwargs['password'] = config['password']
        
        self.client = pymongo.MongoClient(**connection_kwargs)
        self.db = self.client[config['db_name']]
    
    def get_collection(self, collection_name):
        return self.db[collection_name]
    
    def insert_one(self, collection_name, document):
        collection = self.get_collection(collection_name)
        return collection.insert_one(document)
    
    def insert_many(self, collection_name, documents):
        collection = self.get_collection(collection_name)
        return collection.insert_many(documents)
    
    def find(self, collection_name, query=None, projection=None, sort=None, limit=0, skip=0):
        collection = self.get_collection(collection_name)
        cursor = collection.find(query or {}, projection or {})
        
        if sort:
            cursor = cursor.sort(sort)
        if skip:
            cursor = cursor.skip(skip)
        if limit:
            cursor = cursor.limit(limit)
        
        return list(cursor)
    
    def find_one(self, collection_name, query=None, projection=None):
        collection = self.get_collection(collection_name)
        return collection.find_one(query or {}, projection or {})
    
    def update_one(self, collection_name, query, update):
        collection = self.get_collection(collection_name)
        return collection.update_one(query, update)
    
    def update_many(self, collection_name, query, update):
        collection = self.get_collection(collection_name)
        return collection.update_many(query, update)
    
    def delete_one(self, collection_name, query):
        collection = self.get_collection(collection_name)
        return collection.delete_one(query)
    
    def delete_many(self, collection_name, query):
        collection = self.get_collection(collection_name)
        return collection.delete_many(query)
    
    def count_documents(self, collection_name, query=None):
        collection = self.get_collection(collection_name)
        return collection.count_documents(query or {})
    
    def aggregate(self, collection_name, pipeline):
        collection = self.get_collection(collection_name)
        return list(collection.aggregate(pipeline))
    
    def close(self):
        if self.client:
            self.client.close()


mongodb_manager = MongoDBManager()
