"""
Car-Part.com Data Scraper
Scrapes all years and extracts make, model, category, and parts data
Saves data to MongoDB for year-specific filtering
"""

import certifi
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import json
from datetime import datetime
from pymongo import MongoClient
from typing import Dict, List, Optional
import os

from lib.utils import is_headless_enabled

class CarPartDataScraper:
    def __init__(self, mongodb_url: str = "mongodb://localhost:27017/", database_name: str = "car_dealership", headless: bool = True):
        """Initialize the scraper with browser and database connection"""
        # Setup browser
        options = webdriver.ChromeOptions()
        options.add_argument("--headless")
        # Force headless permanently (no toggle)
        try:
            options.add_argument('--headless=new')
        except Exception:
            try:
                options.add_argument('--headless')
            except Exception:
                pass
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-logging')
        options.add_argument('--log-level=3')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 15)
        self.base_url = "https://www.car-part.com/mobile/index.htm"
        
        # Setup database
        self.client = MongoClient(mongodb_url, tlsCAFile=certifi.where())
        self.db = self.client[database_name]
        self.collection = self.db["car_parts_catalog"]
        
        # Create indexes for efficient querying
        self.collection.create_index("year", unique=True)
        self.collection.create_index([("year", 1), ("make", 1)])
        self.collection.create_index([("year", 1), ("make", 1), ("model", 1)])
        
        print(f"✅ Connected to MongoDB: {database_name}")
    
    def scrape_all_years(self):
        """Scrape data for all available years"""
        try:
            print("\n🚗 Starting Car-Part.com comprehensive data scraping...")
            
            # Navigate to Car-Part.com
            self.driver.get(self.base_url)
            print("✅ Loaded Car-Part.com")
            time.sleep(3)
            
            # Wait for page to fully load
            self.wait.until(EC.presence_of_element_located((By.ID, "yearSelect")))
            time.sleep(2)
            
            # Get all available years
            years = self._get_all_years()
            print(f"📅 Found {len(years)} years to scrape")
            
            # Scrape each year
            for idx, year in enumerate(years, 1):
                print(f"\n{'='*60}")
                print(f"Processing Year {year} ({idx}/{len(years)})")
                print(f"{'='*60}")
                
                try:
                    year_data = self.scrape_year(year)
                    
                    if year_data:
                        # Save to database
                        self._save_to_database(year_data)
                        print(f"✅ Year {year} scraped and saved successfully")
                        print(f"   - Makes: {len(year_data['makes'])}")
                        print(f"   - Models: {sum(len(models) for models in year_data['models_by_make'].values())}")
                        print(f"   - Categories: {len(year_data['categories'])}")
                    
                    # Small delay between years
                    time.sleep(2)
                    
                except Exception as e:
                    print(f"❌ Error scraping year {year}: {e}")
                    continue
            
            print(f"\n{'='*60}")
            print("✅ ALL YEARS SCRAPED SUCCESSFULLY!")
            print(f"{'='*60}")
            
            # Generate summary
            self._print_summary()
            
        except Exception as e:
            print(f"❌ Fatal error during scraping: {e}")
            raise
        finally:
            self.close()
    
    def _get_all_years(self) -> List[int]:
        """Extract all available years from the page"""
        try:
            # Expand year section
            year_select = self.wait.until(
                EC.element_to_be_clickable((By.ID, "yearSelect"))
            )
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", year_select)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", year_select)
            time.sleep(1)
            
            # Get page HTML
            html = self.driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            
            # Find all year buttons
            year_buttons = soup.find_all('input', {'type': 'button', 'onclick': lambda x: x and 'populateYear' in x})
            years = []
            
            for button in year_buttons:
                year_value = button.get('value')
                if year_value and year_value.isdigit():
                    years.append(int(year_value))
            
            # Sort years in descending order (newest first)
            years.sort(reverse=True)
            
            return years
            
        except Exception as e:
            print(f"❌ Error getting years: {e}")
            return []
    
    def scrape_year(self, year: int) -> Optional[Dict]:
        """Scrape all data for a specific year"""
        try:
            print(f"🔍 Scraping data for year {year}...")
            
            # Reload page for fresh state
            self.driver.get(self.base_url)
            time.sleep(2)
            self.wait.until(EC.presence_of_element_located((By.ID, "yearSelect")))
            time.sleep(2)
            
            # Expand year section
            year_select = self.wait.until(
                EC.element_to_be_clickable((By.ID, "yearSelect"))
            )
            self.driver.execute_script("arguments[0].click();", year_select)
            time.sleep(1)
            
            # Click the specific year
            year_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//input[@type='button'][@value='{year}'][@onclick='populateYear(this.value)']"))
            )
            self.driver.execute_script("arguments[0].click();", year_button)
            time.sleep(2)  # Wait for dynamic content to load
            
            # Now expand vehicle section to load make/model data
            vehicle_select = self.wait.until(
                EC.element_to_be_clickable((By.ID, "vehicleSelect"))
            )
            self.driver.execute_script("arguments[0].click();", vehicle_select)
            time.sleep(2)  # Wait for all makes/models to load
            
            # Get the HTML after year is selected and vehicle section is expanded
            html = self.driver.page_source
            
            # Parse the data
            data = self._parse_html(html, year)
            
            return data
            
        except Exception as e:
            print(f"❌ Error scraping year {year}: {e}")
            return None
    
    def _parse_html(self, html: str, year: int) -> Dict:
        """Parse HTML to extract makes, models, categories, and parts"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # Initialize data structure
        data = {
            "year": year,
            "scraped_at": datetime.now().isoformat(),
            "makes": [],
            "models_by_make": {},
            "categories": [],
            "subcategories_by_category": {}
        }
        
        # Extract Makes and Models from vehicleSearchContainer section ONLY
        print(f"   📊 Parsing makes and models...")
        
        # Find the vehicle search container to limit scope
        vehicle_container = soup.find('div', id='vehicleSearchContainer')
        if vehicle_container:
            # Get the parent that contains all vehicle-related divs
            vehicle_parent = vehicle_container.parent
            if vehicle_parent:
                # Find all divs with class="selectSecondary" that have data-make buttons (vehicles only)
                all_secondary_divs = vehicle_parent.find_all('div', class_='selectSecondary')
                
                for make_div in all_secondary_divs:
                    make_id = make_div.get('id', '').replace('select', '')
                    if make_id:
                        # Check if this div has a corresponding container with data-make buttons
                        model_container = soup.find('div', id=make_id)
                        
                        if model_container:
                            # Check if it has buttons with data-make attribute (vehicles have this)
                            model_buttons = model_container.find_all('button', attrs={'data-make': True})
                            
                            # Only process if it has data-make buttons (this means it's a vehicle make)
                            if model_buttons:
                                make_name = make_div.get_text(strip=True)
                                
                                if make_name and make_name not in data["makes"]:
                                    data["makes"].append(make_name)
                                    data["models_by_make"][make_name] = []
                                    
                                    for button in model_buttons:
                                        model_text = button.get_text(strip=True)
                                        if model_text and model_text not in data["models_by_make"][make_name]:
                                            data["models_by_make"][make_name].append(model_text)
        
        # Sort makes alphabetically
        data["makes"].sort()
        
        # Sort models for each make
        for make in data["models_by_make"]:
            data["models_by_make"][make].sort()
        
        # Extract Categories and Parts (these don't change by year, but we'll scrape them anyway)
        print(f"   📊 Parsing categories and parts...")
        
        try:
            # Find all divs with class="selectSecondary"
            all_secondary_divs = soup.find_all('div', class_='selectSecondary')
            
            for category_div in all_secondary_divs:
                category_id = category_div.get('id', '').replace('select', '')
                if category_id:
                    # Check if this div has a corresponding container with data-group buttons
                    subcat_container = soup.find('div', id=category_id)
                    
                    if subcat_container:
                        # Check if it has buttons with data-group attribute (parts have this, not vehicles)
                        subcat_buttons = subcat_container.find_all('button', attrs={'data-group': True})
                        
                        # Only process if it has data-group buttons (this means it's a parts category)
                        if subcat_buttons:
                            category_name = category_div.get_text(strip=True)
                            
                            if category_name and category_name not in data["categories"]:
                                data["categories"].append(category_name)
                                data["subcategories_by_category"][category_name] = []
                                
                                for button in subcat_buttons:
                                    subcat_text = button.get_text(strip=True)
                                    if subcat_text and subcat_text not in data["subcategories_by_category"][category_name]:
                                        data["subcategories_by_category"][category_name].append(subcat_text)
        
        except Exception as e:
            print(f"   ⚠️ Warning: Could not parse all categories: {e}")
        
        # Sort categories
        data["categories"].sort()
        
        # Sort subcategories for each category
        for category in data["subcategories_by_category"]:
            data["subcategories_by_category"][category].sort()
        
        return data
    
    def _save_to_database(self, year_data: Dict):
        """Save year data to MongoDB"""
        try:
            # Use upsert to update if year already exists
            self.collection.update_one(
                {"year": year_data["year"]},
                {"$set": year_data},
                upsert=True
            )
            print(f"   💾 Saved to database: Year {year_data['year']}")
            
        except Exception as e:
            print(f"   ❌ Error saving to database: {e}")
            raise
    
    def _print_summary(self):
        """Print summary of scraped data"""
        try:
            total_years = self.collection.count_documents({})
            
            print(f"\n📊 SCRAPING SUMMARY:")
            print(f"   Total Years in Database: {total_years}")
            
            # Get sample data
            sample = self.collection.find_one(sort=[("year", -1)])
            if sample:
                print(f"   Latest Year: {sample['year']}")
                print(f"   Sample Makes: {len(sample.get('makes', []))}")
                print(f"   Sample Models: {sum(len(models) for models in sample.get('models_by_make', {}).values())}")
            
        except Exception as e:
            print(f"⚠️ Error printing summary: {e}")
    
    def close(self):
        """Close browser and database connections"""
        try:
            self.driver.quit()
            self.client.close()
            print("\n✅ Browser and database connections closed")
        except Exception as e:
            print(f"⚠️ Error closing connections: {e}")


def main():
    """Main function to run the scraper"""
    print("="*60)
    print("CAR-PART.COM COMPREHENSIVE DATA SCRAPER")
    print("="*60)
    
    # Initialize scraper
    scraper = CarPartDataScraper(
        mongodb_url="mongodb://localhost:27017/",
        database_name="car_dealership",
        headless=True  # Set to False to watch the browser
    )
    
    # Run scraping
    scraper.scrape_all_years()


if __name__ == "__main__":
    main()
