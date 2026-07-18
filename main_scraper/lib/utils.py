import random
import requests
import time
import re
import os
import dotenv
from typing import Optional

dotenv.load_dotenv()

# Global switch: change to 'socks5h' or 'http' as needed; can be overridden via env
DEFAULT_PROXY_SCHEME = os.getenv('DEFAULT_PROXY_SCHEME', 'http')

# Runtime flag to enable/disable proxy usage. Initialized from env USE_PROXY.
# You can toggle at runtime by calling `set_use_proxy(False)` from code.
_USE_PROXY_FLAG = True
try:
    _env_use_proxy = os.getenv('USE_PROXY', None)
    if _env_use_proxy is not None and _env_use_proxy.lower() in ('0', 'false', 'no'):
        _USE_PROXY_FLAG = False
except Exception:
    pass

def set_use_proxy(flag: bool):
    """Enable or disable proxy usage at runtime.

    Example:
        from lib import utils
        utils.set_use_proxy(False)
    """
    global _USE_PROXY_FLAG
    _USE_PROXY_FLAG = bool(flag)

def is_use_proxy_enabled() -> bool:
    return bool(_USE_PROXY_FLAG)

# List proxies as host:port or scheme://host:port
# Can be overridden via PROXY_LIST env var (comma-separated, e.g. "host1:port1,host2:port2")
_proxy_list_env = os.getenv('PROXY_LIST', 'p.webshare.io:9999')
PROXIES = [p.strip() for p in _proxy_list_env.split(',') if p.strip()]

# In-memory blacklist
_BLACKLIST = {}


def _normalize(raw: str) -> Optional[str]:
    if not raw:
        return None
    s = raw.strip()
    if '://' in s:
        s = s.split('://', 1)[1]
    if s.endswith('/'):
        s = s[:-1]
    return s


def get_random_proxy_raw() -> Optional[str]:
    # Honor runtime proxy toggle (can be set via env USE_PROXY or set_use_proxy())
    try:
        if not _USE_PROXY_FLAG:
            return None
    except Exception:
        pass
    try:
        return _normalize(random.choice(PROXIES))
    except Exception:
        return None


def blacklist_proxy(raw: str, ttl: int = 300):
    k = _normalize(raw)
    if not k:
        return
    _BLACKLIST[k] = time.time() + ttl


def is_blacklisted(raw: str) -> bool:
    k = _normalize(raw)
    if not k:
        return False
    exp = _BLACKLIST.get(k)
    if not exp:
        return False
    if time.time() > exp:
        del _BLACKLIST[k]
        return False
    return True


def build_proxy_url(raw: str, scheme: Optional[str] = None) -> Optional[str]:
    if not raw:
        return None
    hostport = _normalize(raw)
    if not hostport:
        return None
    sch = scheme or DEFAULT_PROXY_SCHEME
    return f"{sch}://{hostport}"


def get_proxy_dict_for_requests(proxy_url: Optional[str]) -> dict:
    if not proxy_url:
        return {}
    return {'http': proxy_url, 'https': proxy_url}


def get_exit_ip_via_proxy(proxy_url: str, timeout: int = 8) -> Optional[str]:
    if not proxy_url:
        return None
    try:
        resp = requests.get('https://ipv4.webshare.io/', proxies=get_proxy_dict_for_requests(proxy_url), timeout=timeout)
        if resp.status_code == 200:
            return resp.text.strip()
    except Exception:
        return None
    return None


def get_random_user_agent() -> str:
    agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7; rv:115.0) Gecko/20100101 Firefox/115.0',
        'Mozilla/5.0 (X11; Linux x86_64; rv:119.0) Gecko/20100101 Firefox/119.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]
    return random.choice(agents)


def is_headless_enabled() -> bool:
    """Return whether browsers should run headless based on the BROWSER_HEADLESS env var.

    Defaults to True when the variable is not set.
    Accepts: '1','0','true','false','yes','no' (case-insensitive).
    """
    try:
        v = os.getenv('BROWSER_HEADLESS', '1')
        print(f"BROWSER_HEADLESS={v}")
        return str(v).lower() in ('1', 'true', 'yes')
    except Exception:
        print("BROWSER_HEADLESS not set, defaulting to True")
        return True


def parse_post_time(post_time_str: str) -> int:
    # Example: "19 hours 14 minutes ago (Eastern Time)"
    hours = 0
    minutes = 0
    if not post_time_str:
        return 99999  # treat as very old
    m = re.search(r"(\d+)\s*hour", post_time_str)
    if m:
        hours = int(m.group(1))
    m = re.search(r"(\d+)\s*minute", post_time_str)
    if m:
        minutes = int(m.group(1))
    return hours * 60 + minutes
