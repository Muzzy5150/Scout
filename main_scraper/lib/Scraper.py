# Sample Craigslist Scraper with Proxy Rotation
import requests
import random
import time
from bs4 import BeautifulSoup
from lib.utils import get_random_proxy_raw, build_proxy_url, get_proxy_dict_for_requests, get_exit_ip_via_proxy, get_random_user_agent
import os

# Retry configuration via env
HTTP_MAX_RETRIES = int(os.getenv('HTTP_MAX_RETRIES', '3'))
HTTP_RETRY_BACKOFF = float(os.getenv('HTTP_RETRY_BACKOFF', '2.0'))  # multiplier
import re


def scrape_craigslist(url):
	# Parse city from the URL (e.g., 'losangeles' from 'https://losangeles.craigslist.org/...')
	city_match = re.search(r'https?://([a-z0-9\-]+)\.craigslist', url)
	city = city_match.group(1) if city_match else 'unknown'
	headers = {
		'User-Agent': get_random_user_agent()
	}
	# Select a proxy raw entry and build a proxy URL using the default scheme in utils
	raw = get_random_proxy_raw()
	proxy_url = build_proxy_url(raw) if raw else None
	selected_exit_ip = get_exit_ip_via_proxy(proxy_url) if proxy_url else None
	print(f"[DEBUG] Selected proxy raw: {raw} -> {proxy_url}, exit_ip: {selected_exit_ip}")
	try:
		# Use a requests session to persist cookies/headers and make behavior more human-like
		s = requests.Session()
		s.headers.update({
			'User-Agent': headers['User-Agent'],
			'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
			'Accept-Language': 'en-US,en;q=0.9',
			'Referer': url
		})
		proxies_arg = get_proxy_dict_for_requests(proxy_url) if proxy_url else None
		# small random delay before requesting to avoid fingerprinting
		time.sleep(random.uniform(2.0, 6.0))
		# retry loop to handle timeouts, transient errors, and occasional captcha/blocks
		attempts = 0
		backoff = 1.0
		response = None
		while attempts < HTTP_MAX_RETRIES:
			attempts += 1
			try:
				response = s.get(url, headers=s.headers, proxies=proxies_arg, timeout=15)
				print(f"[DEBUG] Response status code: {response.status_code}")
				text_lower = (response.text or '').lower()
				# crude captcha detection
				if any(k in text_lower for k in ('captcha', 'recaptcha', 'turnstile', 'cloudflare')) or response.status_code in (429, 403):
					print(f"[WARN] Possible captcha/block detected (status {response.status_code}). Attempt {attempts}")
					# wait longer and retry
					time.sleep(random.uniform(30, 90))
					backoff *= HTTP_RETRY_BACKOFF
					continue
				response.raise_for_status()
				break
			except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectTimeout, requests.exceptions.ChunkedEncodingError) as e:
				print(f"[WARN] HTTP timeout/connection error on attempt {attempts}: {e}")
				if attempts >= HTTP_MAX_RETRIES:
					raise
				time.sleep(backoff * random.uniform(0.8, 1.2))
				backoff *= HTTP_RETRY_BACKOFF
				continue
			except requests.exceptions.ProxyError as e:
				print(f"[WARN] ProxyError on attempt {attempts}: {e}")
				# retry without proxy once
				if proxies_arg:
					try:
						response = requests.get(url, headers=headers, timeout=15)
						response.raise_for_status()
						break
					except Exception as e2:
						print(f"[ERROR] Failed without proxy as well: {e2}")
						return []
				else:
					raise
			except Exception as e:
				print(f"[WARN] HTTP error on attempt {attempts}: {e}")
				if attempts >= HTTP_MAX_RETRIES:
					raise
				time.sleep(backoff * random.uniform(0.8, 1.2))
				backoff *= HTTP_RETRY_BACKOFF
				continue
		soup = BeautifulSoup(response.text, 'html.parser')
		listings = soup.select('li.cl-static-search-result, .cl-search-result')
		print(f"[DEBUG] Found {len(listings)} search results on the page.")
		results = []
		for listing in listings:
			a_tag = listing.find('a', href=True)
			link = a_tag['href'] if a_tag else 'No Link'
			title_div = listing.find('div', class_='title') or listing.find('a', class_='cl-app-anchor')
			title = title_div.text.strip() if title_div else 'No Title'
			price_div = listing.find('div', class_='price') or listing.find('span', class_='priceinfo')
			price = price_div.text.strip() if price_div else 'No Price'
			location_div = listing.find('div', class_='location')
			location = location_div.text.strip() if location_div else 'No Location'
			results.append({'title': title, 'price': price, 'location': location, 'link': link, 'State': city})
		return results
	except Exception as e:
		print(f"[ERROR] {e}")
		return []

