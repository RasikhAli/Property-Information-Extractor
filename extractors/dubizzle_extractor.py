"""
Dubizzle property extractor
"""

import re
import json
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from src.models import PropertyInfo, PropertyOwner
from .base_extractor import BaseExtractor


class DubizzleExtractor(BaseExtractor):
    """Extractor for Dubizzle.com properties"""

    def extract_property_info(self) -> PropertyInfo:
        """Extract property information from Dubizzle"""
        property_info = PropertyInfo()

        try:
            # Try to extract from __NEXT_DATA__ JSON first (more reliable)
            next_data = self._get_next_data()
            if next_data:
                property_info = self._extract_from_json(next_data)
            else:
                # Fallback to HTML parsing
                print("Warning: Could not find __NEXT_DATA__, falling back to HTML parsing")
                property_info = self._extract_from_html()

        except Exception as e:
            print(f"Error extracting Dubizzle property info: {e}")
            import traceback
            traceback.print_exc()

        return property_info

    def _get_next_data(self):
        """Extract __NEXT_DATA__ JSON from the page"""
        try:
            # Execute JavaScript to get the data
            next_data = self.driver.execute_script("return window.__NEXT_DATA__;")
            return next_data
        except Exception as e:
            print(f"Could not extract __NEXT_DATA__: {e}")
            return None

    def _extract_from_json(self, next_data):
        """Extract property information from __NEXT_DATA__ JSON"""
        property_info = PropertyInfo()

        try:
            # Navigate to the property data
            page_props = next_data.get('props', {}).get('pageProps', {})
            redux_actions = page_props.get('reduxWrapperActionsGIPP', [])

            # Find the action with property data
            property_data = None
            for action in redux_actions:
                if action.get('type') == 'lpvUi/setListingData':
                    property_data = action.get('payload', {})
                    break

            if not property_data:
                print("Warning: Could not find property data in __NEXT_DATA__")
                return property_info

            # Extract basic information
            property_info.listing_id = str(property_data.get('listing_id', ''))

            # Extract bedrooms
            bedrooms = property_data.get('bedrooms')
            if bedrooms:
                property_info.rooms = f"{bedrooms} Beds"

            # Extract bathrooms
            bathrooms = property_data.get('bathrooms')

            # Extract size
            size = property_data.get('size')
            if size:
                property_info.property_size = f"{size} sqft"

            # Extract location
            location_path = property_data.get('location_path', [])
            if location_path:
                locations = [loc.get('name', {}).get('en', '') for loc in location_path if loc.get('name')]
                property_info.property_location = ' > '.join(filter(None, locations))

            # Extract building name from new_project_info or offplan_project_info
            new_project = property_data.get('new_project_info', {})
            if new_project:
                building_location = new_project.get('location', {})
                if building_location:
                    property_info.building_name = building_location.get('name', {}).get('en', '')

            # If no building name, try offplan_project_info
            if not property_info.building_name:
                offplan_info = property_data.get('offplan_project_info', [])
                for info in offplan_info:
                    if info.get('title') == 'Project Name':
                        property_info.building_name = info.get('value', '')
                        break

            # Extract description
            description = property_data.get('description', {})
            if description:
                desc_text = description.get('en', '')
                # Remove HTML tags
                desc_text = re.sub(r'<[^>]+>', ' ', desc_text)
                # Clean up whitespace
                desc_text = ' '.join(desc_text.split())
                property_info.property_description = desc_text[:500] if len(desc_text) > 500 else desc_text

            # Extract property subtype from category
            category = property_data.get('category', {})
            if category:
                property_info.property_subtype = category.get('name', {}).get('en', '')

            # Extract owner information
            listed_by = property_data.get('listed_by', {})
            if listed_by:
                owner = PropertyOwner()
                owner.name = listed_by.get('name', {}).get('en', '')

                # Extract phone if available
                if property_data.get('has_whatsapp_number'):
                    # Phone number might be in a different field
                    pass

                if owner.name:
                    property_info.owners = [owner]

            # Extract reference number from property_info array
            prop_info_array = property_data.get('property_info', [])
            for info in prop_info_array:
                if 'Permit Number' in info.get('title', {}).get('en', ''):
                    property_info.reference_number = info.get('value', '')
                    break

        except Exception as e:
            print(f"Error extracting from JSON: {e}")
            import traceback
            traceback.print_exc()

        return property_info

    def _extract_from_html(self):
        """Fallback: Extract property information from HTML"""
        property_info = PropertyInfo()

        try:
            # Extract unit number from URL or page content
            property_info.unit_number = self._extract_unit_number()

            # Extract building name
            property_info.building_name = self._extract_building_name()

            # Extract location
            property_info.property_location = self._extract_location()

            # Extract property subtype
            property_info.property_subtype = self._extract_subtype()

            # Extract rooms
            property_info.rooms = self._extract_rooms()

            # Extract size
            property_info.property_size = self._extract_size()

            # Extract reference number
            property_info.reference_number = self._extract_reference_number()

            # Extract listing ID from URL
            property_info.listing_id = self._extract_listing_id()

            # Extract description
            property_info.property_description = self._extract_description()

            # Extract owner information (if available)
            property_info.owners = self._extract_owners()

        except Exception as e:
            print(f"Error extracting from HTML: {e}")
            import traceback
            traceback.print_exc()

        return property_info
    
    def _extract_unit_number(self):
        """Extract unit number from HTML"""
        # Look for unit number in property details
        details = self.soup.find_all('div', class_=re.compile('property-detail', re.I))
        for detail in details:
            text = detail.get_text()
            if 'unit' in text.lower():
                unit_match = re.search(r'Unit[:\s]+([A-Z0-9-]+)', text, re.IGNORECASE)
                if unit_match:
                    return unit_match.group(1)

        # Try to extract from description
        desc = self.soup.find('div', attrs={'data-testid': 'description'})
        if desc:
            text = desc.get_text()
            unit_match = re.search(r'Unit[:\s]+([A-Z0-9-]+)', text, re.IGNORECASE)
            if unit_match:
                return unit_match.group(1)

        return None

    def _extract_building_name(self):
        """Extract building name from HTML"""
        # Try to find "Project Name" field
        project_elem = self.soup.find('div', attrs={'data-testid': 'Project Name'})
        if project_elem:
            return project_elem.get_text().strip()

        # Look for location information that might contain building name
        location_elem = self.soup.find('p', attrs={'data-testid': 'location-information'})
        if location_elem:
            # Location format: "Building Name, Area, City, Country"
            location_text = location_elem.get_text().strip()
            parts = [p.strip() for p in location_text.split(',')]
            if parts:
                return parts[0]  # First part is usually the building name

        return None

    def _extract_location(self):
        """Extract property location from HTML"""
        # Try to find location from data-testid
        location_elem = self.soup.find('p', attrs={'data-testid': 'location-information'})
        if location_elem:
            return location_elem.get_text().strip()

        return None

    def _extract_subtype(self):
        """Extract property subtype from HTML"""
        # Try to find "Type" field
        type_elem = self.soup.find('div', attrs={'data-testid': 'Type'})
        if type_elem:
            return type_elem.get_text().strip()

        # Fallback: look in title
        title = self.soup.find('h1', attrs={'data-testid': 'listing-title'})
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
        """Extract number of rooms/bedrooms from HTML"""
        # Try to find beds from data-testid
        beds_elem = self.soup.find('p', attrs={'data-testid': 'bed_space'})
        if beds_elem:
            text = beds_elem.get_text().strip()
            # Format: "2 beds"
            beds_match = re.search(r'(\d+)\s*bed', text, re.IGNORECASE)
            if beds_match:
                return f"{beds_match.group(1)} Beds"

        return None

    def _extract_size(self):
        """Extract property size from HTML"""
        # Try to find size from data-testid
        size_elem = self.soup.find('p', attrs={'data-testid': 'sqft'})
        if size_elem:
            text = size_elem.get_text().strip()
            # Format: "890 sqft"
            return text

        return None

    def _extract_price(self):
        """Extract price from HTML"""
        # Try to find price from data-testid
        price_elem = self.soup.find('div', attrs={'data-testid': 'listing-price'})
        if price_elem:
            # Find the price value
            price_text = price_elem.find('p', class_=re.compile('mui-style-1qcnehy'))
            if price_text:
                return price_text.get_text().strip()

        return None

    def _extract_description(self):
        """Extract description from HTML"""
        # Try to find description from data-testid
        desc_elem = self.soup.find('div', attrs={'data-testid': 'description'})
        if desc_elem:
            text = desc_elem.get_text()
            # Remove extra whitespace
            text = ' '.join(text.split())
            return text[:500] if len(text) > 500 else text

        return None

    def _extract_reference_number(self):
        """Extract reference number from HTML"""
        # Try to find reference/permit number in property details
        # Look for elements with text containing "Permit" or "Reference"
        all_text = self.soup.get_text()

        # Pattern for permit number
        permit_match = re.search(r'Permit\s*(?:Number|No\.?)[\s:]+([A-Z0-9-]+)', all_text, re.IGNORECASE)
        if permit_match:
            return permit_match.group(1)

        # Pattern for reference number
        ref_match = re.search(r'Reference\s*(?:Number|No\.?)[\s:]+([A-Z0-9-]+)', all_text, re.IGNORECASE)
        if ref_match:
            return ref_match.group(1)

        return None

    def _extract_listing_id(self):
        """Extract listing ID from URL"""
        # Dubizzle URL pattern: /properties/apartment-for-sale-1234567.html
        url_match = re.search(r'/([0-9]+)\.html', self.url)
        if url_match:
            return url_match.group(1)

        # Alternative pattern: /properties/listing-1234567/
        url_match = re.search(r'/listing-([0-9]+)', self.url)
        if url_match:
            return url_match.group(1)

        # Another pattern: just numbers at the end
        url_match = re.search(r'-([0-9]{6,})(?:\.html)?$', self.url)
        if url_match:
            return url_match.group(1)

        return None

    def _extract_phone_from_button(self):
        """Extract phone number by clicking the Call button"""
        if not self.driver:
            return None

        try:
            # Wait for page to be stable
            time.sleep(1)

            # Look for the Call button with data-testid="call-cta-button"
            call_buttons = self.driver.find_elements(By.CSS_SELECTOR, 'button[data-testid="call-cta-button"]')

            if call_buttons:
                # Find a clickable Call button
                call_button = None
                for btn in call_buttons:
                    try:
                        if btn.is_displayed() and btn.is_enabled():
                            call_button = btn
                            break
                    except:
                        continue

                if not call_button:
                    return None

                # Scroll to button to ensure it's in viewport
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", call_button)
                time.sleep(0.8)

                # Wait for button to be clickable
                try:
                    call_button = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[data-testid="call-cta-button"]'))
                    )
                except:
                    pass

                # Try multiple click methods
                try:
                    # Method 1: Regular click
                    call_button.click()
                except Exception as e1:
                    try:
                        # Method 2: JavaScript click
                        self.driver.execute_script("arguments[0].click();", call_button)
                    except Exception as e2:
                        print(f"Note: Could not click Call button (button may not be clickable)")
                        return None

                # Wait for dialog to appear
                try:
                    # Wait for dialog with role="dialog"
                    dialog = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'div[role="dialog"]'))
                    )

                    # Give it a moment to fully load
                    time.sleep(0.5)

                    # Try to find phone number with data-testid="phone-number"
                    phone_elems = dialog.find_elements(By.CSS_SELECTOR, 'h6[data-testid="phone-number"]')
                    if phone_elems:
                        phone = phone_elems[0].text.strip()

                        # Close dialog by clicking close button
                        try:
                            close_button = dialog.find_element(By.CSS_SELECTOR, 'button[data-testid="close-button"]')
                            close_button.click()
                            time.sleep(0.3)
                        except:
                            # If close button not found, try pressing ESC
                            from selenium.webdriver.common.keys import Keys
                            self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                            time.sleep(0.3)

                        if phone and len(phone) > 8:  # Basic validation
                            return phone

                    # Alternative: look for tel: link in dialog
                    phone_links = dialog.find_elements(By.CSS_SELECTOR, 'a[href^="tel:"]')
                    if phone_links:
                        phone_href = phone_links[0].get_attribute('href')
                        if phone_href and phone_href.startswith('tel:'):
                            phone = phone_href.replace('tel:', '').strip()

                            # Close dialog
                            try:
                                close_button = dialog.find_element(By.CSS_SELECTOR, 'button[data-testid="close-button"]')
                                close_button.click()
                                time.sleep(0.3)
                            except:
                                from selenium.webdriver.common.keys import Keys
                                self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                                time.sleep(0.3)

                            return phone

                except Exception as e:
                    print(f"Error waiting for dialog: {e}")

        except Exception as e:
            print(f"Note: Could not extract phone via Call button (button may not be clickable)")

        return None

    def _extract_phone_alternative(self):
        """Alternative method: Try to find phone in page source or via other means"""
        if not self.driver:
            return None

        try:
            # Method 1: Search for tel: links in page source
            page_source = self.driver.page_source
            tel_matches = re.findall(r'tel:([+\d\-]+)', page_source)
            if tel_matches:
                # Return the first phone number found
                phone = tel_matches[0].strip()
                if len(phone) > 8:  # Basic validation
                    return phone

            # Method 2: Look for phone patterns in the page
            # UAE phone pattern: +971XXXXXXXXX or similar
            phone_patterns = [
                r'\+971[-\s]?\d{2}[-\s]?\d{7}',  # +971-XX-XXXXXXX
                r'\+971\d{9}',  # +971XXXXXXXXX
                r'971\d{9}',  # 971XXXXXXXXX
            ]

            for pattern in phone_patterns:
                matches = re.findall(pattern, page_source)
                if matches:
                    return matches[0].strip()

        except Exception as e:
            print(f"Error in alternative phone extraction: {e}")

        return None

    def _extract_owners(self):
        """Extract property owner information from HTML"""
        owners = []

        # Try to find agent name from data-testid
        name_elem = self.soup.find('p', attrs={'data-testid': 'agent-name'})
        if name_elem:
            owner = PropertyOwner()
            owner.name = name_elem.get_text().strip()

            # Try to get phone by clicking the Call button
            owner.phone = self._extract_phone_from_button()

            # If no phone from button, try alternative extraction
            if not owner.phone:
                owner.phone = self._extract_phone_alternative()

            # If still no phone from button, try direct extraction
            if not owner.phone:
                # Try to extract phone number from data-testid="phone-number"
                phone_elem = self.soup.find('h6', attrs={'data-testid': 'phone-number'})
                if phone_elem:
                    owner.phone = phone_elem.get_text().strip()
                else:
                    # Alternative: Try to find phone in button or link
                    phone_link = self.soup.find('a', href=re.compile(r'tel:'))
                    if phone_link:
                        phone_href = phone_link.get('href', '')
                        if phone_href.startswith('tel:'):
                            owner.phone = phone_href.replace('tel:', '').strip()

            if owner.name:
                owners.append(owner)

        return owners

