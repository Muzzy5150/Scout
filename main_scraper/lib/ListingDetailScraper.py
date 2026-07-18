
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
import time
import random
import json
from bs4 import BeautifulSoup
import dotenv
dotenv.load_dotenv()


from lib.utils import get_random_proxy_raw, build_proxy_url, get_proxy_dict_for_requests, get_exit_ip_via_proxy, get_random_user_agent
import os

# Selenium retry config
SELENIUM_MAX_RETRIES = int(os.getenv('SELENIUM_MAX_RETRIES', '3'))
SELENIUM_RETRY_BACKOFF = float(os.getenv('SELENIUM_RETRY_BACKOFF', '2.0'))


def create_driver():
    # Select a proxy and optionally fetch provider-reported exit IP for logging
    # Allow disabling proxy via environment variable
    import os
    disable_proxy = os.getenv('DISABLE_PROXY', '0').lower() in ('1', 'true', 'yes')
    
    if disable_proxy:
        raw = None
        proxy_url = None
        exit_ip = None
        print(f"[DEBUG] Proxy disabled via DISABLE_PROXY environment variable")
    else:
        raw = get_random_proxy_raw()
        proxy_url = build_proxy_url(raw) if raw else None
        exit_ip = get_exit_ip_via_proxy(proxy_url) if proxy_url else None
        print(f"[DEBUG] Selected proxy raw: {raw} -> {proxy_url}, exit_ip: {exit_ip}")
    
    # Allow switching to Chrome by env var USE_CHROME=1
    use_chrome = os.getenv('USE_CHROME', '0').lower() in ('1', 'true', 'yes')
    # diagnostic logging to see the raw env value and resolved boolean
    try:
        print(f"[DEBUG] USE_CHROME raw='{os.getenv('USE_CHROME')}' -> use_chrome={use_chrome}")
    except Exception:
        pass
    user_agent = get_random_user_agent()
    # Force headless mode permanently
    headless_env = True  # Always use headless in production
    firefox_options = webdriver.FirefoxOptions()
    
    # Add headless arguments for server environment
    firefox_options.add_argument("--headless")
    firefox_options.add_argument("--no-sandbox")
    firefox_options.add_argument("--disable-dev-shm-usage")
    firefox_options.add_argument("--disable-gpu")
    
    # Apply headless setting for Firefox
    try:
        if headless_env:
            try:
                firefox_options.headless = True
            except Exception:
                try:
                    print("Setting headless via add_argument")
                    firefox_options.add_argument("--headless")
                except Exception:
                    pass
    except Exception:
        pass
    firefox_options.set_preference('general.useragent.override', user_agent)
    # Anti-detection preferences
    try:
        # Hide webdriver flag
        firefox_options.set_preference('dom.webdriver.enabled', False)
        # Set accept languages
        firefox_options.set_preference('intl.accept_languages', 'en-US, en')
        # Resist fingerprinting can help, but may also make the browser more unique; enable cautiously
        # firefox_options.set_preference('privacy.resistFingerprinting', True)
        # Disable sending do-not-track header (some sites treat it as bot signal)
        firefox_options.set_preference('privacy.donottrackheader.enabled', False)
    except Exception:
        pass
    from urllib.parse import urlparse
    # only parse proxy if provided
    parsed = None
    if proxy_url:
        parsed = urlparse(proxy_url)
    if parsed:
        firefox_options.set_preference('network.proxy.type', 1)
        scheme = parsed.scheme.lower() if parsed.scheme else ''
        host = parsed.hostname
        port = int(parsed.port) if parsed.port else None
        
        # IMPORTANT: Don't proxy localhost/127.0.0.1 (for geckodriver communication)
        firefox_options.set_preference('network.proxy.no_proxies_on', 'localhost,127.0.0.1')
        
        # Prefer SOCKS settings for socks5h scheme
        if scheme.startswith('socks'):
            firefox_options.set_preference('network.proxy.socks', host)
            if port:
                firefox_options.set_preference('network.proxy.socks_port', port)
            firefox_options.set_preference('network.proxy.socks_version', 5)
            # Use remote DNS resolution through SOCKS proxy
            firefox_options.set_preference('network.proxy.socks_remote_dns', True)
        else:
            # fallback to HTTP/SSL proxy configuration
            firefox_options.set_preference('network.proxy.http', host)
            if port:
                firefox_options.set_preference('network.proxy.http_port', port)
            firefox_options.set_preference('network.proxy.ssl', host)
            if port:
                firefox_options.set_preference('network.proxy.ssl_port', port)
    else:
        # use system/default network proxy settings (no explicit proxy)
        firefox_options.set_preference('network.proxy.type', 0)
    # If Chrome is requested, build ChromeOptions and attempt to create a Chrome driver
    if use_chrome:
        try:
            chrome_opts = ChromeOptions()
            chrome_opts.add_argument("--headless")
            # Force Chrome headless
            try:
                chrome_opts.add_argument('--headless=new')
            except Exception:
                try:
                    chrome_opts.add_argument('--headless')
                except Exception:
                    pass
            # set UA and basic flags
            chrome_opts.add_argument(f"--user-agent={user_agent}")
            chrome_opts.add_argument('--disable-blink-features=AutomationControlled')
            chrome_opts.add_experimental_option('excludeSwitches', ['enable-automation'])
            chrome_opts.add_experimental_option('useAutomationExtension', False)
            chrome_opts.add_argument('--disable-dev-shm-usage')
            chrome_opts.add_argument('--no-sandbox')
            chrome_opts.add_argument('--disable-infobars')
            chrome_opts.add_argument('--disable-extensions')
            chrome_opts.add_argument('--lang=en-US')
            # Reduce Google background services and noisy logs
            chrome_opts.add_argument('--disable-background-networking')
            chrome_opts.add_argument('--disable-client-side-phishing-detection')
            chrome_opts.add_argument('--disable-component-update')
            chrome_opts.add_argument('--disable-sync')
            chrome_opts.add_argument('--disable-background-timer-throttling')
            chrome_opts.add_argument('--disable-renderer-backgrounding')
            chrome_opts.add_argument('--no-first-run')
            chrome_opts.add_argument('--no-default-browser-check')
            chrome_opts.add_argument('--disable-default-apps')
            chrome_opts.add_argument('--disable-breakpad')
            chrome_opts.add_argument('--disable-features=TranslateUI')
            # Proxy for Chrome via --proxy-server
            if proxy_url:
                chrome_opts.add_argument(f"--proxy-server={proxy_url}")
            # Optionally use a persistent Chrome user data dir to keep cookies/session
            import os
            chrome_profile = os.getenv('CHROME_USER_DATA_DIR')
            if chrome_profile:
                chrome_opts.add_argument(f"--user-data-dir={chrome_profile}")
            # Support undetected-chromedriver if requested
            use_uc = os.getenv('USE_UC', '0').lower() in ('1', 'true', 'yes')
            driver = None
            if use_uc:
                try:
                    import undetected_chromedriver as uc
                    # uc has its own options integration
                    uc_options = uc.ChromeOptions()
                    # propagate args and experimental options
                    for arg in chrome_opts.arguments:
                        uc_options.add_argument(arg)
                    for k, v in chrome_opts._experimental_options.items():
                        uc_options.add_experimental_option(k, v)
                    # ensure uc runs headless
                    try:
                        uc_options.add_argument('--headless=new')
                    except Exception:
                        try:
                            uc_options.add_argument('--headless')
                        except Exception:
                            pass
                    driver = uc.Chrome(options=uc_options)
                except Exception as e:
                    print(f"[WARN] undetected-chromedriver unavailable or failed: {e}")
                    driver = None
            # webdriver-manager may not be installed in all environments; import lazily
            if driver is None:
                try:
                    from webdriver_manager.chrome import ChromeDriverManager
                    from selenium.webdriver.chrome.service import Service
                    service = Service(ChromeDriverManager().install(), log_path=os.devnull)
                    driver = webdriver.Chrome(service=service, options=chrome_opts)
                except Exception:
                    # If webdriver-manager is unavailable or fails, try to start Chrome normally
                    driver = webdriver.Chrome(options=chrome_opts)
            # hide webdriver property via CDP script (if available)
            try:
                if hasattr(driver, 'execute_cdp_cmd'):
                    driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                        'source': "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                    })
            except Exception:
                pass
            # small pause
            time.sleep(1.2)
            try:
                driver.set_window_size(random.randint(1000, 1600), random.randint(700, 1000))
            except Exception:
                pass
            return driver
        except Exception as e:
            print(f"[WARN] Chrome driver failed to start, falling back to Firefox: {e}")
    driver = webdriver.Firefox(options=firefox_options)
    # small pause to allow startup
    time.sleep(1.2)
    try:
        # Randomize window size to mimic human variation
        w = random.randint(1000, 1600)
        h = random.randint(700, 1000)
        driver.set_window_size(w, h)
    except Exception:
        pass
    # Override navigator webdriver and other properties via JS to reduce detection
    try:
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        # spoof languages
        driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})")
        # spoof plugins length
        driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4]})")
    except Exception:
        pass
    time.sleep(1.0)
    return driver

def close_driver(driver):
    driver.quit()


def scrape_listing(driver, url):
    try:
        # Retry driver.get on transient failures/timeouts
        attempts = 0
        backoff = 1.0
        while attempts < SELENIUM_MAX_RETRIES:
            attempts += 1
            try:
                driver.get(url)
                break
            except Exception as e:
                print(f"[WARN] driver.get failed on attempt {attempts}: {e}")
                if attempts >= SELENIUM_MAX_RETRIES:
                    raise
                time.sleep(backoff * random.uniform(0.8, 1.2))
                backoff *= SELENIUM_RETRY_BACKOFF
                continue
        time.sleep(random.uniform(2.5, 5.5))
        # perform small human-like interactions: scroll and move mouse
        try:
            perform_human_like_interaction(driver)
        except Exception:
            pass
        title = driver.find_element(By.ID, 'titletextonly').text if driver.find_elements(By.ID, 'titletextonly') else 'No Title'
        price = driver.find_element(By.CLASS_NAME, 'price').text if driver.find_elements(By.CLASS_NAME, 'price') else 'No Price'
        desc = driver.find_element(By.ID, 'postingbody').text if driver.find_elements(By.ID, 'postingbody') else 'No Description'
        html_source = driver.page_source
        # Extract autoVinData
        obj_str = None
        soup = BeautifulSoup(html_source, 'html.parser')
        for script in soup.find_all('script'):
            script_text = script.string
            if script_text and 'autoVinData' in script_text:
                idx = script_text.find("'autoVinData':")
                if idx == -1:
                    continue
                obj_start = script_text.find('{', idx)
                if obj_start == -1:
                    continue
                stack = []
                for i in range(obj_start, len(script_text)):
                    if script_text[i] == '{':
                        stack.append('{')
                    elif script_text[i] == '}':
                        stack.pop()
                        if not stack:
                            obj_end = i
                            break
                else:
                    continue
                obj_str = script_text[obj_start:obj_end+1]
                break
        # VIN
        vin = None
        try:
            vin_elem = driver.find_elements(By.CSS_SELECTOR, "div.auto_vin span.valu")
            if vin_elem:
                raw_vin = vin_elem[0].text.strip().upper()
                # A valid VIN is exactly 17 alphanumeric characters, excluding I, O, Q
                if len(raw_vin) == 17 and all(c.isalnum() and c not in "IOQ" for c in raw_vin):
                    vin = raw_vin
                # else: junk string scraped (e.g. "N/A", partial VIN) — leave as None
        except Exception:
            vin = None
        # Image URL
        img_url = None
        try:
            meta_img = driver.find_elements(By.XPATH, "//meta[@property='og:image']")
            if meta_img:
                img_url = meta_img[0].get_attribute('content')
            if not img_url:
                img_elems = driver.find_elements(By.CSS_SELECTOR, 'img')
                for img in img_elems:
                    src = img.get_attribute('src')
                    if src and 'images.craigslist.org' in src:
                        img_url = src
                        break
        except Exception:
            img_url = None
        # Post time (text)
        post_time = 'Unknown'
        try:
            post_time_elem = driver.find_element(By.CLASS_NAME, 'date.timeago')
            post_time = post_time_elem.text.strip()
        except Exception:
            try:
                post_time = driver.find_element(By.XPATH, "//*[contains(text(),'hour') or contains(text(),'minute')]").text
            except Exception:
                post_time = 'Unknown'
        # Odometer / miles
        odometer = None
        odometer_miles = None
        try:
            odo_elems = driver.find_elements(By.CSS_SELECTOR, 'div.attr.auto_miles span.valu')
            if odo_elems:
                odo_text = odo_elems[0].text.strip()
                odometer = odo_text
                try:
                    import re
                    digits = re.sub(r"[^0-9]", "", odo_text)
                    odometer_miles = int(digits) if digits else None
                except Exception:
                    odometer_miles = None
        except Exception:
            odometer = None
            odometer_miles = None
        # Contact info
        contact_info = {}
        try:
            from selenium.webdriver.common.action_chains import ActionChains
            # Retry clicking reply button in case of transient errors
            reply_attempts = 0
            reply_backoff = 1.0
            reply_clicked = False
            while reply_attempts < SELENIUM_MAX_RETRIES and not reply_clicked:
                reply_attempts += 1
                try:
                    reply_btn = driver.find_element(By.CLASS_NAME, 'reply-button')
                    ActionChains(driver).move_to_element(reply_btn).pause(random.uniform(0.5, 1.5)).click(reply_btn).perform()
                    reply_clicked = True
                except Exception as e:
                    print(f"[WARN] reply click failed attempt {reply_attempts}: {e}")
                    if reply_attempts >= SELENIUM_MAX_RETRIES:
                        break
                    time.sleep(reply_backoff * random.uniform(0.8, 1.2))
                    reply_backoff *= SELENIUM_RETRY_BACKOFF
                    continue
            if reply_clicked:
                time.sleep(random.uniform(8.0, 12.0))
            option_sections = driver.find_elements(By.CLASS_NAME, 'reply-option-section')
            for section in option_sections:
                try:
                    header_btn = section.find_element(By.CLASS_NAME, 'reply-option-header')
                    header_text = header_btn.text.strip().lower()
                    if 'collapsed' in section.get_attribute('class'):
                        header_btn.click()
                        time.sleep(random.uniform(0.5, 1.2))
                    value_divs = section.find_elements(By.CLASS_NAME, "reply-content")
                    values = []
                    for vdiv in value_divs:
                        tel_links = vdiv.find_elements(By.XPATH, ".//a[starts-with(@href, 'tel:')]")
                        for tel in tel_links:
                            tel_text = tel.text.strip()
                            if tel_text and tel_text not in values:
                                values.append(tel_text)
                        val = vdiv.text.strip()
                        if val and val not in values:
                            values.append(val)
                    if not values:
                        option_btns = section.find_elements(By.CLASS_NAME, 'reply-option')
                        for btn in option_btns:
                            btn_text = btn.text.strip()
                            if btn_text and btn_text not in values:
                                values.append(btn_text)
                    if values:
                        contact_info[header_text] = values
                except Exception:
                    continue
            try:
                email_elem = driver.find_element(By.CLASS_NAME, 'reply-email-address')
                email_text = email_elem.text.strip()
                if 'email' not in contact_info:
                    contact_info['email'] = []
                contact_info['email'].append(email_text)
            except Exception:
                pass
        except Exception:
            pass
        return {
            'title': title,
            'price': price,
            'description': desc,
            'vin': vin,
            'image_url': img_url,
            'post_time': post_time,
            'odometer': odometer,
            'odometer_miles': odometer_miles,
            'contact_info': contact_info,
            'auto_vin_data_raw': obj_str,
            'url': url
        }
    except Exception as e:
        print(f"[ERROR] {e}")
        return None


def perform_human_like_interaction(driver):
    """Small set of actions to mimic a human viewing the page: scroll, move to elements, small pauses."""
    try:
        # remember current scroll position so we can restore it
        try:
            original = driver.execute_script("return window.pageYOffset || document.documentElement.scrollTop || 0")
        except Exception:
            original = 0
        # scroll down slowly
        try:
            driver.execute_script('window.scrollTo({left:0, top: document.body.scrollHeight/3, behavior:"smooth"});')
            time.sleep(random.uniform(0.8, 1.6))
            driver.execute_script('window.scrollTo({left:0, top: document.body.scrollHeight/1.5, behavior:"smooth"});')
            time.sleep(random.uniform(0.8, 1.6))
        except Exception:
            # fall back to instant scroll if smooth fails
            try:
                driver.execute_script('window.scrollTo(0, document.body.scrollHeight/3);')
                time.sleep(random.uniform(0.6, 1.2))
                driver.execute_script('window.scrollTo(0, document.body.scrollHeight/1.5);')
                time.sleep(random.uniform(0.6, 1.2))
            except Exception:
                pass
        # small random mouse move to posting title if present
        try:
            el = driver.find_element(By.ID, 'titletextonly')
            ActionChains(driver).move_to_element(el).pause(random.uniform(0.2, 0.6)).perform()
            time.sleep(random.uniform(0.4, 1.0))
        except Exception:
            pass
        # restore original scroll position (scroll back up) to avoid leaving the page in a broken state
        try:
            # use smooth if possible
            driver.execute_script(f'window.scrollTo({{left:0, top: {original}, behavior:"smooth"}});')
        except Exception:
            try:
                driver.execute_script('window.scrollTo(0, 0);')
            except Exception:
                pass
        # short pause to appear natural
        time.sleep(random.uniform(0.3, 0.9))
    except Exception:
        return

if __name__ == "__main__":
    # Example usage
    url = 'https://losangeles.craigslist.org/lac/cto/d/los-angeles-1999-mazda-b3000-troy-lee/7881215261.html'
    scrape_listing(url)
