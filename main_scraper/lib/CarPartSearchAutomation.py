"""
Car-Part.com Search Automation
Automates the dropdown selection and form submission on Car-Part.com
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import logging
import time

logger = logging.getLogger(__name__)
import json
import os

class CarPartSearchAutomation:
    def __init__(self, headless=True):
        """Initialize the automation with browser options"""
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
    
    def search_parts(self, year, make, model, category, subcategory, postal_code=None):
        """
        Automate the search on Car-Part.com
        
        Args:
            year: Vehicle year (e.g., 2020)
            make: Vehicle make (e.g., "BMW")
            model: Vehicle model (e.g., "430i")
            category: Part category (e.g., "Air & Fuel")
            subcategory: Specific part (e.g., "Exhaust Fluid Pump")
            postal_code: Optional postal code for location-based search
            
        Returns:
            dict: Search results with parts data
        """
        try:
            print(f"\n🚗 Starting Car-Part.com search automation...")
            print(f"   Year: {year}, Make: {make}, Model: {model}")
            print(f"   Category: {category}, Part: {subcategory}")
            
            # Navigate to Car-Part.com
            self.driver.get(self.base_url)
            print("✅ Loaded Car-Part.com")
            time.sleep(3)
            
            # Wait for page to fully load and any animations to complete
            self.wait.until(EC.presence_of_element_located((By.ID, "yearSelect")))
            time.sleep(2)  # Extra wait for any overlays/animations
            
            print(f"📍 Current URL: {self.driver.current_url}")
            
            # This site has 3 main select buttons: yearSelect, vehicleSelect, partSelect
            
            # STEP 1: Expand Year section and select year
            print(f"🔧 Step 1: Expanding year section...")
            year_select = self.wait.until(
                EC.element_to_be_clickable((By.ID, "yearSelect"))
            )
            # Use JavaScript click to avoid overlay issues
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", year_select)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", year_select)
            time.sleep(1)
            
            print(f"🔧 Selecting year: {year}")
            year_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//input[@type='button'][@value='{year}'][@onclick='populateYear(this.value)']"))
            )
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", year_button)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", year_button)
            time.sleep(1)
            
            # STEP 2: Expand Vehicle section, select make, then model
            print(f"🔧 Step 2: Expanding vehicle section...")
            vehicle_select = self.wait.until(
                EC.element_to_be_clickable((By.ID, "vehicleSelect"))
            )
            # Use JavaScript click to avoid image overlay blocking
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", vehicle_select)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", vehicle_select)
            time.sleep(1)
            
            print(f"🔧 Selecting make: {make}")
            # Normalize make name: remove spaces (e.g., "Aston Martin" -> "AstonMartin")
            make_normalized = make.replace(" ", "")
            # Click the make section div to expand it
            make_section = self.wait.until(
                EC.element_to_be_clickable((By.ID, f"select{make_normalized}"))
            )
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", make_section)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", make_section)
            time.sleep(1)
            
            print(f"🔧 Selecting model: {model}")
            # Click the model button - it's inside a container with the same ID as make_normalized
            # The button has data-make attribute and the model name in its text
            model_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//button[@data-make='{make_normalized}'][contains(text(), '{model}')]"))
            )
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", model_button)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", model_button)
            time.sleep(1)
            
            # STEP 3: Expand Part section, select category, then specific part
            print(f"🔧 Step 3: Expanding parts section...")
            part_select = self.wait.until(
                EC.element_to_be_clickable((By.ID, "partSelect"))
            )
            # Use JavaScript click to avoid overlay blocking
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", part_select)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", part_select)
            time.sleep(1)
            
            print(f"🔧 Selecting category: {category}")
            # Map category to ID format (remove spaces & special chars)
            category_id = category.replace(" & ", "").replace(" ", "")
            category_button = self.wait.until(
                EC.element_to_be_clickable((By.ID, f"select{category_id}"))
            )
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", category_button)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", category_button)
            time.sleep(1)
            
            print(f"🔧 Selecting specific part: {subcategory}")
            part_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, f"//button[@data-group='{category_id}' and contains(text(), '{subcategory}')]"))
            )
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", part_button)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", part_button)
            time.sleep(1)
            
            # Step 4: Enter Postal Code (if provided)
            if postal_code:
                print(f"📍 Entering postal code: {postal_code}")
                zip_input = self.driver.find_element(By.NAME, "userZip")
                zip_input.clear()
                zip_input.send_keys(postal_code)
                time.sleep(0.5)
            
            # Step 5: Click Search/Submit Button
            print("🔍 Clicking initial search button...")
            search_button = self.driver.find_element(By.NAME, "Search")
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", search_button)
            time.sleep(0.5)
            self.driver.execute_script("arguments[0].click();", search_button)
            
            # Wait for intermediate page to load (the page with "Search" button)
            print("⏳ Waiting for search options page...")
            time.sleep(3)
            
            # Step 6: Click the "Search" button on the options page (if it exists)
            try:
                print("🔍 Looking for Search button on options page...")
                
                # Use a shorter wait time to check if button exists
                short_wait = WebDriverWait(self.driver, 3)
                
                try:
                    # Try to find the Search button with a short timeout
                    final_search_button = short_wait.until(
                        EC.presence_of_element_located((By.XPATH, "//input[@type='submit'][@value='Search']"))
                    )
                    
                    # If found, click it
                    if final_search_button and final_search_button.is_displayed():
                        self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", final_search_button)
                        time.sleep(0.5)
                        self.driver.execute_script("arguments[0].click();", final_search_button)
                        print("✅ Clicked final Search button")
                        time.sleep(3)
                    else:
                        print("⚠️ Search button not visible, may already be on results/form page")
                        
                except Exception:
                    print("⚠️ No Search button found - already on results/form page")
                    
            except Exception as e:
                print(f"⚠️ Note: {e}")
                print("Continuing to parse current page...")
            
            # Short wait before checking page
            time.sleep(2)
            
            # Step 7: Fill in the request form if it appears (no match page)
            try:
                print("📋 Checking for request form...")
                
                # Wait for form to be fully loaded
                time.sleep(2)
                
                # Debug: Print all input field names on the page
                try:
                    all_inputs = self.driver.find_elements(By.TAG_NAME, "input")
                    all_selects = self.driver.find_elements(By.TAG_NAME, "select")
                    all_textareas = self.driver.find_elements(By.TAG_NAME, "textarea")
                    
                    print("🔍 DEBUG: Found form fields:")
                    for inp in all_inputs:
                        field_name = inp.get_attribute("name")
                        field_type = inp.get_attribute("type")
                        if field_name:
                            print(f"   Input: name='{field_name}', type='{field_type}'")
                    for sel in all_selects:
                        field_name = sel.get_attribute("name")
                        if field_name:
                            print(f"   Select: name='{field_name}'")
                    for txt in all_textareas:
                        field_name = txt.get_attribute("name")
                        if field_name:
                            print(f"   Textarea: name='{field_name}'")
                except Exception as e:
                    print(f"   Could not list fields: {e}")
                
                # Try to find Contact Name field (exact name from HTML)
                contact_name_field = None
                try:
                    contact_name_field = self.driver.find_element(By.NAME, "Contact Name")
                except NoSuchElementException:
                    pass
                
                if contact_name_field:
                    print("📋 Request form detected - filling in details...")
                    
                    # Fill Contact Name
                    contact_name_field.clear()
                    time.sleep(0.3)
                    contact_name_field.send_keys("SHABBAS @ SOMA PAK")
                    print("   ✅ Contact Name: SHABBAS @ SOMA PAK")
                    
                    # Fill Email (field name is "MailFrom")
                    try:
                        email_field = self.driver.find_element(By.NAME, "MailFrom")
                        email_field.clear()
                        time.sleep(0.3)
                        email_field.send_keys("shabbasomapak@example.com")
                        print("   ✅ Email: shabbasomapak@example.com")
                    except Exception as e:
                        print(f"   ⚠️ Email field not found: {e}")
                    
                    # Fill State/Province (field name is "Shipping State/Province/Country")
                    try:
                        from selenium.webdriver.support.ui import Select
                        state_field = self.driver.find_element(By.NAME, "Shipping State/Province/Country")
                        state_select = Select(state_field)
                        state_select.select_by_value("CA")
                        print("   ✅ State: California (CA)")
                    except Exception as e:
                        print(f"   ⚠️ State field not found: {e}")
                    
                    # Fill Postal Code (exact field name)
                    try:
                        zip_field = self.driver.find_element(By.NAME, "Postal Code")
                        zip_field.clear()
                        time.sleep(0.3)
                        zip_field.send_keys("94103")
                        print("   ✅ Postal Code: 94103")
                    except Exception as e:
                        print(f"   ⚠️ Postal Code field not found: {e}")
                    
                    # Fill Business Type (set to "Consumer")
                    try:
                        from selenium.webdriver.support.ui import Select
                        business_field = self.driver.find_element(By.NAME, "Business Type")
                        business_select = Select(business_field)
                        business_select.select_by_value("Consumer")
                        print("   ✅ Business Type: Consumer")
                    except Exception as e:
                        print(f"   ⚠️ Business Type field not found: {e}")
                    
                    # Fill Address in Additional Notes field (if exists)
                    try:
                        notes_field = self.driver.find_element(By.NAME, "Additional Notes and Comments")
                        notes_field.clear()
                        time.sleep(0.3)
                        notes_field.send_keys("240 12th St San Francisco CA 94103")
                        print("   ✅ Address: 240 12th St San Francisco CA 94103")
                    except Exception as e:
                        print(f"   ⚠️ Notes field not found: {e}")
                    
                    time.sleep(2)
                    
                    # SIMULATE SUBMIT - Don't actually click
                    print("\n" + "="*60)
                    print("🎭 SIMULATING FORM SUBMISSION (NOT ACTUALLY SUBMITTING)")
                    print("="*60)
                    print("Contact Name: SHABBAS @ SOMA PAK")
                    print("Email: shabbasomapak@example.com")
                    print("Address: 240 12th St San Francisco CA 94103")
                    print("State: California (CA)")
                    print("Postal Code: 94103")
                    print("Make/Model: {}/{} {}".format(year, make, model))
                    print("Part: {} - {}".format(category, subcategory))
                    print("="*60)
                    print("✅ Form filled successfully (not submitted)")
                    print("="*60 + "\n")
                    
                    # Wait to let user see the filled form
                    time.sleep(5)
                else:
                    print("✅ No request form found - parts may be available")
                    
            except Exception as e:
                print(f"⚠️ Note: {e}")
                print("Continuing to parse current page...")
            
            # Wait for page to be ready
            print("⏳ Page ready for review...")
            time.sleep(3)
            
            # Parse results
            results = self._parse_results()
            
            print(f"✅ Found {len(results)} parts")
            return {
                "success": True,
                "count": len(results),
                "results": results,
                "search_criteria": {
                    "year": year,
                    "make": make,
                    "model": model,
                    "category": category,
                    "subcategory": subcategory,
                    "postal_code": postal_code
                }
            }
            
        except TimeoutException as e:
            print(f"❌ Timeout error: {e}")
            # Save page HTML for debugging
            try:
                with open("debug_page.html", "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                print("📄 Page HTML saved to debug_page.html")
            except Exception as e:
                logger.debug("Could not save debug page HTML: %s", e)
            return {"success": False, "error": "Timeout waiting for element", "details": str(e)}
        
        except NoSuchElementException as e:
            print(f"❌ Element not found: {e}")
            
            return {"success": False, "error": "Element not found", "details": str(e)}
        
        except Exception as e:
            print(f"❌ Error during search: {e}")
            
            return {"success": False, "error": str(e)}
    
    def _parse_results(self):
        """Parse the search results from the page"""
        results = []
        
        try:
            # Wait for results table to load
            results_table = self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "table"))
            )
            
            # Find all result rows
            rows = results_table.find_elements(By.TAG_NAME, "tr")
            
            for row in rows[1:]:  # Skip header row
                cells = row.find_elements(By.TAG_NAME, "td")
                
                if len(cells) >= 5:
                    result = {
                        "part_name": cells[0].text.strip(),
                        "location": cells[1].text.strip(),
                        "price": cells[2].text.strip(),
                        "condition": cells[3].text.strip(),
                        "details": cells[4].text.strip()
                    }
                    results.append(result)
            
        except Exception as e:
            print(f"⚠️ Warning: Could not parse results table: {e}")
            # Try alternative parsing method
            try:
                # Get all visible text as fallback
                page_text = self.driver.find_element(By.TAG_NAME, "body").text
                if "No parts found" in page_text or "0 results" in page_text.lower():
                    print("ℹ️ No parts found for this search")
                else:
                    print("ℹ️ Results page loaded but structure differs from expected")
            except Exception as e:
                logger.debug("Could not read results page body text: %s", e)
        
        return results
    
    def take_screenshot(self, filename="search_results.png"):
        """Take a screenshot of the current page"""
        try:
            self.driver.save_screenshot(filename)
            print(f"📸 Screenshot saved: {filename}")
            return True
        except Exception as e:
            print(f"❌ Failed to save screenshot: {e}")
            return False
    
    def get_page_html(self):
        """Get the HTML of the current page"""
        return self.driver.page_source
    
    def close(self):
        """Close the browser"""
        try:
            self.driver.quit()
            print("✅ Browser closed")
        except Exception as e:
            print(f"⚠️ Error closing browser: {e}")


def test_automation():
    """Test the automation with sample data"""
    automation = CarPartSearchAutomation(headless=True)
    
    try:
        results = automation.search_parts(
            year=2020,
            make="BMW",
            model="430i",
            category="Air & Fuel",
            subcategory="Exhaust Fluid Pump",
            postal_code="90001"
        )
        
        print("\n" + "="*60)
        print("SEARCH RESULTS:")
        print("="*60)
        print(json.dumps(results, indent=2))
        
        
        
        # Wait a bit to see the results
        input("\nPress Enter to close browser...")
        
    finally:
        automation.close()


if __name__ == "__main__":
    test_automation()
