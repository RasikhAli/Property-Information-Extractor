"""
Data models for property information
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PropertyOwner:
    """Property owner/agent information"""
    name: Optional[str] = None
    phone: Optional[str] = None
    area: Optional[str] = None  # Office area/location
    building: Optional[str] = None  # Building they're selling in
    unit: Optional[str] = None  # The unit they're selling
    size: Optional[str] = None  # Size of the property they're selling


@dataclass
class PropertyInfo:
    """Complete property information"""
    unit_number: Optional[str] = None  # Actual unit number (e.g., "Unit 1234", "A-505")
    building_name: Optional[str] = None  # Building name
    property_location: Optional[str] = None  # Hierarchical location
    property_subtype: Optional[str] = None  # Apartment, Villa, Townhouse, etc.
    rooms: Optional[str] = None  # Number of bedrooms or "Studio"
    property_size: Optional[str] = None  # Size in sqft
    reference_number: Optional[str] = None  # Property reference/permit number
    listing_id: Optional[str] = None  # Listing ID from URL
    owners: List[PropertyOwner] = field(default_factory=list)

    def get_description(self) -> str:
        """Generate concise description: type, name, unit"""
        parts = []
        if self.property_subtype:
            parts.append(self.property_subtype)
        if self.building_name:
            parts.append(self.building_name)
        if self.unit_number:
            parts.append(f"Unit {self.unit_number}")
        return ", ".join(parts) if parts else "N/A"

    def to_dict(self):
        """Convert to dictionary format"""
        return {
            'unit_number': self.unit_number,
            'building_name': self.building_name,
            'property_description': self.get_description(),
            'property_location': self.property_location,
            'property_subtype': self.property_subtype,
            'rooms': self.rooms,
            'property_size': self.property_size,
            'reference_number': self.reference_number,
            'listing_id': self.listing_id,
            'owners': [
                {
                    'name': owner.name,
                    'phone': owner.phone,
                    'area': owner.area,
                    'building': owner.building,
                    'unit': owner.unit,
                    'size': owner.size
                }
                for owner in self.owners
            ]
        }

    def __str__(self):
        """String representation"""
        result = f"""
Property Information:
--------------------
Unit Number: {self.unit_number or 'N/A'}
Building Name: {self.building_name or 'N/A'}
Property Description: {self.get_description()}
Property Location: {self.property_location or 'N/A'}
Property Subtype: {self.property_subtype or 'N/A'}
Rooms: {self.rooms or 'N/A'}
Property Size: {self.property_size or 'N/A'}
Reference Number: {self.reference_number or 'N/A'}
Listing ID: {self.listing_id or 'N/A'}

Property Owners:
"""
        for i, owner in enumerate(self.owners, 1):
            result += f"""
Owner {i} Details:
  Name: {owner.name or 'N/A'}
  Phone: {owner.phone or 'N/A'}
  Area: {owner.area or 'N/A'}
  Building: {owner.building or 'N/A'}
  Unit: {owner.unit or 'N/A'}
  Size: {owner.size or 'N/A'}
"""
        return result

