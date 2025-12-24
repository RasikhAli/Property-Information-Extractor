"""
PropertyFinder extractor
"""

import re
import json
from src.models import PropertyInfo, PropertyOwner
from .base_extractor import BaseExtractor


class PropertyFinderExtractor(BaseExtractor):
    """Extractor for PropertyFinder.ae properties"""

    def extract_property_info(self) -> PropertyInfo:
        """Extract property information from PropertyFinder"""
        property_info = PropertyInfo()

        try:
            # First try to extract from JSON-LD structured data
            json_data = self._extract_json_ld()
            if json_data:
                property_info = self._extract_from_json(json_data)
            else:
                # Fallback to HTML parsing
                property_info.unit_number = self._extract_unit_number()
                property_info.building_name = self._extract_building_name()
                property_info.property_location = self._extract_location()
                property_info.property_subtype = self._extract_subtype()
                property_info.rooms = self._extract_rooms()
                property_info.owners = self._extract_owners()

        except Exception as e:
            print(f"Error extracting PropertyFinder property info: {e}")
            import traceback
            traceback.print_exc()

        return property_info

    def _extract_json_ld(self):
        """Extract JSON-LD structured data from the page"""
        try:
            # Find the script tag with id="plp-schema"
            script = self.soup.find('script', {'id': 'plp-schema', 'type': 'application/ld+json'})
            if script and script.string:
                return json.loads(script.string)
        except Exception as e:
            print(f"Error parsing JSON-LD: {e}")
        return None

    def _extract_from_json(self, data):
        """Extract property information from JSON-LD data"""
        property_info = PropertyInfo()

        try:
            # Navigate to the main entity
            main_entity = data.get('mainEntity', {}).get('mainEntity', {})

            # Extract building name and location from address
            address = main_entity.get('address', {})
            address_name = address.get('name', '')  # e.g., "Muwailih Building, Muwaileh, Sharjah"

            # Parse address to get building and location
            if address_name:
                parts = [p.strip() for p in address_name.split(',')]
                if len(parts) >= 1:
                    property_info.building_name = parts[0]  # First part is usually the building
                if len(parts) >= 2:
                    property_info.property_location = ' > '.join(parts[1:])  # Rest is location

            # Also get from breadcrumb for more detailed location
            breadcrumb = data.get('breadcrumb', {})
            if breadcrumb:
                items = breadcrumb.get('itemListElement', [])
                # Skip first item (Property Finder) and last item (property title)
                location_parts = [item.get('name') for item in items[1:-1] if item.get('name')]
                if location_parts:
                    property_info.property_location = ' > '.join(location_parts)

            # Extract property subtype from @type, name, URL, or breadcrumb
            property_types = main_entity.get('@type', [])
            name = main_entity.get('name', '').lower()
            url_lower = self.url.lower()

            # Check URL first (most reliable)
            if 'villa' in url_lower:
                property_info.property_subtype = 'Villa'
            elif 'townhouse' in url_lower:
                property_info.property_subtype = 'Townhouse'
            elif 'penthouse' in url_lower:
                property_info.property_subtype = 'Penthouse'
            elif 'apartment' in url_lower or 'studio' in url_lower:
                if 'studio' in name or 'studio' in url_lower:
                    property_info.property_subtype = 'Studio'
                else:
                    property_info.property_subtype = 'Apartment'
            # Fallback to name/description
            elif 'villa' in name:
                property_info.property_subtype = 'Villa'
            elif 'townhouse' in name:
                property_info.property_subtype = 'Townhouse'
            elif 'penthouse' in name:
                property_info.property_subtype = 'Penthouse'
            elif 'studio' in name:
                property_info.property_subtype = 'Studio'
            elif 'apartment' in name:
                property_info.property_subtype = 'Apartment'
            # Fallback to @type
            elif isinstance(property_types, list):
                for ptype in property_types:
                    if ptype in ['ApartmentComplex', 'Apartment']:
                        property_info.property_subtype = 'Apartment'
                        break
                    elif ptype == 'House':
                        property_info.property_subtype = 'House'
                        break

            # Extract floor size (area) - store in property_size, not unit_number
            floor_size = main_entity.get('floorSize', {})
            if floor_size:
                size_value = floor_size.get('value')
                size_unit = floor_size.get('unitText', 'sqft')
                if size_value:
                    property_info.property_size = f"{size_value} {size_unit}"

            # Extract listing ID from URL
            listing_id_match = re.search(r'-(\d+)\.html', self.url)
            if listing_id_match:
                property_info.listing_id = listing_id_match.group(1)

            # Extract reference number from page (will be done in HTML parsing)
            property_info.reference_number = self._extract_reference_number()

            # Extract rooms/bedrooms from description or name
            name = main_entity.get('name', '')
            description = main_entity.get('description', '')
            combined_text = f"{name} {description}"

            # Extract unit number from description or page
            property_info.unit_number = self._extract_unit_from_description(combined_text)

            # Look for bedroom count
            beds_match = re.search(r'(\d+)\s*(?:bed|bedroom|br)', combined_text, re.IGNORECASE)
            if beds_match:
                property_info.rooms = beds_match.group(1)
            elif 'studio' in combined_text.lower():
                property_info.rooms = 'Studio'

            # Extract owner/agent information
            offers = main_entity.get('offers', [])
            if offers and len(offers) > 0:
                offer = offers[0]
                offered_by = offer.get('offeredBy', {})

                owner = PropertyOwner()
                owner.name = offered_by.get('name')
                owner.phone = offered_by.get('telephone')

                # Get organization info
                org = offered_by.get('parentOrganization', {})
                if org:
                    owner.area = org.get('address', '')

                # Get property details for owner (the property they're selling)
                owner.building = property_info.building_name
                owner.unit = property_info.unit_number  # The unit they're selling
                owner.size = property_info.property_size  # The size of property they're selling

                if owner.name or owner.phone:
                    property_info.owners.append(owner)

        except Exception as e:
            print(f"Error extracting from JSON: {e}")
            import traceback
            traceback.print_exc()

        return property_info

    def _extract_reference_number(self):
        """Extract property reference/permit number from the page"""
        try:
            # Look for "Reference" label and its value
            ref_label = self.soup.find(string=re.compile(r'^\s*Reference\s*$', re.I))
            if ref_label:
                # Find the next sibling or parent's next sibling with the value
                parent = ref_label.find_parent()
                if parent:
                    # Look for the value in the next sibling or nearby elements
                    next_elem = parent.find_next_sibling()
                    if next_elem:
                        ref_value = next_elem.get_text(strip=True)
                        if ref_value and len(ref_value) > 5:  # Reference numbers are usually long
                            return ref_value

                    # Alternative: look for data-testid="property-regulatory-reference"
                    ref_elem = self.soup.find(attrs={'data-testid': 'property-regulatory-reference'})
                    if ref_elem:
                        return ref_elem.get_text(strip=True)
        except Exception as e:
            print(f"Error extracting reference number: {e}")

        return None

    def _extract_unit_from_description(self, text):
        """Extract actual unit number from description text"""
        if not text:
            return None

        # Look for patterns like "Unit 1234", "Unit A-505", "Unit No. 123", etc.
        # Be very strict to avoid false positives
        patterns = [
            r'Unit\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Z0-9\-]+)',  # Must have "No", "Number", or "#"
            r'Apt\.?\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Z0-9\-]+)',
            r'Apartment\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Z0-9\-]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                unit = match.group(1)
                # Make sure it's a valid unit number (contains digits or is alphanumeric)
                if re.search(r'\d', unit) and len(unit) <= 10:  # Must contain at least one digit
                    return f"Unit {unit}"

        return None

    def _extract_unit_number(self):
        """Extract unit number"""
        # Look for unit number in property facts
        facts = self.soup.find_all('li', class_=re.compile('property-fact', re.I))
        for fact in facts:
            text = fact.get_text()
            if 'unit' in text.lower():
                unit_match = re.search(r'Unit[:\s]+([A-Z0-9-]+)', text, re.IGNORECASE)
                if unit_match:
                    return unit_match.group(1)
        
        # Try to extract from description or title
        desc = self.soup.find('div', class_=re.compile('description', re.I))
        if desc:
            text = desc.get_text()
            unit_match = re.search(r'Unit[:\s]+([A-Z0-9-]+)', text, re.IGNORECASE)
            if unit_match:
                return unit_match.group(1)
        
        return None
    
    def _extract_building_name(self):
        """Extract building name"""
        # Look for building name in property details
        building_elem = self.soup.find('span', string=re.compile('Building', re.I))
        if building_elem:
            parent = building_elem.find_parent()
            if parent:
                return parent.text.replace('Building', '').strip()
        
        # Look in breadcrumbs
        breadcrumb = self.soup.find('nav', class_=re.compile('breadcrumb', re.I))
        if breadcrumb:
            links = breadcrumb.find_all('a')
            if len(links) > 2:
                return links[-2].text.strip()
        
        return None
    

    def _extract_location(self):
        """Extract property location"""
        # Look for location in breadcrumbs
        breadcrumb = self.soup.find('nav', class_=re.compile('breadcrumb', re.I))
        if breadcrumb:
            links = breadcrumb.find_all('a')
            locations = [link.text.strip() for link in links[1:]]
            return ' > '.join(locations)
        
        # Alternative: look for location element
        location_elem = self.soup.find('div', class_=re.compile('property-location', re.I))
        if location_elem:
            return location_elem.text.strip()
        
        # Look in title
        title = self.soup.find('h1')
        if title:
            location_match = re.search(r'in\s+([^,]+)', title.text)
            if location_match:
                return location_match.group(1).strip()
        
        return None
    
    def _extract_subtype(self):
        """Extract property subtype"""
        # Look for property type
        type_elem = self.soup.find('span', string=re.compile('Property Type', re.I))
        if type_elem:
            parent = type_elem.find_parent()
            if parent:
                return parent.text.replace('Property Type', '').strip()
        
        # Look in title
        title = self.soup.find('h1')
        if title:
            title_text = title.text.lower()
            if 'apartment' in title_text:
                return 'Apartment'
            elif 'villa' in title_text:
                return 'Villa'
            elif 'townhouse' in title_text:
                return 'Townhouse'
            elif 'penthouse' in title_text:
                return 'Penthouse'
            elif 'studio' in title_text:
                return 'Studio'
        
        return None
    
    def _extract_rooms(self):
        """Extract number of rooms/bedrooms"""
        # Look for bedroom count in property facts
        beds_elem = self.soup.find('span', class_=re.compile('bedroom', re.I))
        if beds_elem:
            beds_match = re.search(r'(\d+)', beds_elem.text)
            if beds_match:
                return beds_match.group(1)
        
        # Alternative pattern in title
        title = self.soup.find('h1')
        if title:
            beds_match = re.search(r'(\d+)\s*(?:Bed|BR|Bedroom)', title.text, re.IGNORECASE)
            if beds_match:
                return beds_match.group(1)
        
        return None
    
    def _extract_owners(self):
        """Extract property owner information"""
        owners = []
        
        # Look for agent information
        agent_section = self.soup.find('div', class_=re.compile('agent-details|broker', re.I))
        if agent_section:
            owner = PropertyOwner()
            
            # Extract name
            name_elem = agent_section.find('h3') or agent_section.find('div', class_=re.compile('name', re.I))
            if name_elem:
                owner.name = name_elem.text.strip()
            
            # Extract phone
            phone_elem = agent_section.find('a', href=re.compile('tel:'))
            if phone_elem:
                owner.phone = phone_elem.get('href', '').replace('tel:', '').strip()
            
            if owner.name or owner.phone:
                owners.append(owner)
        
        return owners

