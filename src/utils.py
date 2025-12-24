"""
Utility functions for the property extractor
"""

import re
from urllib.parse import urlparse
from typing import Optional
from . import config


def identify_platform(url: str) -> Optional[str]:
    """
    Identify which platform the URL belongs to
    
    Args:
        url: The property URL
        
    Returns:
        Platform name or None if not recognized
    """
    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower()
    
    for platform, platform_domain in config.SUPPORTED_PLATFORMS.items():
        if platform_domain in domain:
            return platform
    
    return None


def get_extractor_class(platform: str):
    """
    Get the appropriate extractor class for the platform
    
    Args:
        platform: Platform name
        
    Returns:
        Extractor class
    """
    from extractors import BayutExtractor, DubizzleExtractor, PropertyFinderExtractor
    
    extractors = {
        'bayut': BayutExtractor,
        'dubizzle': DubizzleExtractor,
        'propertyfinder': PropertyFinderExtractor
    }
    
    return extractors.get(platform)


def validate_url(url: str) -> bool:
    """
    Validate if the URL is properly formatted
    
    Args:
        url: URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False


def format_phone_number(phone: str) -> str:
    """
    Format phone number to a standard format
    
    Args:
        phone: Raw phone number
        
    Returns:
        Formatted phone number
    """
    # Remove all non-digit characters
    digits = re.sub(r'\D', '', phone)
    
    # Format based on length
    if len(digits) >= 10:
        return f"+{digits}"
    
    return phone

