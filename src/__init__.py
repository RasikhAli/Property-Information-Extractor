"""
Property Information Extractor - Source Package
Contains models, utilities, and configuration for the property extractor
"""

from .models import PropertyInfo, PropertyOwner
from .utils import identify_platform, get_extractor_class, validate_url, format_phone_number
from .config import SUPPORTED_PLATFORMS, USER_AGENT, REQUEST_TIMEOUT, USE_SELENIUM, HEADLESS_MODE

__all__ = [
    'PropertyInfo',
    'PropertyOwner',
    'identify_platform',
    'get_extractor_class',
    'validate_url',
    'format_phone_number',
    'SUPPORTED_PLATFORMS',
    'USER_AGENT',
    'REQUEST_TIMEOUT',
    'USE_SELENIUM',
    'HEADLESS_MODE',
]

