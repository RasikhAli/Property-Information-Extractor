"""
Configuration file for the property extractor
"""

# Supported platforms
SUPPORTED_PLATFORMS = {
    'bayut': 'bayut.com',
    'dubizzle': 'dubizzle.com',
    'propertyfinder': 'propertyfinder.ae'
}

# User agent for requests
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

# Request timeout
REQUEST_TIMEOUT = 30

# Selenium options
USE_SELENIUM = True  # Set to True if dynamic content loading is needed
HEADLESS_MODE = False  # Run browser in headless mode (background) - Set to False for better bot detection bypass

