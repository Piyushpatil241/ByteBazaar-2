# import requests
# from bs4 import BeautifulSoup
# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.common.by import By
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from fake_useragent import UserAgent
# import time
# import re
# from decimal import Decimal
# import logging

# logger = logging.getLogger(__name__)

# class BaseScraper:
#     def __init__(self):
#         self.ua = UserAgent()
#         self.session = requests.Session()
#         self.session.headers.update({
#             'User-Agent': self.ua.random,
#             'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
#             'Accept-Language': 'en-US,en;q=0.5',
#             'Accept-Encoding': 'gzip, deflate',
#             'Connection': 'keep-alive',
#         })
    
#     def get_selenium_driver(self):
#         chrome_options = Options()
#         chrome_options.add_argument('--headless')
#         chrome_options.add_argument('--no-sandbox')
#         chrome_options.add_argument('--disable-dev-shm-usage')
#         chrome_options.add_argument('--disable-gpu')
#         chrome_options.add_argument('--window-size=1920,1080')
#         chrome_options.add_argument(f'--user-agent={self.ua.random}')
        
#         try:
#             driver = webdriver.Chrome(options=chrome_options)
#             return driver
#         except Exception as e:
#             logger.error(f"Failed to create Chrome driver: {e}")
#             return None
    
#     def clean_price(self, price_text):
#         """Extract numeric price from text"""
#         if not price_text:
#             return None
        
#         # Remove currency symbols and extra text
#         price_text = re.sub(r'[^\d.,]', '', str(price_text))
#         price_text = price_text.replace(',', '')
        
#         try:
#             return Decimal(price_text)
#         except:
#             return None

# class AmazonScraper(BaseScraper):
#     def __init__(self):
#         super().__init__()
#         self.base_url = "https://www.amazon.in"
#         self.search_url = "https://www.amazon.in/s"
    
#     def search_products(self, query, category=None):
#         """Search for products on Amazon"""
#         try:
#             params = {
#                 'k': query,
#                 'ref': 'sr_pg_1'
#             }
            
#             if category:
#                 params['i'] = self.get_category_id(category)
            
#             response = self.session.get(self.search_url, params=params, timeout=10)
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             products = []
#             product_cards = soup.find_all('div', {'data-component-type': 's-search-result'})
            
#             for card in product_cards[:10]:  # Limit to 10 results
#                 try:
#                     product = self.extract_product_info(card)
#                     if product:
#                         products.append(product)
#                 except Exception as e:
#                     logger.error(f"Error extracting product from Amazon: {e}")
#                     continue
            
#             return products
            
#         except Exception as e:
#             logger.error(f"Error searching Amazon: {e}")
#             return []
    
#     def extract_product_info(self, card):
#         """Extract product information from Amazon product card"""
#         try:
#             # Product name
#             name_elem = card.find('h2', class_='a-size-mini')
#             if not name_elem:
#                 name_elem = card.find('span', class_='a-size-medium')
#             name = name_elem.get_text(strip=True) if name_elem else None
            
#             # Price
#             price_elem = card.find('span', class_='a-price-whole')
#             if not price_elem:
#                 price_elem = card.find('span', class_='a-offscreen')
#             price = self.clean_price(price_elem.get_text(strip=True)) if price_elem else None
            
#             # Product URL
#             link_elem = card.find('h2', class_='a-size-mini').find('a') if card.find('h2', class_='a-size-mini') else None
#             if not link_elem:
#                 link_elem = card.find('a', class_='a-link-normal')
#             product_url = self.base_url + link_elem['href'] if link_elem and link_elem.get('href') else None
            
#             # Image URL
#             img_elem = card.find('img', class_='s-image')
#             image_url = img_elem['src'] if img_elem and img_elem.get('src') else None
            
#             # Rating
#             rating_elem = card.find('span', class_='a-icon-alt')
#             rating = rating_elem.get_text(strip=True).split()[0] if rating_elem else None
            
#             if name and price and product_url:
#                 return {
#                     'name': name,
#                     'price': price,
#                     'product_url': product_url,
#                     'image_url': image_url,
#                     'rating': rating,
#                     'website': 'Amazon'
#                 }
#         except Exception as e:
#             logger.error(f"Error extracting Amazon product info: {e}")
        
#         return None
    
#     def get_category_id(self, category):
#         """Get Amazon category ID for filtering"""
#         category_map = {
#             'cpu': 'computers',
#             'gpu': 'computers',
#             'ram': 'computers',
#             'motherboard': 'computers',
#             'storage': 'computers',
#             'psu': 'computers',
#             'case': 'computers',
#             'cooling': 'computers'
#         }
#         return category_map.get(category, 'computers')

# class FlipkartScraper(BaseScraper):
#     def __init__(self):
#         super().__init__()
#         self.base_url = "https://www.flipkart.com"
#         self.search_url = "https://www.flipkart.com/search"
    
#     def search_products(self, query, category=None):
#         """Search for products on Flipkart"""
#         try:
#             params = {
#                 'q': query,
#                 'otracker': 'search',
#                 'otracker1': 'search',
#                 'marketplace': 'FLIPKART',
#                 'as-show': 'on',
#                 'as': 'off'
#             }
            
#             response = self.session.get(self.search_url, params=params, timeout=10)
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             products = []
#             product_cards = soup.find_all('div', {'data-id': True})
            
#             for card in product_cards[:10]:  # Limit to 10 results
#                 try:
#                     product = self.extract_product_info(card)
#                     if product:
#                         products.append(product)
#                 except Exception as e:
#                     logger.error(f"Error extracting product from Flipkart: {e}")
#                     continue
            
#             return products
            
#         except Exception as e:
#             logger.error(f"Error searching Flipkart: {e}")
#             return []
    
#     def extract_product_info(self, card):
#         """Extract product information from Flipkart product card"""
#         try:
#             # Product name
#             name_elem = card.find('a', class_='s1Q9rs')
#             if not name_elem:
#                 name_elem = card.find('div', class_='_4rR01T')
#             name = name_elem.get_text(strip=True) if name_elem else None
            
#             # Price
#             price_elem = card.find('div', class_='_30jeq3')
#             if not price_elem:
#                 price_elem = card.find('div', class_='_25b18c')
#             price = self.clean_price(price_elem.get_text(strip=True)) if price_elem else None
            
#             # Product URL
#             link_elem = card.find('a', class_='s1Q9rs')
#             if not link_elem:
#                 link_elem = card.find('a', class_='_1fQZEK')
#             product_url = self.base_url + link_elem['href'] if link_elem and link_elem.get('href') else None
            
#             # Image URL
#             img_elem = card.find('img', class_='_396cs4')
#             image_url = img_elem['src'] if img_elem and img_elem.get('src') else None
            
#             # Rating
#             rating_elem = card.find('div', class_='_3LWZlK')
#             rating = rating_elem.get_text(strip=True) if rating_elem else None
            
#             if name and price and product_url:
#                 return {
#                     'name': name,
#                     'price': price,
#                     'product_url': product_url,
#                     'image_url': image_url,
#                     'rating': rating,
#                     'website': 'Flipkart'
#                 }
#         except Exception as e:
#             logger.error(f"Error extracting Flipkart product info: {e}")
        
#         return None

# class MDComputersScraper(BaseScraper):
#     def __init__(self):
#         super().__init__()
#         self.base_url = "https://www.mdcomputers.in"
#         self.search_url = "https://www.mdcomputers.in/search"
    
#     def search_products(self, query, category=None):
#         """Search for products on MDComputers"""
#         try:
#             params = {
#                 'search': query
#             }
            
#             response = self.session.get(self.search_url, params=params, timeout=10)
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             products = []
#             product_cards = soup.find_all('div', class_='product-item')
            
#             for card in product_cards[:10]:  # Limit to 10 results
#                 try:
#                     product = self.extract_product_info(card)
#                     if product:
#                         products.append(product)
#                 except Exception as e:
#                     logger.error(f"Error extracting product from MDComputers: {e}")
#                     continue
            
#             return products
            
#         except Exception as e:
#             logger.error(f"Error searching MDComputers: {e}")
#             return []
    
#     def extract_product_info(self, card):
#         """Extract product information from MDComputers product card"""
#         try:
#             # Product name
#             name_elem = card.find('h3', class_='product-name')
#             if not name_elem:
#                 name_elem = card.find('a', class_='product-name')
#             name = name_elem.get_text(strip=True) if name_elem else None
            
#             # Price
#             price_elem = card.find('span', class_='price')
#             if not price_elem:
#                 price_elem = card.find('div', class_='price')
#             price = self.clean_price(price_elem.get_text(strip=True)) if price_elem else None
            
#             # Product URL
#             link_elem = card.find('a', class_='product-name')
#             if not link_elem:
#                 link_elem = card.find('a')
#             product_url = link_elem['href'] if link_elem and link_elem.get('href') else None
#             if product_url and not product_url.startswith('http'):
#                 product_url = self.base_url + product_url
            
#             # Image URL
#             img_elem = card.find('img', class_='product-image')
#             if not img_elem:
#                 img_elem = card.find('img')
#             image_url = img_elem['src'] if img_elem and img_elem.get('src') else None
#             if image_url and not image_url.startswith('http'):
#                 image_url = self.base_url + image_url
            
#             if name and price and product_url:
#                 return {
#                     'name': name,
#                     'price': price,
#                     'product_url': product_url,
#                     'image_url': image_url,
#                     'website': 'MDComputers'
#                 }
#         except Exception as e:
#             logger.error(f"Error extracting MDComputers product info: {e}")
        
#         return None

# class VedantComputersScraper(BaseScraper):
#     def __init__(self):
#         super().__init__()
#         self.base_url = "https://www.vedantcomputers.com"
#         self.search_url = "https://www.vedantcomputers.com/search"
    
#     def search_products(self, query, category=None):
#         """Search for products on VedantComputers"""
#         try:
#             params = {
#                 'search': query
#             }
            
#             response = self.session.get(self.search_url, params=params, timeout=10)
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             products = []
#             product_cards = soup.find_all('div', class_='product-item')
            
#             for card in product_cards[:10]:  # Limit to 10 results
#                 try:
#                     product = self.extract_product_info(card)
#                     if product:
#                         products.append(product)
#                 except Exception as e:
#                     logger.error(f"Error extracting product from VedantComputers: {e}")
#                     continue
            
#             return products
            
#         except Exception as e:
#             logger.error(f"Error searching VedantComputers: {e}")
#             return []
    
#     def extract_product_info(self, card):
#         """Extract product information from VedantComputers product card"""
#         try:
#             # Product name
#             name_elem = card.find('h3', class_='product-name')
#             if not name_elem:
#                 name_elem = card.find('a', class_='product-name')
#             name = name_elem.get_text(strip=True) if name_elem else None
            
#             # Price
#             price_elem = card.find('span', class_='price')
#             if not price_elem:
#                 price_elem = card.find('div', class_='price')
#             price = self.clean_price(price_elem.get_text(strip=True)) if price_elem else None
            
#             # Product URL
#             link_elem = card.find('a', class_='product-name')
#             if not link_elem:
#                 link_elem = card.find('a')
#             product_url = link_elem['href'] if link_elem and link_elem.get('href') else None
#             if product_url and not product_url.startswith('http'):
#                 product_url = self.base_url + product_url
            
#             # Image URL
#             img_elem = card.find('img', class_='product-image')
#             if not img_elem:
#                 img_elem = card.find('img')
#             image_url = img_elem['src'] if img_elem and img_elem.get('src') else None
#             if image_url and not image_url.startswith('http'):
#                 image_url = self.base_url + image_url
            
#             if name and price and product_url:
#                 return {
#                     'name': name,
#                     'price': price,
#                     'product_url': product_url,
#                     'image_url': image_url,
#                     'website': 'VedantComputers'
#                 }
#         except Exception as e:
#             logger.error(f"Error extracting VedantComputers product info: {e}")
        
#         return None

# class ScraperManager:
#     def __init__(self):
#         self.scrapers = {
#             'amazon': AmazonScraper(),
#             'flipkart': FlipkartScraper(),
#             'mdcomputers': MDComputersScraper(),
#             'vedantcomputers': VedantComputersScraper(),
#         }
    
#     def search_all_websites(self, query, category=None):
#         """Search for products across all websites"""
#         all_products = []
        
#         for name, scraper in self.scrapers.items():
#             try:
#                 logger.info(f"Searching {name} for: {query}")
#                 products = scraper.search_products(query, category)
#                 all_products.extend(products)
#                 time.sleep(1)  # Be respectful to websites
#             except Exception as e:
#                 logger.error(f"Error searching {name}: {e}")
#                 continue
        
#         return all_products
    
#     def get_cheapest_price(self, products):
#         """Get the cheapest price from all products"""
#         if not products:
#             return None
        
#         cheapest = min(products, key=lambda x: x['price'])
#         return cheapest
