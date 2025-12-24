"""
Property Information Extractor
Extract property details from Bayut, Dubizzle, and PropertyFinder URLs
"""

import json
import atexit
from typing import Optional
from src.models import PropertyInfo
from src.utils import identify_platform, get_extractor_class, validate_url
from extractors.base_extractor import BaseExtractor


def extract_property_from_url(url: str, driver=None) -> Optional[PropertyInfo]:
    """
    Extract property information from a URL

    Args:
        url: Property listing URL
        driver: Optional Selenium WebDriver instance to reuse

    Returns:
        PropertyInfo object or None if extraction fails
    """
    # Validate URL
    if not validate_url(url):
        print(f"Error: Invalid URL format: {url}")
        return None

    # Identify platform
    platform = identify_platform(url)
    if not platform:
        print(f"Error: Unsupported platform. URL must be from Bayut, Dubizzle, or PropertyFinder")
        return None

    print(f"Detected platform: {platform.upper()}")

    # Get appropriate extractor
    extractor_class = get_extractor_class(platform)
    if not extractor_class:
        print(f"Error: No extractor available for platform: {platform}")
        return None

    # Extract property information
    print(f"Extracting property information from {url}...")
    extractor = extractor_class(url, driver=driver)
    property_info = extractor.extract()

    return property_info


def main():
    """Main application entry point"""
    print("=" * 60)
    print("Property Information Extractor")
    print("Supports: Bayut, Dubizzle, PropertyFinder")
    print("=" * 60)
    print("Type 'exit' or 'quit' to stop the application")
    print("=" * 60)
    print()

    # Initialize shared browser at startup
    print("Initializing Chrome browser...")
    driver = BaseExtractor.initialize_shared_driver()

    # Register cleanup function to close browser on exit
    atexit.register(BaseExtractor.close_shared_driver)

    if not driver:
        print("Warning: Failed to initialize browser. Extraction may not work properly.")

    print()

    try:
        while True:
            # Get URL from user input
            url = input("\nEnter property URL (or 'exit' to quit): ").strip()

            # Check for exit command
            if url.lower() in ['exit', 'quit', 'q']:
                print("\nThank you for using Property Information Extractor!")
                print("Goodbye!")
                break

            if not url:
                print("Error: No URL provided. Please try again.")
                continue

            # Extract property information using shared driver
            property_info = extract_property_from_url(url, driver=driver)

            if property_info:
                print("\n" + "=" * 60)
                print("EXTRACTION SUCCESSFUL")
                print("=" * 60)
                print(property_info)

                # Option to save to JSON
                save_option = input("\nSave to JSON file? (y/n): ").strip().lower()
                if save_option == 'y':
                    filename = input("Enter filename (default: property_info.json): ").strip()
                    if not filename:
                        filename = "property_info.json"

                    if not filename.endswith('.json'):
                        filename += '.json'

                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(property_info.to_dict(), f, indent=2, ensure_ascii=False)

                    print(f"✓ Property information saved to {filename}")
            else:
                print("\n" + "=" * 60)
                print("EXTRACTION FAILED")
                print("=" * 60)
                print("Could not extract property information from the provided URL")
                print("Please check the URL and try again")
    finally:
        # Ensure browser is closed even if there's an error
        BaseExtractor.close_shared_driver()


if __name__ == "__main__":
    main()
