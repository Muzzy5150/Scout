from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import time
import traceback


def apply_filters_and_get_top_listing_urls(driver, base_search_url, filter_dict: dict, max_results: int = 3, timeout: int = 10):
    """Open `base_search_url`, apply filters from `filter_dict` (human readable keys), submit search,
    wait for results and return up to `max_results` listing URLs.

    filter_dict example (from LLM):
      {
        "make_model": "2010 Honda City",
        "drive": "fwd",
        "fuel": "gas",
        "transmission": "automatic",
        "min_miles": 100000,
        "max_miles": 130000,
        "min_year": 2008,
        "max_year": 2012
      }

    Note: mappings for multi-selects are implemented conservatively using the standard
    Craigslist hidden/input values observed in the UI.
    """
    try:
        driver.get(base_search_url)
        wait = WebDriverWait(driver, timeout)

        # Prefer the page-wide search input (placeholder like "search cars+trucks") so
        # `make_model` values go into the main search box rather than the filter sidebar.
        search_inp = None
        try:
            search_inp = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR,
                'input[placeholder*="search"], input[placeholder*="search cars"], input[tabindex="0"], input[type="search"]')))
        except Exception:
            try:
                # fallback to named query input
                search_inp = driver.find_element(By.CSS_SELECTOR, 'input[name="query"], input#query')
            except Exception:
                try:
                    # last resort: the filter panel's auto_make_model input
                    search_inp = driver.find_element(By.NAME, 'auto_make_model')
                except Exception:
                    search_inp = None

        # Fill make/model if provided
        if not filter_dict:
            filter_dict = {}
        make_model = filter_dict.get('make_model') or filter_dict.get('auto_make_model')
        if make_model:
            try:
                if search_inp is not None:
                    search_inp.clear()
                    time.sleep(0.2)
                    search_inp.send_keys(str(make_model))
                    time.sleep(0.4)
                else:
                    # If no top search input found, try setting the filter input as fallback
                    try:
                        set_hidden_value('auto_make_model', str(make_model))
                    except Exception:
                        pass
            except Exception:
                pass

        # Helper to run JS to set hidden inputs or click checkbox by name/value
        def set_hidden_value(name, value):
            try:
                driver.execute_script("var el=document.getElementsByName(arguments[0])[0]; if(el) el.value=arguments[1];", name, value)
            except Exception:
                pass

        def click_checkbox_by_name_value(name, val):
            try:
                elems = driver.find_elements(By.XPATH, f"//input[@name='{name}' and @value='{val}']")
                for e in elems:
                    try:
                        if not e.is_selected():
                            e.click()
                            time.sleep(0.15)
                    except Exception:
                        driver.execute_script("arguments[0].click();", e)
                        time.sleep(0.15)
                        pass
            except Exception:
                pass

        # Map human-friendly drive -> value
        drive_map = {'fwd': '1', 'rwd': '2', '4wd': '3', 'awd': '3', 'all': None}
        fuel_map = {'gas': '1', 'diesel': '2', 'hybrid': '3', 'electric': '4', 'other': '6'}
        trans_map = {'manual': '1', 'automatic': '2', 'other': '3'}

        # Body type mapping (values observed in UI)
        bodytype_map = {
            'bus': '1', 'convertible': '2', 'coupe': '3', 'hatchback': '4', 'minivan': '5',
            'offroad': '6', 'pickup': '7', 'sedan': '8', 'truck': '9', 'suv': '10', 'wagon': '11', 'van': '12', 'other': '13'
        }

        # Paint color mapping (values observed in UI)
        paint_map = {
            'black': '1', 'blue': '2', 'brown': '20', 'green': '3', 'grey': '4', 'orange': '5',
            'purple': '6', 'red': '7', 'silver': '8', 'white': '9', 'yellow': '10', 'custom': '11'
        }

        # Cylinders mapping
        cylinders_map = {
            '3 cylinders': '1', '4 cylinders': '2', '5 cylinders': '3', '6 cylinders': '4',
            '8 cylinders': '5', '10 cylinders': '6', '12 cylinders': '7', 'other': '8'
        }

        # Title status mapping
        title_status_map = {
            'clean': '1', 'salvage': '2', 'rebuilt': '3', 'parts only': '4', 'lien': '5', 'missing': '6'
        }

        # Condition mapping (uses numeric values observed in UI)
        condition_map = {'new': '10', 'like new': '20', 'excellent': '30', 'good': '40', 'fair': '50', 'salvage': '60'}

        # Apply drive
        drive = (filter_dict.get('drive') or filter_dict.get('drivetrain'))
        if drive:
            v = drive_map.get(str(drive).lower())
            if v:
                click_checkbox_by_name_value('auto_drivetrain', v)

        # Apply fuel
        fuel = filter_dict.get('fuel')
        if fuel:
            v = fuel_map.get(str(fuel).lower())
            if v:
                click_checkbox_by_name_value('auto_fuel_type', v)

        # Apply transmission
        trans = filter_dict.get('transmission')
        if trans:
            v = trans_map.get(str(trans).lower())
            if v:
                click_checkbox_by_name_value('auto_transmission', v)

        # Body type
        body = filter_dict.get('body') or filter_dict.get('type') or filter_dict.get('auto_bodytype')
        if body:
            # allow comma-separated or list
            vals = body if isinstance(body, (list, tuple)) else [s.strip() for s in str(body).split(',')]
            for b in vals:
                v = bodytype_map.get(b.lower())
                if v:
                    click_checkbox_by_name_value('auto_bodytype', v)

        # Paint color
        color = filter_dict.get('paint') or filter_dict.get('color')
        if color:
            vals = color if isinstance(color, (list, tuple)) else [s.strip() for s in str(color).split(',')]
            for c in vals:
                v = paint_map.get(c.lower())
                if v:
                    click_checkbox_by_name_value('auto_paint', v)

        # Cylinders
        cyl = filter_dict.get('cylinders')
        if cyl:
            vals = cyl if isinstance(cyl, (list, tuple)) else [s.strip() for s in str(cyl).split(',')]
            for c in vals:
                v = cylinders_map.get(c.lower())
                if v:
                    click_checkbox_by_name_value('auto_cylinders', v)

        # Title status
        tstatus = filter_dict.get('title_status')
        if tstatus:
            vals = tstatus if isinstance(tstatus, (list, tuple)) else [s.strip() for s in str(tstatus).split(',')]
            for t in vals:
                v = title_status_map.get(t.lower())
                if v:
                    click_checkbox_by_name_value('auto_title_status', v)

        # Condition
        cond = filter_dict.get('condition')
        if cond:
            vals = cond if isinstance(cond, (list, tuple)) else [s.strip() for s in str(cond).split(',')]
            for c in vals:
                v = condition_map.get(c.lower())
                if v:
                    click_checkbox_by_name_value('condition', v)

        # Odometer range
        min_miles = filter_dict.get('min_miles') or filter_dict.get('min_auto_miles')
        max_miles = filter_dict.get('max_miles') or filter_dict.get('max_auto_miles')
        if min_miles is not None:
            try:
                inp = driver.find_element(By.NAME, 'min_auto_miles')
                inp.clear()
                inp.send_keys(str(int(min_miles)))
            except Exception:
                try:
                    driver.execute_script("document.getElementsByName('min_auto_miles')[0].value=arguments[0];", str(int(min_miles)))
                except Exception:
                    pass
        if max_miles is not None:
            try:
                inp = driver.find_element(By.NAME, 'max_auto_miles')
                inp.clear()
                inp.send_keys(str(int(max_miles)))
            except Exception:
                try:
                    driver.execute_script("document.getElementsByName('max_auto_miles')[0].value=arguments[0];", str(int(max_miles)))
                except Exception:
                    pass

        # Model year range
        min_year = filter_dict.get('min_year') or filter_dict.get('min_auto_year')
        max_year = filter_dict.get('max_year') or filter_dict.get('max_auto_year')
        if min_year is not None:
            try:
                inp = driver.find_element(By.NAME, 'min_auto_year')
                inp.clear()
                inp.send_keys(str(int(min_year)))
            except Exception:
                try:
                    driver.execute_script("document.getElementsByName('min_auto_year')[0].value=arguments[0];", str(int(min_year)))
                except Exception:
                    pass
        if max_year is not None:
            try:
                inp = driver.find_element(By.NAME, 'max_auto_year')
                inp.clear()
                inp.send_keys(str(int(max_year)))
            except Exception:
                try:
                    driver.execute_script("document.getElementsByName('max_auto_year')[0].value=arguments[0];", str(int(max_year)))
                except Exception:
                    pass

        # Business type / purveyor
        purveyor = filter_dict.get('purveyor')
        if purveyor:
            try:
                set_hidden_value('purveyor', purveyor)
            except Exception:
                pass

        # Other boolean filters: hasPic, postedToday, bundleDuplicates, srchType
        bool_map = {'hasPic': 'hasPic', 'postedToday': 'postedToday', 'bundleDuplicates': 'bundleDuplicates', 'srchType': 'srchType'}
        for key in bool_map:
            if key in filter_dict:
                val = filter_dict.get(key)
                # click corresponding input if value truthy
                if val:
                    try:
                        elems = driver.find_elements(By.NAME, key)
                        for e in elems:
                            try:
                                if not e.is_selected():
                                    e.click()
                                    time.sleep(0.1)
                            except Exception:
                                try:
                                    driver.execute_script("arguments[0].click();", e)
                                except Exception:
                                    pass
                    except Exception:
                        pass

        # Price range
        min_price = filter_dict.get('min_price') or filter_dict.get('price_min')
        max_price = filter_dict.get('max_price') or filter_dict.get('price_max')
        if min_price is not None:
            try:
                driver.execute_script("document.getElementsByName('min_price')[0].value=arguments[0];", str(min_price))
            except Exception:
                pass
        if max_price is not None:
            try:
                driver.execute_script("document.getElementsByName('max_price')[0].value=arguments[0];", str(max_price))
            except Exception:
                pass

        # Miles from location and postal
        search_distance = filter_dict.get('search_distance') or filter_dict.get('miles')
        postal = filter_dict.get('postal') or filter_dict.get('zip') or filter_dict.get('postal_code')
        if search_distance is not None:
            try:
                driver.execute_script("document.getElementsByName('search_distance')[0].value=arguments[0];", str(search_distance))
            except Exception:
                pass
        if postal is not None:
            try:
                driver.execute_script("document.getElementsByName('postal')[0].value=arguments[0];", str(postal))
            except Exception:
                pass

        # Submit search: press Enter in search box
        try:
            search_inp.send_keys(Keys.ENTER)
        except Exception:
            try:
                # try to submit form via JS
                driver.execute_script("var f=document.querySelector('form'); if(f) f.submit();")
            except Exception:
                pass

        # Wait for results to load
        time.sleep(2)
        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'li.result-row, li.cl-search-result, li.cl-static-search-result, .cl-search-result')))
        except Exception:
            # continue nonetheless
            pass

        # Parse top listing URLs from page source
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        urls = []
        # Try common patterns
        candidates = []
        # Craigslist new markup uses 'li.result-row' with a header anchor
        for li in soup.select('li.result-row, li.cl-search-result, li.cl-static-search-result, .cl-search-result'):
            a = li.find('a', href=True)
            if a:
                href = a['href']
                if href and href not in urls:
                    urls.append(href)
                    if len(urls) >= max_results:
                        break
        # fallback: any big anchors
        if not urls:
            for a in soup.find_all('a', href=True):
                href = a['href']
                if '/d/' in href and 'search' not in href:
                    if href not in urls:
                        urls.append(href)
                    if len(urls) >= max_results:
                        break

        return urls[:max_results]
    except Exception as e:
        traceback.print_exc()
        return []
