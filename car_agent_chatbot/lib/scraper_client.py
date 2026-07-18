"""
Client for interacting with the car scraper service
"""

import json
import logging
import requests
import sseclient  # ========== SSE STREAMING IMPORT ==========

logger = logging.getLogger(__name__)


class ScraperClient:
    """Client for calling the car scraper endpoint"""
    
    def __init__(self, endpoint_url):
        """
        Initialize scraper client
        
        Args:
            endpoint_url: URL of the scraper endpoint
        """
        self.endpoint_url = endpoint_url
    
    def search_cars(self, filter_json, max_results=3):
        """
        Call the scraper endpoint with filter JSON and get car listings
        
        Args:
            filter_json: Dictionary of search filters
            max_results: Maximum results per region
            
        Returns:
            dict: Response with count and results, or None if failed
        """
        try:
            logger.info(f"Calling scraper endpoint: {self.endpoint_url}")
            logger.info(f"Filter JSON: {json.dumps(filter_json)}")
            
            response = requests.post(
                self.endpoint_url,
                json=filter_json,
                params={'max_results': max_results},
                timeout=3000  # 50 minute timeout for scraping
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Scraper returned {data.get('count', 0)} results")
                return data
            else:
                logger.error(f"Scraper endpoint error: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logger.error("Scraper endpoint timeout (5 minutes)")
            return None
        except Exception as e:
            logger.error(f"Error calling scraper endpoint: {str(e)}")
            return None

    # ========================= START: SSE STREAMING METHOD =========================
    def search_cars_streaming(self, filter_json, max_results=3):
        """
        SSE STREAMING VERSION: Stream car listings as they're found using Server-Sent Events.
        
        Args:
            filter_json: Dictionary of search filters
            max_results: Maximum results per region
            
        Yields:
            dict: Event objects as they arrive from the stream
                  Types: 'status', 'listing', 'error', 'complete'
        """
        try:
            # Convert regular endpoint to streaming endpoint
            stream_url = self.endpoint_url.replace(
                '/filter_search_and_scrape/', 
                '/filter_search_and_scrape_stream/'
            )
            
            logger.info(f"[SSE-CLIENT] ===== Starting SSE stream connection =====")
            logger.info(f"[SSE-CLIENT] Stream URL: {stream_url}")
            logger.info(f"[SSE-CLIENT] Filter JSON: {json.dumps(filter_json)}")
            logger.info(f"[SSE-CLIENT] Max results: {max_results}")
            
            response = requests.post(
                stream_url,
                json=filter_json,
                params={'max_results': max_results},
                stream=True,  # CRITICAL: Enable streaming
                timeout=3000
            )
            
            if response.status_code == 200:
                logger.info(f"[SSE-CLIENT] Connected successfully, receiving events...")
                
                # ===== FIXED: Manually parse SSE stream from response =====
                event_count = 0
                
                for line in response.iter_lines(decode_unicode=True):
                    if line and line.startswith('data: '):
                        event_count += 1
                        data_str = line[6:]  # Remove 'data: ' prefix
                        
                        try:
                            event_data = json.loads(data_str)
                            event_type = event_data.get('type', 'unknown')
                            
                            logger.info(f"[SSE-CLIENT] Event #{event_count} received: {event_type}")
                            
                            if event_type == 'listing':
                                logger.info(f"[SSE-CLIENT] *** LISTING RECEIVED ***: {event_data.get('data', {}).get('title', 'Unknown')}")
                            elif event_type == 'status':
                                logger.info(f"[SSE-CLIENT] Status update: {event_data.get('message', '')}")
                            elif event_type == 'error':
                                logger.warning(f"[SSE-CLIENT] Error event: {event_data.get('message', '')}")
                            elif event_type == 'complete':
                                logger.info(f"[SSE-CLIENT] ===== STREAM COMPLETE ===== Total: {event_data.get('total', 0)}")
                            
                            yield event_data
                            
                        except json.JSONDecodeError as je:
                            logger.error(f"[SSE-CLIENT] Failed to parse event data: {je}")
                            logger.error(f"[SSE-CLIENT] Raw data: {data_str}")
                            continue
                
                logger.info(f"[SSE-CLIENT] Stream ended, total events: {event_count}")
                
            else:
                logger.error(f"[SSE-CLIENT] Stream endpoint error: {response.status_code} - {response.text}")
                yield {'type': 'error', 'message': f'Stream failed with status {response.status_code}'}
                
        except requests.exceptions.Timeout:
            logger.error("[SSE-CLIENT] Stream timeout (50 minutes)")
            yield {'type': 'error', 'message': 'Stream timeout'}
        except Exception as e:
            logger.error(f"[SSE-CLIENT] Error in stream: {str(e)}")
            logger.exception(e)
            yield {'type': 'error', 'message': str(e)}
    # ========================= END: SSE STREAMING METHOD =========================
