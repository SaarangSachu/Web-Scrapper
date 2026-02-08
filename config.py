# config.py

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
}

# CSS Selectors for different sites
# These are subject to change and might need frequent updates.
SELECTORS = {
    'amazon': {
        'title': ['#productTitle', '#title', '#ebooksProductTitle'],
        'price': ['.a-price-whole', '#priceblock_ourprice', '#priceblock_dealprice', '.a-offscreen'],
    },
    'ebay': {
        'title': ['h1.x-item-title__mainTitle', '#itemTitle', '.x-item-title__mainTitle'],
        'price': ['.x-price-primary', '#prcIsum', '.main-price'],
    },
    'flipkart': {
        'title': ['.B_NuCI', '.super-title', 'span.B_NuCI', '.yhB1nd'],
        'price': ['._30jeq3', '._30jeq3._16Jk6d', '.div._30jeq3', 'div._30jeq3._16Jk6d'],
    },
    'meesho': {
        'title': ['p.NewProductCard__ProductTitle_Desktop-sc-j0e7tu-4', '.sc-eDvSVe', 'h1'],
        'price': ['h4.NewProductCard__PriceRow-sc-j0e7tu-5', '.sc-hBEYos', 'h4'],
    }
}
