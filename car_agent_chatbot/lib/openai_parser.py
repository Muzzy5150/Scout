"""
OpenAI-based natural language parser for marketplace search queries
"""

import json
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


class OpenAIParser:
    """Parse natural language marketplace search queries using OpenAI."""
    
    def __init__(self, api_key):
        """
        Initialize OpenAI parser
        
        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
    
    def parse_car_search_query(self, user_message):
        """
        Parse user's natural language message to extract car search filters
        
        Args:
            user_message: Natural language message from user (e.g., "honda city 2010 with 10,000 miles")
            
        Returns:
            dict: Structured filter JSON, or None if parsing fails
        """
        try:
            logger.info(f"Parsing car search query: {user_message}")
            
            system_prompt = """You extract filters for searches across second-hand marketplaces. Return ONLY a JSON object and use null for missing fields.

JSON Schema:
- make_model: string containing the core free-text item query (legacy scraper field)
- query: same core free-text item query
- category: "cars-trucks" | "computers" | "electronics" | "furniture" | "tools" | "collectibles" | "general" | null
- sources: array containing "craigslist" and/or "facebook"; default ["craigslist"]
- drive: "fwd" | "rwd" | "4wd" | "awd" | null
- fuel: "gas" | "diesel" | "hybrid" | "electric" | "other" | null
- transmission: "manual" | "automatic" | "other" | null
- min_miles: integer | null
- max_miles: integer | null
- min_year: integer | null
- max_year: integer | null
- min_price: integer | null
- max_price: integer | null
- body: string or array (e.g., "sedan", ["pickup", "truck"]) | null
- paint: string or array (e.g., "silver", ["black", "white"]) | null
- cylinders: string or array (e.g., "4 cylinders") | null
- title_status: string or array (e.g., "clean", ["clean", "salvage"]) | null
- condition: string or array (e.g., "excellent", ["good", "excellent"]) | null
- purveyor: "owner" | "dealer" | null
- hasPic: boolean | null
- postedToday: boolean | null
- bundleDuplicates: boolean | null
- srchType: boolean | null
- search_distance: integer | null
- postal: string | null
- location: city, region, or postal string | null

Return ONLY the JSON object with no explanation or additional text."""
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            # Extract JSON from response
            json_str = response.choices[0].message.content.strip()
            filter_json = json.loads(json_str)
            
            logger.info(f"Extracted filters: {json.dumps(filter_json, indent=2)}")
            return filter_json
            
        except Exception as e:
            logger.error(f"Error parsing car search query: {str(e)}")
            return None
    
    def filter_relevant_results(self, user_message, results_data):
        """
        Filter search results to keep only relevant entries based on user's search query
        
        Args:
            user_message: Original user search query
            results_data: Response from scraper with 'count' and 'results'
            
        Returns:
            dict: Updated results_data with only relevant entries
        """
        try:
            if not results_data or results_data.get('count', 0) == 0:
                return results_data
            
            results = results_data.get('results', [])
            if not results:
                return results_data
            
            logger.info(f"Filtering {len(results)} results for relevance to: {user_message}")
            
            # Prepare simplified results for OpenAI (only essential fields to reduce tokens)
            simplified_results = []
            for idx, car in enumerate(results):
                simplified_results.append({
                    "index": idx,
                    "title": car.get('title', ''),
                    "category": car.get('category', ''),
                    "source": car.get('source', 'craigslist'),
                    "make": car.get('make', ''),
                    "model": car.get('model_name', ''),
                    "year": car.get('model_year', ''),
                    "price": car.get('price', ''),
                    "description": car.get('description', '')[:200]  # Limit description length
                })
            
            system_prompt = """You are a marketplace listing relevance filter. Given a user's query and listings, identify relevant items.

Return a JSON object with:
- relevant_indices: array of integers (indices of relevant results)

Be strict about product identity and category. Respect price and condition requirements when the listing includes them.

Return ONLY the JSON object."""
            
            user_prompt = f"""User search query: "{user_message}"

Marketplace results:
{json.dumps(simplified_results, indent=2)}

Return the indices of RELEVANT results only."""
            
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            # Extract relevant indices
            json_str = response.choices[0].message.content.strip()
            filter_response = json.loads(json_str)
            relevant_indices = filter_response.get('relevant_indices', [])
            
            # Filter original results
            filtered_results = [results[i] for i in relevant_indices if i < len(results)]
            
            logger.info(f"Filtered to {len(filtered_results)} relevant results (removed {len(results) - len(filtered_results)} irrelevant)")
            
            # Return updated results_data
            return {
                'count': len(filtered_results),
                'results': filtered_results
            }
            
        except Exception as e:
            logger.error(f"Error filtering results: {str(e)}")
            # Return original data if filtering fails
            return results_data
