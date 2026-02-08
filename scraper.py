import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import logging
import re
import json
from fake_useragent import UserAgent
import config

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_headers():
    """Returns headers."""
    # Using fixed headers for now as random UA seems to trigger blocks/mobile views inconsistent with selectors
    return config.HEADERS

def clean_price(price_str):
    """Extracts numeric price from string."""
    if not price_str:
        return None
    
    # Remove currency symbols and commas
    cleaned = re.sub(r'[^\d.]', '', price_str)
    
    try:
        return float(cleaned)
    except ValueError:
        return None

def get_domain(url):
    """Extracts domain from URL to identify the retailer."""
    parsed_uri = urlparse(url)
    domain = parsed_uri.netloc
    if 'amazon' in domain:
        return 'amazon'
    elif 'ebay' in domain:
        return 'ebay'
    elif 'flipkart' in domain:
        return 'flipkart'
    elif 'meesho' in domain:
        return 'meesho'
    return None

def scrape_amazon(soup):
    """Specific logic for Amazon."""
    title = None
    price = None

    for selector in config.SELECTORS['amazon']['title']:
        element = soup.select_one(selector)
        if element:
            title = element.get_text(strip=True)
            break
            
    for selector in config.SELECTORS['amazon']['price']:
        element = soup.select_one(selector)
        if element:
            # Amazon often has hidden text in price, e.g. "Price: $19.99" or offscreen text
            # .a-price-whole usually just gives the whole number part, we might miss cents
            # Let's try to get text and clean it
            price_text = element.get_text(strip=True)
            price = clean_price(price_text)
            if price:
                break
    
    return title, price

def scrape_ebay(soup):
    """Specific logic for eBay."""
    title = None
    price = None

    for selector in config.SELECTORS['ebay']['title']:
        element = soup.select_one(selector)
        if element:
            title = element.get_text(strip=True)
            # Ebay titles often have "Details about  " prefix
            title = title.replace("Details about", "").strip()
            break

    for selector in config.SELECTORS['ebay']['price']:
        element = soup.select_one(selector)
        if element:
            price_text = element.get_text(strip=True)
            price = clean_price(price_text)
            if price:
                break
                
    return title, price

def scrape_flipkart(soup):
    """Specific logic for Flipkart."""
    title = None
    price = None

    # Try JSON-LD first (Robust)
    try:
        scripts = soup.find_all('script', type='application/ld+json')
        for script in scripts:
            if not script.string: continue
            try:
                data = json.loads(script.string)
            except json.JSONDecodeError: continue

            product_data = None
            if isinstance(data, list):
                for item in data:
                    if item.get('@type') == 'Product':
                        product_data = item
                        break
            elif isinstance(data, dict):
                if data.get('@type') == 'Product':
                    product_data = data
            
            if product_data:
                if not title:
                    title = product_data.get('name')
                
                offers = product_data.get('offers')
                if offers:
                    if isinstance(offers, list):
                        # Take first offer
                        p = offers[0].get('price')
                        if p: price = float(p)
                    elif isinstance(offers, dict):
                        p = offers.get('price')
                        if p: price = float(p)
                
                if price:
                    break
    except Exception as e:
        logging.warning(f"Error parsing JSON-LD: {e}")

    # Fallback to Selectors
    if not title:
        for selector in config.SELECTORS['flipkart']['title']:
            element = soup.select_one(selector)
            if element:
                title = element.get_text(strip=True)
                break

    if not price:
        for selector in config.SELECTORS['flipkart']['price']:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text(strip=True)
                price = clean_price(price_text)
                if price:
                    break
    
    return title, price

def scrape_meesho(soup):
    """Specific logic for Meesho."""
    title = None
    price = None

    for selector in config.SELECTORS['meesho']['title']:
        element = soup.select_one(selector)
        if element:
            title = element.get_text(strip=True)
            break

    for selector in config.SELECTORS['meesho']['price']:
        element = soup.select_one(selector)
        if element:
            price_text = element.get_text(strip=True)
            price = clean_price(price_text)
            if price:
                break
    
    return title, price

def get_price(url):
    """Main function to get product details."""
    domain = get_domain(url)
    if not domain:
        logging.error(f"Unsupported domain for URL: {url}")
        return None, None

    headers = get_headers()
    try:
        session = requests.Session()
        # allow_redirects=True is default, but explicit is good
        response = session.get(url, headers=headers, timeout=10, allow_redirects=True)
        response.raise_for_status()
        
        # Log if URL changed (redirected)
        if response.history:
             logging.info(f"Redirected to: {response.url}")

        soup = BeautifulSoup(response.content, 'html.parser')
        
        if domain == 'amazon':
            return scrape_amazon(soup)
        elif domain == 'ebay':
            return scrape_ebay(soup)
        elif domain == 'flipkart':
            return scrape_flipkart(soup)
        elif domain == 'meesho':
            return scrape_meesho(soup)
            
    except requests.exceptions.RequestException as e:
        logging.error(f"Error fetching {url}: {e}")
        return None, None
    except Exception as e:
        logging.error(f"Error parsing {url}: {e}")
        return None, None
        
    return None, None
