"""
Base extractor class for all property platforms
"""

from abc import ABC, abstractmethod
from typing import Optional
import requests
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from src.models import PropertyInfo
from src import config


class BaseExtractor(ABC):
    """Base class for property extractors"""

    # Class-level shared driver instance
    _shared_driver = None

    def __init__(self, url: str, driver=None):
        self.url = url
        self.soup = None
        self.driver = driver  # Use provided driver or create new one
        
    def fetch_page(self, use_selenium: bool = False):
        """Fetch the page content"""
        if use_selenium or config.USE_SELENIUM:
            return self._fetch_with_selenium()
        else:
            return self._fetch_with_requests()
    
    def _fetch_with_requests(self):
        """Fetch page using requests library"""
        try:
            headers = {'User-Agent': config.USER_AGENT}
            response = requests.get(self.url, headers=headers, timeout=config.REQUEST_TIMEOUT)
            response.raise_for_status()
            self.soup = BeautifulSoup(response.content, 'lxml')
            return True
        except Exception as e:
            print(f"Error fetching page with requests: {e}")
            return False
    
    def _fetch_with_selenium(self):
        """Fetch page using Selenium for dynamic content"""
        try:
            # Use existing driver if provided, otherwise create a new one
            if not self.driver:
                # Create undetected Chrome options
                options = uc.ChromeOptions()

                # Anti-detection measures
                if config.HEADLESS_MODE:
                    options.add_argument('--headless=new')

                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--start-maximized')

                # Create undetected Chrome driver
                self.driver = uc.Chrome(options=options, version_main=None)

            self.driver.get(self.url)

            # Wait for page to load - increased timeout for dynamic content
            import time
            print("Waiting for page to fully load...")
            time.sleep(15)  # Increased wait time for JavaScript to render

            page_source = self.driver.page_source
            self.soup = BeautifulSoup(page_source, 'lxml')
            return True
        except Exception as e:
            print(f"Error fetching page with Selenium: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    @abstractmethod
    def extract_property_info(self) -> PropertyInfo:
        """Extract property information from the page"""
        pass
    
    def extract(self) -> Optional[PropertyInfo]:
        """Main extraction method"""
        if self.fetch_page():
            return self.extract_property_info()
        return None

    @classmethod
    def initialize_shared_driver(cls):
        """Initialize a shared browser instance for all extractors"""
        if cls._shared_driver is None:
            try:
                print("Initializing undetected Chrome browser...")
                # Create undetected Chrome options
                options = uc.ChromeOptions()

                # Anti-detection measures
                if config.HEADLESS_MODE:
                    options.add_argument('--headless=new')
                    print("Running in headless mode")
                else:
                    print("Running in visible mode (better for bot detection bypass)")

                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--start-maximized')

                # Create undetected Chrome driver
                cls._shared_driver = uc.Chrome(options=options, version_main=None)

                print("✓ Chrome browser initialized and ready")
            except Exception as e:
                print(f"Error initializing shared driver: {e}")
                import traceback
                traceback.print_exc()
                cls._shared_driver = None

        return cls._shared_driver

    @classmethod
    def close_shared_driver(cls):
        """Close the shared browser instance"""
        if cls._shared_driver:
            try:
                cls._shared_driver.quit()
                print("✓ Chrome browser closed")
            except Exception as e:
                print(f"Error closing shared driver: {e}")
            finally:
                cls._shared_driver = None

