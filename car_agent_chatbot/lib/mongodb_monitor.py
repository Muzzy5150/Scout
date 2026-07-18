"""
MongoDB monitoring for new car appointments
"""

import time
import logging
from datetime import datetime, UTC
import certifi
from pymongo import MongoClient

logger = logging.getLogger(__name__)


class MongoDBMonitor:
    """Monitor MongoDB for new document insertions"""
    
    def __init__(self, uri, database, collection_name, polling_interval=10):
        """
        Initialize MongoDB monitor
        
        Args:
            uri: MongoDB connection URI
            database: Database name
            collection_name: Collection name
            polling_interval: Seconds between polls (for standalone MongoDB)
        """
        self.client = MongoClient(uri, tlsCAFile=certifi.where())
        self.db = self.client[database]
        self.collection = self.db[collection_name]
        self.polling_interval = polling_interval
        self.last_check_time = datetime.now(UTC)
    
    def check_replica_set(self):
        """
        Check if MongoDB is running as a replica set
        
        Returns:
            bool: True if replica set, False if standalone
        """
        try:
            server_status = self.db.command('serverStatus')
            return 'repl' in server_status and server_status['repl'].get('setName')
        except Exception as e:
            logger.warning(f"Could not determine MongoDB topology: {str(e)}")
            return False
    
    def monitor_with_polling(self, callback):
        """
        Monitor MongoDB for new documents using polling (works with standalone MongoDB)
        
        Args:
            callback: Function to call when new document found (receives document as arg)
        """
        logger.info("Starting MongoDB polling monitoring...")
        logger.info(f"Polling interval: {self.polling_interval} seconds")
        
        # Initialize: Mark current time to avoid processing old records
        self.last_check_time = datetime.now(UTC)
        logger.info(f"Initialized polling from: {self.last_check_time}")
        
        while True:
            try:
                current_time = datetime.now(UTC)
                
                # Find new documents
                new_docs = list(self.collection.find().sort('_id', -1).limit(10))
                
                # Filter by time in memory (safer approach for first run)
                for doc in new_docs:
                    # MongoDB ObjectId generation_time is timezone-aware (UTC)
                    doc_time = doc['_id'].generation_time
                    
                    if doc_time > self.last_check_time:
                        logger.info(f"Found new document: {doc.get('_id')} (created at {doc_time})")
                        
                        # Call the callback with the new document
                        callback(doc)
                        
                        # Mark as notified in database
                        try:
                            self.collection.update_one(
                                {'_id': doc['_id']},
                                {'$set': {'notification_sent': True, 'notification_sent_at': datetime.now(UTC)}}
                            )
                        except Exception as e:
                            logger.warning(f"Could not mark document as notified: {str(e)}")
                
                # Update last check time
                self.last_check_time = current_time
                
                # Wait before next poll
                time.sleep(self.polling_interval)
                
            except Exception as e:
                logger.error(f"Error in polling monitoring: {str(e)}")
                time.sleep(self.polling_interval)
    
    def monitor_with_changestream(self, callback):
        """
        Monitor MongoDB for new document insertions using change streams (requires replica set)
        
        Args:
            callback: Function to call when new document found (receives document as arg)
        """
        try:
            logger.info("Starting MongoDB change stream monitoring...")
            
            # Create change stream for insert operations only
            with self.collection.watch([{'$match': {'operationType': 'insert'}}]) as stream:
                logger.info("Change stream established. Monitoring for new appointments...")
                
                for change in stream:
                    try:
                        logger.info(f"Detected new insert: {change['fullDocument'].get('_id')}")
                        callback(change['fullDocument'])
                    except Exception as e:
                        logger.error(f"Error handling change event: {str(e)}")
                        
        except Exception as e:
            logger.error(f"Error in MongoDB change stream monitoring: {str(e)}")
            logger.info("Falling back to polling mode...")
            self.monitor_with_polling(callback)
    
    def start_monitoring(self, callback):
        """
        Start MongoDB monitoring - automatically chooses between change streams and polling
        
        Args:
            callback: Function to call when new document found (receives document as arg)
        """
        # Check if replica set is available
        is_replica_set = self.check_replica_set()
        
        if is_replica_set:
            logger.info("✓ Replica set detected - using change streams")
            self.monitor_with_changestream(callback)
        else:
            logger.info("✗ Standalone MongoDB detected - using polling mode")
            logger.info("Tip: For production, consider using a MongoDB replica set for better performance")
            self.monitor_with_polling(callback)
