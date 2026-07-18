import os
import time
import re
import dotenv
from typing import Dict, Optional

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select

dotenv.load_dotenv()

from lib.ListingDetailScraper import create_driver, close_driver


CRAIGSLIST_LOGIN = os.getenv('CRAIGSLIST_EMAIL')
CRAIGSLIST_PASSWORD = os.getenv('CRAIGSLIST_PASSWORD')


def login(driver) -> bool:
    """Log in to Craigslist with credentials from env."""
    if not CRAIGSLIST_LOGIN or not CRAIGSLIST_PASSWORD:
        raise RuntimeError('CRAIGSLIST_EMAIL and CRAIGSLIST_PASSWORD must be set in environment')
    try:
        driver.maximize_window()
        driver.get('https://accounts.craigslist.org/login/home')
        time.sleep(2)
        
        driver.find_element('id', 'inputEmailHandle').send_keys(CRAIGSLIST_LOGIN)
        driver.find_element('id', 'inputPassword').send_keys(CRAIGSLIST_PASSWORD)
        driver.find_element('xpath', "//button[contains(., 'Log in') or contains(., 'Sign in')]").click()
        time.sleep(4)
        return True
    except Exception as e:
        print(f"[ERROR] login failed: {e}")
        return False


def create_post(driver, data: Dict[str, str]) -> Optional[str]:
    """Create a Craigslist post with vehicle data. Returns post URL or None."""
    
    def _find_element_after_label(label_text, tag='input'):
        """Find input/select element following a label containing label_text."""
        txt = label_text.lower()
        xp = f"//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{txt}')]/following::{tag}[1]"
        try:
            return driver.find_element('xpath', xp)
        except Exception:
            return None

    def _set_input_by_label(label_text, value):
        """Fill an input field near a label."""
        if not value:
            return False
        
        str_value = str(value).replace(',', '')  # Remove commas from numbers
        
        # Try finding input after label
        el = _find_element_after_label(label_text, tag='input')
        if el:
            # Skip if it's a checkbox or radio
            elem_type = (el.get_attribute('type') or '').lower()
            if elem_type in ('checkbox', 'radio'):
                print(f"[SKIP] Skipping {elem_type} input for '{label_text}'")
            else:
                elem_id = el.get_attribute('id') or 'NO_ID'
                elem_name = el.get_attribute('name') or 'NO_NAME'
                print(f"[FILL] Input '{label_text}': id='{elem_id}', name='{elem_name}', type='{elem_type}' <- '{str_value}'")
                el.clear()
                time.sleep(0.1)
                driver.execute_script("arguments[0].value = '';", el)
                el.send_keys(str_value)
                print(f"[VERIFY] Value is now: '{el.get_attribute('value')}'")
                return True
        
        # Fallback to id/name search
        low = label_text.lower()
        tokens = set(re.findall(r"\b[a-z0-9]+\b", low))
        fallbacks = []
        
        if 'model' in tokens and 'year' in tokens:
            fallbacks = ['model_year', 'year', 'auto_year']
        elif 'odometer' in tokens or 'mileage' in tokens:
            fallbacks = ['odometer', 'auto_miles', 'mileage', 'miles']
        elif 'vin' in tokens:
            fallbacks = ['vin', 'vehicle_vin', 'auto_vin']
        elif 'make' in tokens and 'model' in tokens:
            fallbacks = ['make_model', 'auto_make_model', 'condition_make_model']
        
        for name in fallbacks:
            for by in ('id', 'name'):
                try:
                    e = driver.find_element(by, name)
                    
                    # Skip checkboxes and radios
                    elem_type = (e.get_attribute('type') or '').lower()
                    if elem_type in ('checkbox', 'radio'):
                        continue
                    
                    elem_id = (e.get_attribute('id') or '').lower()
                    elem_name = (e.get_attribute('name') or '').lower()
                    
                    # Skip year fields when filling odometer
                    if ('odometer' in tokens or 'mileage' in tokens) and ('year' in elem_id or 'year' in elem_name):
                        continue
                    
                    print(f"[FILL] Found {by}='{name}', type='{elem_type}' <- '{str_value}'")
                    e.clear()
                    driver.execute_script("arguments[0].value = '';", e)
                    e.send_keys(str_value)
                    return True
                except Exception:
                    pass
        
        print(f"[FAILED] Could not fill input for '{label_text}'")
        return False

    def _fill_by_xpath(xpath, value, field_name="field"):
        """Fill a field using a direct XPath."""
        try:
            el = driver.find_element('xpath', xpath)
            elem_type = (el.get_attribute('type') or '').lower()
            
            # Skip checkboxes/radios
            if elem_type in ('checkbox', 'radio'):
                print(f"[SKIP] {field_name} is a {elem_type}")
                return False
            
            el.clear()
            driver.execute_script("arguments[0].value = '';", el)
            el.send_keys(str(value))
            print(f"[FILL] {field_name} filled via XPath: '{value}'")
            return True
        except Exception as e:
            print(f"[FAILED] Could not fill {field_name} via XPath: {e}")
            return False

    def _click_dropdown_by_id(element_id, preferred_value=None, timeout=5.0):
        """Click a dropdown button by ID and select an option."""
        try:
            # Get the underlying select element (button id is selectId + '-button')
            select_id = element_id.replace('-button', '')
            
            # Click the dropdown button
            btn = driver.find_element('id', element_id)
            
            # Check if it's disabled
            aria_disabled = btn.get_attribute('aria-disabled')
            if aria_disabled == 'true':
                print(f"[SKIP] Dropdown id='{element_id}' is disabled")
                return False
            
            driver.execute_script("arguments[0].scrollIntoView(true);", btn)
            time.sleep(0.3)
            
            # Click using JavaScript for reliability
            driver.execute_script("arguments[0].click();", btn)
            print(f"[SELECT] Clicked dropdown button id='{element_id}'")
            time.sleep(1.5)  # Wait for dropdown menu to appear
            
            # Find dropdown menu options - look for ui-menu-item elements
            opts = []
            used_xpath = None
            
            # Try multiple selectors for jQuery UI menus
            xpaths_to_try = [
                # jQuery UI wraps options in li > div.ui-menu-item-wrapper
                ("//ul[contains(@class,'ui-menu')]//li//div[contains(@class,'ui-menu-item-wrapper')]", "div wrapper"),
                ("//div[contains(@class,'ui-menu-item-wrapper')]", "div wrapper direct"),
                ("//li[contains(@class,'ui-menu-item') and not(contains(@style,'display: none'))]//div", "li with div"),
                ("//li[contains(@class,'ui-menu-item') and not(contains(@style,'display: none'))]", "li direct"),
                ("//ul[contains(@class,'ui-menu')]//li[not(contains(@style,'display: none'))]", "ul menu li"),
                ("//ul[@id and contains(@id,'ui-id')]//li", "ul by id"),
                ("//ul//li[not(contains(@class,'hidden')) and not(contains(@style,'display: none'))]", "generic li"),
                ("//div[contains(@class,'option')]", "div option"),
                ("//div[@role='option']", "role option"),
                ("//*[@role='menuitem']", "role menuitem")
            ]
            
            for xpath, description in xpaths_to_try:
                try:
                    found_opts = driver.find_elements('xpath', xpath)
                    print(f"[DEBUG] Trying {description}: {xpath[:60]}... found {len(found_opts)} elements")
                    
                    for opt in found_opts:
                        try:
                            if opt.is_displayed():
                                text = (opt.text or '').strip()
                                if text:  # Only add if has text
                                    print(f"[DEBUG] Visible option: '{text}'")
                                    opts.append(opt)
                        except Exception as e:
                            print(f"[DEBUG] Error checking option: {e}")
                    
                    if opts:
                        used_xpath = description
                        print(f"[DEBUG] Using: {description}")
                        break  # Stop if we found visible options
                except Exception as e:
                    print(f"[DEBUG] Error with {description}: {e}")

            
            if opts:
                print(f"[SELECT] Found {len(opts)} visible options in dropdown")
                
                # Try to match preferred value
                if preferred_value:
                    print(f"[SELECT] Looking for option matching: '{preferred_value}'")
                    for idx, o in enumerate(opts):
                        try:
                            opt_text = (o.text or '').strip()
                            print(f"[SELECT] Option {idx+1}: '{opt_text}'")
                            
                            if opt_text and preferred_value.lower() in opt_text.lower():
                                print(f"[SELECT] [OK] MATCH! Clicking option: '{opt_text}'")
                                
                                # Click the option (idx is 0-based, but matches the select option index)
                                try:
                                    # Click the visible option
                                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", o)
                                    time.sleep(0.2)
                                    driver.execute_script("arguments[0].click();", o)
                                    time.sleep(0.5)
                                    
                                    # Set the value directly on the select element using the index
                                    try:
                                        select_elem = driver.find_element('id', select_id)
                                        # Get all options from the select
                                        select_options = select_elem.find_elements('tag name', 'option')
                                        # jQuery UI menus match 1:1 with select options, use the same index
                                        if idx < len(select_options):
                                            opt_value = select_options[idx].get_attribute('value')
                                            print(f"[DEBUG] Setting select option index {idx} to value '{opt_value}'")
                                            
                                            # Method 1: Use jQuery UI's selectmenu API if available
                                            try:
                                                driver.execute_script(f"""
                                                    var elem = arguments[0];
                                                    elem.value = '{opt_value}';
                                                    // Try to use jQuery UI selectmenu API
                                                    if (typeof jQuery !== 'undefined' && jQuery(elem).selectmenu) {{
                                                        jQuery(elem).selectmenu('refresh');
                                                    }}
                                                    // Trigger change event
                                                    elem.dispatchEvent(new Event('change', {{bubbles: true}}));
                                                """, select_elem)
                                                print(f"[SELECT] [OK] Set select value to '{opt_value}' using jQuery UI API")
                                            except Exception:
                                                # Fallback: Direct value set and change event
                                                driver.execute_script(f"arguments[0].value = '{opt_value}';", select_elem)
                                                driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", select_elem)
                                                print(f"[SELECT] [OK] Set select value to '{opt_value}' and triggered change event")
                                    except Exception as e_select:
                                        print(f"[SELECT] ERROR setting underlying select: {e_select}")
                                    
                                    # Close the dropdown menu
                                    try:
                                        # Press Escape to close the menu
                                        driver.find_element('tag name', 'body').send_keys(Keys.ESCAPE)
                                        time.sleep(0.3)
                                    except Exception:
                                        pass
                                    
                                    # Verify the selection took by checking the button text
                                    try:
                                        btn = driver.find_element('id', element_id)
                                        btn_text = btn.text.strip()
                                        if opt_text.lower() in btn_text.lower():
                                            print(f"[SELECT] [OK] Verified: Button shows '{btn_text}'")
                                        else:
                                            print(f"[SELECT] WARNING: Button shows '{btn_text}' instead of '{opt_text}'")
                                    except Exception:
                                        pass
                                    
                                    print(f"[SELECT] [OK] Option clicked successfully")
                                    return True
                                except Exception as e1:
                                    print(f"[SELECT] [X] Click failed: {e1}")
                                
                        except Exception as e:
                            print(f"[SELECT] Error processing option {idx+1}: {e}")
                    
                    print(f"[SELECT] No exact match found for '{preferred_value}'")
                
                # If no preferred value provided, select "-" to leave field empty
                if not preferred_value:
                    print(f"[SELECT] No value provided, selecting '-' (empty) option...")
                    for idx, o in enumerate(opts):
                        try:
                            opt_text = (o.text or '').strip()
                            
                            # Look for the "-" or empty option
                            if opt_text in ('-', '--', ''):
                                print(f"[SELECT] [OK] Selecting empty option at index {idx}")
                                
                                # Click and set the value
                                try:
                                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", o)
                                    time.sleep(0.2)
                                    driver.execute_script("arguments[0].click();", o)
                                    time.sleep(0.5)
                                    
                                    # Set the value on the select element
                                    try:
                                        select_elem = driver.find_element('id', select_id)
                                        select_options = select_elem.find_elements('tag name', 'option')
                                        if idx < len(select_options):
                                            opt_value = select_options[idx].get_attribute('value')
                                            print(f"[DEBUG] Setting select to empty value '{opt_value}'")
                                            
                                            driver.execute_script(f"""
                                                var elem = arguments[0];
                                                elem.value = '{opt_value}';
                                                if (typeof jQuery !== 'undefined' && jQuery(elem).selectmenu) {{
                                                    jQuery(elem).selectmenu('refresh');
                                                }}
                                                elem.dispatchEvent(new Event('change', {{bubbles: true}}));
                                            """, select_elem)
                                            print(f"[SELECT] [OK] Field left empty (value '{opt_value}')")
                                    except Exception as e_select:
                                        print(f"[SELECT] ERROR setting empty value: {e_select}")
                                    
                                    # Close dropdown
                                    try:
                                        driver.find_element('tag name', 'body').send_keys(Keys.ESCAPE)
                                        time.sleep(0.3)
                                    except Exception:
                                        pass
                                    
                                    return True
                                except Exception as e1:
                                    print(f"[SELECT] [X] Click failed: {e1}")
                                    
                        except Exception as e:
                            print(f"[SELECT] Error processing empty option: {e}")
                    
                    print(f"[SELECT] WARNING: Could not find '-' option to leave field empty")
                    return False
                
                # Only select first valid option if we had a preferred value but didn't find it
                print(f"[SELECT] Trying to click first valid option...")
                for idx, o in enumerate(opts):
                    try:
                        opt_text = (o.text or '').strip()
                        print(f"[SELECT] Checking option {idx+1}: '{opt_text}'")
                        
                        if opt_text and opt_text.lower() not in ('-', '', 'select', 'select one', 'choose one', '--'):
                            print(f"[SELECT] [OK] Valid! Clicking first option: '{opt_text}'")
                            
                            # Click the option AND set the underlying select value
                            try:
                                # Click the visible option
                                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", o)
                                time.sleep(0.2)
                                driver.execute_script("arguments[0].click();", o)
                                time.sleep(0.5)
                                
                                # Set the value directly on the select element using the index
                                try:
                                    select_elem = driver.find_element('id', select_id)
                                    select_options = select_elem.find_elements('tag name', 'option')
                                    if idx < len(select_options):
                                        opt_value = select_options[idx].get_attribute('value')
                                        print(f"[DEBUG] Setting select option index {idx} to value '{opt_value}'")
                                        
                                        # Use jQuery UI selectmenu API if available
                                        try:
                                            driver.execute_script(f"""
                                                var elem = arguments[0];
                                                elem.value = '{opt_value}';
                                                if (typeof jQuery !== 'undefined' && jQuery(elem).selectmenu) {{
                                                    jQuery(elem).selectmenu('refresh');
                                                }}
                                                elem.dispatchEvent(new Event('change', {{bubbles: true}}));
                                            """, select_elem)
                                            print(f"[SELECT] [OK] Set select value to '{opt_value}' using jQuery UI")
                                        except Exception:
                                            driver.execute_script(f"arguments[0].value = '{opt_value}';", select_elem)
                                            driver.execute_script("arguments[0].dispatchEvent(new Event('change', {bubbles: true}));", select_elem)
                                            print(f"[SELECT] [OK] Set select value to '{opt_value}' and triggered change")
                                except Exception as e_select:
                                    print(f"[SELECT] ERROR setting underlying select: {e_select}")
                                
                                print(f"[SELECT] [OK] Option clicked successfully")
                                return True
                            except Exception as e1:
                                print(f"[SELECT] [X] Click failed: {e1}")
                            
                    except Exception as e:
                        print(f"[SELECT] Error with option {idx+1}: {e}")
            
            print(f"[FAILED] No valid options found for dropdown id='{element_id}'")
            return False
        except Exception as e:
            print(f"[FAILED] Could not interact with dropdown id='{element_id}': {e}")
            return False

    def _find_dropdown_id_by_label(label_text):
        """Find a dropdown button ID near a label."""
        try:
            low_label = label_text.lower()
            
            # Strategy 1: Find by matching the select element's name attribute
            # Common patterns: auto_fuel_type, auto_transmission, auto_title_status, etc.
            name_patterns = {
                'fuel': 'fuel',
                'condition': 'condition',
                'cylinders': 'cylinders',
                'drive': 'drive',
                'title status': 'title',
                'transmission': 'transmission',
                'paint color': 'paint',
                'type': 'bodytype',
                'model year': 'year'  # Added model year pattern
            }
            
            if label_text.lower() in name_patterns:
                pattern = name_patterns[label_text.lower()]
                try:
                    # Find select element with name containing the pattern
                    select = driver.find_element('xpath', f"//select[contains(@name, '{pattern}') and @id]")
                    select_id = select.get_attribute('id')
                    # The button ID is the select ID + '-button'
                    button_id = f"{select_id}-button"
                    print(f"[FOUND] Dropdown for '{label_text}' (by name pattern): id='{button_id}'")
                    return button_id
                except Exception:
                    pass
            
            # Strategy 2: Find label containing the text
            try:
                label = driver.find_element('xpath', 
                    f"//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{low_label}')]")
                
                # Look for button with ui-id pattern as following sibling
                try:
                    btn = label.find_element('xpath', 
                        ".//following::button[contains(@id,'ui-id') and contains(@id,'-button')][1]")
                    btn_id = btn.get_attribute('id')
                    print(f"[FOUND] Dropdown for '{label_text}' (following): id='{btn_id}'")
                    return btn_id
                except Exception:
                    pass
                
                # Try within parent's next siblings
                try:
                    parent = label.find_element('xpath', './..')
                    btn = parent.find_element('xpath', 
                        ".//following-sibling::*//button[contains(@id,'ui-id') and contains(@id,'-button')][1]")
                    btn_id = btn.get_attribute('id')
                    print(f"[FOUND] Dropdown for '{label_text}' (sibling): id='{btn_id}'")
                    return btn_id
                except Exception:
                    pass
                
                # Look within the same container (label's parent)
                try:
                    parent = label.find_element('xpath', './..')
                    btn = parent.find_element('xpath', 
                        ".//button[contains(@id,'ui-id') and contains(@id,'-button')]")
                    btn_id = btn.get_attribute('id')
                    print(f"[FOUND] Dropdown for '{label_text}' (parent): id='{btn_id}'")
                    return btn_id
                except Exception:
                    pass
            except Exception:
                pass
            
            # Strategy 3: Search all buttons on page and match by visible text in button
            try:
                all_buttons = driver.find_elements('xpath', 
                    "//button[contains(@id,'ui-id') and contains(@id,'-button')]")
                if all_buttons:
                    print(f"[DEBUG] Found {len(all_buttons)} total jQuery UI buttons on page")
                    for btn in all_buttons:
                        btn_text = (btn.text or '').strip().lower()
                        btn_id = btn.get_attribute('id')
                        btn_visible = btn.is_displayed()
                        print(f"[DEBUG] Button: id='{btn_id}' text='{btn_text}' visible={btn_visible}")
                        # Check if button text contains keywords from label
                        keywords = low_label.split()
                        if any(kw in btn_text for kw in keywords if len(kw) > 3):
                            print(f"[FOUND] Dropdown for '{label_text}' (text match '{btn_text}'): id='{btn_id}'")
                            return btn_id
                else:
                    print(f"[DEBUG] No jQuery UI buttons found on page for '{label_text}'")
            except Exception as e2:
                print(f"[DEBUG] Strategy 3 failed: {e2}")
                
        except Exception as e:
            print(f"[DEBUG] Could not find dropdown ID for '{label_text}': {e}")
        return None

    def _fill_select_field(label_text, preferred_value=None, timeout=5.0):
        """Fill a select/dropdown field - handles both native selects and custom modals."""
        pv = preferred_value
        low_label = label_text.lower()

        print(f"[SELECT] Filling '{label_text}' with value: '{pv}'")

        # Map label to common id/name patterns
        candidates_names = []
        if 'fuel' in low_label:
            candidates_names = ['fuel', 'fuel_type']
        elif 'transmission' in low_label:
            candidates_names = ['transmission', 'trans']
        elif 'title' in low_label:
            candidates_names = ['title_status', 'title']
        elif 'model year' in low_label or 'year' in low_label:
            candidates_names = ['model_year', 'year']
        elif 'condition' in low_label:
            candidates_names = ['condition', 'auto_condition']
        elif 'cylinders' in low_label:
            candidates_names = ['cylinders', 'auto_cylinders']
        elif 'drive' in low_label:
            candidates_names = ['drive', 'auto_drivetrain']
        elif 'paint' in low_label or 'color' in low_label:
            candidates_names = ['paint_color', 'auto_paint']
        elif 'type' in low_label:
            candidates_names = ['type', 'auto_bodytype']

        # Try native select elements first
        for name in candidates_names:
            for by in ('id', 'name'):
                try:
                    sel = driver.find_element(by, name)
                    if sel.tag_name == 'select':
                        print(f"[SELECT] Found native select {by}='{name}'")
                        if pv:
                            Select(sel).select_by_visible_text(str(pv))
                            print(f"[SELECT] Selected '{pv}'")
                            return True
                        # Pick first non-empty option
                        for opt in sel.find_elements(By.TAG_NAME, 'option'):
                            t = (opt.text or '').strip()
                            if t and t not in ('-', ''):
                                Select(sel).select_by_visible_text(t)
                                print(f"[SELECT] Selected first option '{t}'")
                                return True
                except Exception:
                    pass

        # Try select following label
        try:
            sel = driver.find_element('xpath', f"//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{low_label}')]/following::select[1]")
            if sel:
                print(f"[SELECT] Found native select after label")
                if pv:
                    Select(sel).select_by_visible_text(str(pv))
                    return True
                for opt in sel.find_elements(By.TAG_NAME, 'option'):
                    t = (opt.text or '').strip()
                    if t and t not in ('-', ''):
                        Select(sel).select_by_visible_text(t)
                        return True
        except Exception:
            pass

        # Custom dropdown/modal handling
        print(f"[SELECT] Trying custom dropdown for '{label_text}'")
        try:
            lab = driver.find_element('xpath', f"//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{low_label}')]")
            print(f"[SELECT] Found label")
            
            # Find clickable elements near label - be more specific
            candidates = []
            
            # First, try to find button or clickable div that's a direct sibling or child
            try:
                candidates = lab.find_elements('xpath', ".//following-sibling::button[1]|.//following-sibling::div[contains(@class,'select') or contains(@class,'dropdown')][1]|.//button|.//div[contains(@class,'select')]")
            except Exception:
                pass
            
            # If no specific candidates, broaden search
            if not candidates:
                try:
                    candidates = lab.find_elements('xpath', ".//following-sibling::*[1]|.//following::*[self::button or self::div][position()<5]")
                except Exception:
                    pass
            
            print(f"[SELECT] Found {len(candidates)} candidates")

            for idx, c in enumerate(candidates):
                try:
                    tag = c.tag_name
                    elem_class = c.get_attribute('class') or ''
                    is_displayed = c.is_displayed()
                    is_enabled = c.is_enabled()
                    
                    print(f"[SELECT] Candidate {idx+1}: {tag}, class={elem_class[:50]}, displayed={is_displayed}, enabled={is_enabled}")
                    
                    # Skip if not visible or not enabled
                    if not is_displayed or not is_enabled:
                        print(f"[SELECT] Skipping candidate {idx+1} - not clickable")
                        continue
                    
                    # Use JavaScript click for more reliability
                    try:
                        driver.execute_script("arguments[0].scrollIntoView(true);", c)
                        time.sleep(0.2)
                        driver.execute_script("arguments[0].click();", c)
                        print(f"[SELECT] Clicked candidate {idx+1} with JS")
                    except Exception:
                        try:
                            c.click()
                            print(f"[SELECT] Clicked candidate {idx+1} normally")
                        except Exception as e:
                            print(f"[SELECT] Could not click candidate {idx+1}: {e}")
                            continue
                    
                    time.sleep(1.0)  # Wait for modal to open
                    
                    # Poll for options
                    end = time.time() + timeout
                    while time.time() < end:
                        opts = []
                        for xpath in [
                            "//ul//li[not(contains(@class,'hidden')) and not(contains(@style,'display: none'))]",
                            "//div[contains(@class,'option') and not(contains(@class,'hidden'))]",
                            "//div[@role='option']",
                            "//*[@role='menuitem']"
                        ]:
                            try:
                                found_opts = driver.find_elements('xpath', xpath)
                                # Only add visible options
                                for opt in found_opts:
                                    if opt.is_displayed():
                                        opts.append(opt)
                            except Exception:
                                pass
                        
                        if opts:
                            print(f"[SELECT] Found {len(opts)} visible options")
                            
                            # Try to match preferred value
                            if pv:
                                for o in opts:
                                    try:
                                        opt_text = (o.text or '').strip()
                                        if opt_text and pv.lower() in opt_text.lower():
                                            print(f"[SELECT] Clicking '{opt_text}'")
                                            driver.execute_script("arguments[0].click();", o)
                                            time.sleep(0.5)
                                            return True
                                    except Exception:
                                        pass
                            
                            # Pick first valid option
                            for o in opts:
                                try:
                                    opt_text = (o.text or '').strip()
                                    if opt_text and opt_text not in ('-', '', 'Select'):
                                        print(f"[SELECT] Clicking first option '{opt_text}'")
                                        o.click()
                                        time.sleep(0.5)
                                        return True
                                except Exception:
                                    pass
                            break
                        time.sleep(0.2)
                    
                    # Close modal if no options found
                    try:
                        c.send_keys(Keys.ESCAPE)
                    except Exception:
                        pass
                        
                except Exception as e:
                    print(f"[SELECT] Error with candidate {idx+1}: {e}")
            
            print(f"[SELECT] Failed to fill '{label_text}'")
            return False
        except Exception as e:
            print(f"[SELECT] Error: {e}")
            return False

    def _close_open_dropdowns():
        """Close any open dropdowns/modals."""
        try:
            driver.execute_script('if(document.activeElement){document.activeElement.blur();}')
            driver.find_element('tag name', 'body').send_keys(Keys.ESCAPE)
        except Exception:
            pass

    # === Start posting flow ===
    try:
        driver.get('https://accounts.craigslist.org/login/home')
        time.sleep(1.2)
        
        # Click "make new post"
        try:
            driver.find_element('xpath', "//a[contains(., 'make new post')]").click()
        except Exception:
            driver.get('https://post.craigslist.org/')
        time.sleep(2)

        # Handle "Re-use selected data" page if it appears
        try:
            # Look for the heading or the buttons that indicate the re-use page
            reuse_button = driver.find_element('xpath', "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 're-use selected data')]")
            print("[REUSE] Found 'Re-use selected data' page")
            
            # Check if the correct category is already selected
            try:
                category_elem = driver.find_element('xpath', "//*[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'cars') and contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'trucks')]")
                print("[REUSE] Correct category already selected, clicking 're-use selected data'")
                reuse_button.click()
                time.sleep(2)
                # Skip the rest of the category selection since we're reusing
                found = True  # Mark category as found
            except Exception:
                print("[REUSE] Category not matching or not found, clicking 'skip'")
                try:
                    skip_button = driver.find_element('xpath', "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'skip')]")
                    skip_button.click()
                except Exception:
                    pass
                time.sleep(2)
                found = False  # Will need to select category
        except Exception:
            print("[REUSE] No re-use page found, continuing with normal flow")
            found = False

        # Select "for sale by owner" (if not already on the form page)
        try:
            driver.find_element('xpath', "//label[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'for sale by owner')]").click()
            time.sleep(0.8)
        except Exception:
            pass

        # Select "cars & trucks" category (only if not already selected via re-use)
        if not found:
            wait = WebDriverWait(driver, 8)
            wait.until(EC.presence_of_element_located((By.XPATH, "//label|//input[@type='radio']")))
            
            print("[CATEGORY] Looking for 'cars & trucks' category...")
            
            # Strategy 1: Look for a link/label that ONLY contains "cars & trucks" (not a mega-list)
            try:
                all_labels = driver.find_elements('xpath', "//label|//a")
                print(f"[CATEGORY] Found {len(all_labels)} total labels/links on page")
                
                candidates = []
                for label in all_labels:
                    try:
                        text = label.text.strip()
                        text_lower = text.lower()
                        
                        # Debug: Show all labels containing 'car' or 'truck'
                        if 'car' in text_lower or 'truck' in text_lower:
                            tag = label.tag_name
                            href = label.get_attribute('href') or ''
                            # Safely print to avoid unicode errors
                            safe_text = text.encode('ascii', 'ignore').decode('ascii')[:80]
                            print(f"[CATEGORY] <{tag}> text='{safe_text}...' href='{href[:60]}'")
                            candidates.append((label, text, text_lower))
                        
                        # Must contain both 'cars' and 'trucks', must NOT contain 'electron', and should be short (not a mega-list)
                        if ('cars' in text_lower and 'trucks' in text_lower and 
                            'electron' not in text_lower and 
                            len(text) < 100):  # Short text = individual category, not a list
                            safe_match = text.encode('ascii', 'ignore').decode('ascii')
                            print(f"[CATEGORY] [OK] Found individual category: '{safe_match}'")
                            label.click()
                            found = True
                            break
                    except Exception as e:
                        continue
                
                if not found and candidates:
                    print(f"[CATEGORY] Found {len(candidates)} candidates but none matched strict criteria")
                    
            except Exception as e:
                print(f"[CATEGORY] Strategy 1 failed: {e}")
        
            # Strategy 2: Look for radio input with value containing "cto" or "cta"
            if not found:
                try:
                    print("[CATEGORY] Trying Strategy 2: Looking for radio inputs...")
                    radios = driver.find_elements('xpath', "//input[@type='radio']")
                    print(f"[CATEGORY] Found {len(radios)} radio inputs")
                    
                    for radio in radios[:10]:  # Show first 10
                        value = radio.get_attribute('value') or ''
                        name = radio.get_attribute('name') or ''
                        print(f"[CATEGORY] Radio: name='{name}' value='{value}'")
                    
                    for value_hint in ['cto', 'cta', 'auto']:
                        try:
                            cat_elem = driver.find_element('xpath', f"//input[@type='radio' and contains(@value, '{value_hint}')]")
                            cat_value = cat_elem.get_attribute('value')
                            print(f"[CATEGORY] [OK] Clicking radio with value='{cat_value}'")
                            cat_elem.click()
                            found = True
                            break
                        except Exception:
                            pass
                except Exception as e:
                    print(f"[CATEGORY] Strategy 2 failed: {e}")
            
            # Strategy 3: Look for <a> tag with href containing 'cto'
            if not found:
                try:
                    print("[CATEGORY] Trying Strategy 3: Looking for links with 'cto' in href...")
                    links = driver.find_elements('xpath', "//a[@href]")
                    print(f"[CATEGORY] Found {len(links)} links total")
                    
                    cto_links = []
                    for link in links:
                        href = link.get_attribute('href') or ''
                        if 'cto' in href.lower() or 'cars' in href.lower():
                            text = link.text.strip()
                            safe_text = text.encode('ascii', 'ignore').decode('ascii')[:60]
                            print(f"[CATEGORY] Link: href='{href[:80]}' text='{safe_text}'")
                            cto_links.append((link, text))
                    
                    for link, text in cto_links:
                        if 'electron' not in text.lower() and len(text) < 50:
                            safe_text = text.encode('ascii', 'ignore').decode('ascii')
                            print(f"[CATEGORY] [OK] Clicking link: '{safe_text}'")
                            link.click()
                            found = True
                            break
                            
                    if not found:
                        print(f"[CATEGORY] Found {len(cto_links)} cto/cars links but none matched criteria")
                        
                except Exception as e:
                    print(f"[CATEGORY] Strategy 3 failed: {e}")
            
            if not found:
                print("[CATEGORY] WARNING: Could not find 'cars & trucks' category!")        # Wait for posting form
        try:
            WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.ID, 'PostingTitle')))
        except Exception:
            time.sleep(1.2)

        # Fill basic fields
        try:
            driver.find_element('id', 'PostingTitle').send_keys(data.get('title', ''))
        except Exception:
            pass

        # Fill price using specific XPath
        try:
            price_xpath = "//label[contains(., 'price') or contains(., 'Price')]//input"
            el = driver.find_element('xpath', price_xpath)
            el.clear()
            el.send_keys(str(data.get('price', '')))
            print(f"[FILL] Price filled: {data.get('price', '')}")
        except Exception:
            # Fallback to id
            try:
                for attr in ('price', 'PostingPrice'):
                    try:
                        el = driver.find_element('id', attr)
                        el.clear()
                        el.send_keys(str(data.get('price', '')))
                        print(f"[FILL] Price filled (fallback): {data.get('price', '')}")
                        break
                    except Exception:
                        pass
            except Exception:
                print("[FAILED] Could not fill price")

        try:
            driver.find_element('id', 'postal_code').send_keys(data.get('postal_code', ''))
        except Exception:
            pass

        try:
            driver.find_element('id', 'PostingBody').send_keys(data.get('description', ''))
        except Exception:
            pass

        _close_open_dropdowns()
        time.sleep(0.4)

        # Fill vehicle-specific fields with known XPaths first, then fallback
        print("\n[INFO] Filling vehicle-specific fields...")
        
        # Make and Model - use specific XPath
        if data.get('make_model'):
            filled = _fill_by_xpath(
                "//fieldset[1]/div/div[1]/label[2]/span/input",
                data.get('make_model'),
                "Make and Model"
            )
            if not filled:
                _set_input_by_label('make and model', data.get('make_model'))
        
        # Odometer
        if data.get('odometer'):
            _set_input_by_label('odometer', data.get('odometer'))
        
        # VIN
        if data.get('vin'):
            _set_input_by_label('vin', data.get('vin'))
        
        time.sleep(0.5)
        
        # Fill select dropdowns - auto-detect all button IDs
        print("\n[INFO] Filling dropdown fields...")
        print(f"[DEBUG] Current URL: {driver.current_url}")
        print(f"[DEBUG] Page title: {driver.title}")
        
        # Wait for dropdown buttons to appear on the page
        try:
            WebDriverWait(driver, 5).until(
                EC.presence_of_element_located((By.XPATH, "//button[contains(@id,'ui-id') and contains(@id,'-button')]"))
            )
            print("[DEBUG] jQuery UI dropdown buttons detected on page")
        except Exception:
            print("[DEBUG] No jQuery UI dropdown buttons found after 5s wait")
            # Try to see if there are any <select> elements instead
            try:
                selects = driver.find_elements('tag name', 'select')
                print(f"[DEBUG] Found {len(selects)} native <select> elements on page")
                for sel in selects[:5]:
                    sel_name = sel.get_attribute('name') or ''
                    sel_id = sel.get_attribute('id') or ''
                    print(f"[DEBUG] <select> name='{sel_name}' id='{sel_id}'")
            except Exception:
                pass
        
        # Show all available buttons for debugging
        try:
            all_btns = driver.find_elements('xpath', "//button[contains(@id,'ui-id') and contains(@id,'-button')]")
            print(f"[DEBUG] Total jQuery UI buttons on page: {len(all_btns)}")
            for btn in all_btns[:10]:  # Show first 10
                btn_id = btn.get_attribute('id')
                btn_text = (btn.text or '').strip()[:30]
                print(f"[DEBUG] Available button: id='{btn_id}' text='{btn_text}'")
        except Exception as e:
            print(f"[DEBUG] Error listing buttons: {e}")
        
        # Map of field labels to their data keys (NO hard-coded button IDs)
        dropdown_fields = [
            ('fuel', 'fuel'),
            ('condition', 'condition'),
            ('cylinders', 'cylinders'),
            ('drive', 'drive'),
            ('title status', 'title_status'),
            ('transmission', 'transmission'),
            ('paint color', 'paint_color'),
            ('type', 'type'),
            ('model year', 'model_year'),  # Added model year dropdown
        ]
        
        for label_hint, data_key in dropdown_fields:
            val = data.get(data_key, '')
            filled = False
            
            try:
                # Wait for page to stabilize (dropdowns may reload after selections)
                time.sleep(1.0)
                
                # Auto-detect the button ID
                dropdown_id = _find_dropdown_id_by_label(label_hint)
                if dropdown_id:
                    print(f"[FIELD] Trying '{label_hint}' with detected id='{dropdown_id}'")
                    filled = _click_dropdown_by_id(dropdown_id, val if val else None)
                else:
                    print(f"[DEBUG] No dropdown found for '{label_hint}'")
                
                status = "FILLED" if filled else "FAILED"
                print(f"[FIELD] {label_hint} -> {status}")
                
            except Exception as e:
                print(f"[FIELD] {label_hint} -> ERROR: {e}")
            
            _close_open_dropdowns()
            time.sleep(0.3)
        
        time.sleep(1.5)

        # Click "continue" button to proceed to image upload page
        print('\n[STEP 1] Clicking "continue" button...')
        try:
            continue_btn = driver.find_element('xpath', "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'continue')]")
            continue_btn.click()
            print('[OK] Continue button clicked')
            time.sleep(3)
        except Exception as e:
            print(f'[ERROR] Could not click continue button: {e}')
        
        # Image upload page - wait 10 seconds for user to upload images
        print('\n[STEP 2] Image upload page - Waiting 10 seconds for you to upload images...')
        print('[INFO] You can scan the QR code or click "Add Images" to upload photos')
        time.sleep(10)
        
        # Click "done with images" button
        print('\n[STEP 3] Clicking "done with images" button...')
        try:
            done_btn = driver.find_element('xpath', "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'done with images')]")
            done_btn.click()
            print('[OK] Done with images button clicked')
            time.sleep(3)
        except Exception as e:
            print(f'[ERROR] Could not click done with images button: {e}')
        
        # Preview page - wait 10 seconds for user to review
        print('\n[STEP 4] Preview page - Waiting 10 seconds for you to review the post...')
        print('[INFO] Please review your posting details')
        time.sleep(10)
        
        # Click "publish" button
        print('\n[STEP 5] Clicking "publish" button...')
        try:
            publish_btn = driver.find_element('xpath', "//button[contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'publish')]")
            publish_btn.click()
            print('[OK] Publish button clicked!')
            time.sleep(3)
        except Exception as e:
            print(f'[ERROR] Could not click publish button: {e}')

        time.sleep(2)

        return driver.current_url

    except Exception as e:
        print(f"[ERROR] create_post failed: {e}")
        return None


if __name__ == '__main__':
    # Disable proxy for posting (Craigslist blocks proxies)
    print('[INFO] Disabling proxy for Craigslist posting...')
    os.environ['USE_PROXY'] = '0'
    
    d = create_driver()
    try:
        d.maximize_window()
        if login(d):
            # Complete dictionary with ALL possible fields
            # Only mandatory fields have values; optional fields are empty strings
            post_data = {
                # === MANDATORY FIELDS ===
                'title': os.getenv('CRAIGSLIST_POST_TITLE', '2010 Honda Civic - Good Condition'),
                'price': os.getenv('CRAIGSLIST_POST_PRICE', '4500'),
                'postal_code': os.getenv('CRAIGSLIST_POST_POSTAL', '90001'),
                'make_model': os.getenv('CRAIGSLIST_POST_MAKE_MODEL', 'Honda Civic'),
                'fuel': os.getenv('CRAIGSLIST_POST_FUEL', 'gas'),
                'title_status': os.getenv('CRAIGSLIST_POST_TITLE_STATUS', 'clean'),
                'transmission': os.getenv('CRAIGSLIST_POST_TRANSMISSION', 'automatic'),
                'model_year': os.getenv('CRAIGSLIST_POST_MODEL_YEAR', '2002'),
                'description': os.getenv('CRAIGSLIST_POST_DESC', 'Well maintained, single owner.'),
                'odometer': os.getenv('CRAIGSLIST_POST_ODOMETER', '78987'),
                
                # === OPTIONAL FIELDS (vehicle details) ===
                'vin': os.getenv('CRAIGSLIST_POST_VIN', ''),
                'condition': os.getenv('CRAIGSLIST_POST_CONDITION', ''),
                'cylinders': os.getenv('CRAIGSLIST_POST_CYLINDERS', ''),
                'drive': os.getenv('CRAIGSLIST_POST_DRIVE', ''),
                'paint_color': os.getenv('CRAIGSLIST_POST_PAINT_COLOR', ''),
                'type': os.getenv('CRAIGSLIST_POST_TYPE', ''),  # body type (sedan, SUV, etc.)
                
                # === OPTIONAL FIELDS (additional) ===
                'size': os.getenv('CRAIGSLIST_POST_SIZE', ''),  # compact, full-size, etc.
                'cryptocurrency_ok': os.getenv('CRAIGSLIST_POST_CRYPTO_OK', ''),
                'delivery_available': os.getenv('CRAIGSLIST_POST_DELIVERY', ''),
            }
            print('[INFO] Creating post with data:', post_data)
            url = create_post(d, post_data)
            print('[RESULT] Post URL:', url)
        else:
            print('[ERROR] Login failed')
    finally:
        close_driver(d)

