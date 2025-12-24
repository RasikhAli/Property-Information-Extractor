"""
Bayut property extractor
"""

import re
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from src.models import PropertyInfo, PropertyOwner
from .base_extractor import BaseExtractor


class BayutExtractor(BaseExtractor):
    """Extractor for Bayut.com properties"""
    
    def extract_property_info(self) -> PropertyInfo:
        """Extract property information from Bayut"""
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

            # Extract property size
            property_info.property_size = self._extract_size()

            # Extract reference number
            property_info.reference_number = self._extract_reference_number()

            # Extract listing ID from URL
            property_info.listing_id = self._extract_listing_id()

            # Extract owner information (if available)
            property_info.owners = self._extract_owners()

        except Exception as e:
            print(f"Error extracting Bayut property info: {e}")

        return property_info
    
    def _extract_unit_number(self):
        """Extract unit number"""
        # Try to find unit number in breadcrumbs or title
        unit_elem = self.soup.find('span', {'aria-label': 'Unit No'})
        if unit_elem:
            return unit_elem.text.strip()
        
        # Try to extract from URL or page text
        text = self.soup.get_text()
        unit_match = re.search(r'Unit[:\s]+([A-Z0-9-]+)', text, re.IGNORECASE)
        if unit_match:
            return unit_match.group(1)
        
        return None
    
    def _extract_building_name(self):
        """Extract building name"""
        # Look for building name in property header (aria-label="Property header")
        property_header = self.soup.find('div', {'aria-label': 'Property header'})
        if property_header:
            # The text in property header is usually: "Building Name, Area, City"
            header_text = property_header.text.strip()
            # Extract first part before comma (building name)
            parts = header_text.split(',')
            if parts:
                return parts[0].strip()

        # Look for building name in breadcrumbs or property details
        breadcrumb = self.soup.find('nav', {'aria-label': 'breadcrumb'})
        if breadcrumb:
            links = breadcrumb.find_all('a')
            if len(links) > 2:
                return links[-2].text.strip()

        # Alternative: look in property title
        title = self.soup.find('h1')
        if title:
            title_text = title.text.strip()
            # Extract building name pattern
            building_match = re.search(r'in\s+([^,]+)', title_text)
            if building_match:
                return building_match.group(1).strip()

        return None
    

    def _extract_location(self):
        """Extract property location"""
        # Property header contains: "Building Name, Area, City"
        location_elem = self.soup.find('div', {'aria-label': 'Property header'})
        if location_elem:
            # Get the full text and return it as location
            return location_elem.text.strip()

        # Alternative: breadcrumb location
        breadcrumb = self.soup.find('nav', {'aria-label': 'breadcrumb'})
        if breadcrumb:
            links = breadcrumb.find_all('a')
            locations = [link.text.strip() for link in links[1:]]
            return ' > '.join(locations)

        return None
    
    def _extract_subtype(self):
        """Extract property subtype (apartment, villa, etc.)"""
        # Look for Type in Property Information section
        type_elem = self.soup.find('span', {'aria-label': 'Type'})
        if type_elem:
            return type_elem.text.strip()

        # Look in title or property type field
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

        return None
    
    def _extract_rooms(self):
        """Extract number of rooms/bedrooms"""
        # Look for bedroom count with aria-label="Beds"
        beds_elem = self.soup.find('span', {'aria-label': 'Beds'})
        if beds_elem:
            # Find the nested span with class _3458a9d4 or similar
            text_span = beds_elem.find('span', class_=re.compile('_[a-f0-9]{8}'))
            if text_span:
                # Extract just the number from "2 Beds"
                beds_text = text_span.text.strip()
                beds_match = re.search(r'(\d+)', beds_text)
                if beds_match:
                    return beds_match.group(1)
            return beds_elem.text.strip()

        # Alternative pattern
        text = self.soup.get_text()
        beds_match = re.search(r'(\d+)\s*(?:Bed|BR|Bedroom)', text, re.IGNORECASE)
        if beds_match:
            return beds_match.group(1)

        return None

    def _extract_size(self):
        """Extract property size"""
        # Look for area with aria-label="Area"
        area_elem = self.soup.find('span', {'aria-label': 'Area'})
        if area_elem:
            # Find the nested span with size text
            text_span = area_elem.find('span', class_=re.compile('_[a-f0-9]{8}'))
            if text_span:
                # Extract size like "1,342 sqft"
                return text_span.text.strip()
            return area_elem.text.strip()

        # Alternative pattern
        text = self.soup.get_text()
        size_match = re.search(r'([\d,]+)\s*(?:sqft|sq\.?\s*ft)', text, re.IGNORECASE)
        if size_match:
            return f"{size_match.group(1)} sqft"

        return None

    def _extract_reference_number(self):
        """Extract reference number"""
        # Look for reference number with aria-label="Reference"
        ref_elem = self.soup.find('span', {'aria-label': 'Reference'})
        if ref_elem:
            return ref_elem.text.strip()

        # Alternative: look in property details list
        details_list = self.soup.find('ul', {'aria-label': 'Property details'})
        if details_list:
            items = details_list.find_all('li')
            for item in items:
                label = item.find('span', class_='bbfa5352')
                if label and 'reference' in label.text.lower():
                    value = item.find('span', class_='_249434d2')
                    if value:
                        # Extract just the reference number, removing "Bayut - " prefix
                        ref_text = value.text.strip()
                        ref_match = re.search(r'Bayut\s*-\s*(.+)', ref_text)
                        if ref_match:
                            return ref_match.group(1).strip()
                        return ref_text

        return None

    def _extract_listing_id(self):
        """Extract listing ID from URL"""
        # Extract from URL pattern like /property/details-13790573.html
        url_match = re.search(r'/details-(\d+)', self.url)
        if url_match:
            return url_match.group(1)

        # Alternative pattern
        url_match = re.search(r'/(\d+)\.html', self.url)
        if url_match:
            return url_match.group(1)

        return None

    def _extract_phone_from_dialog(self):
        """Extract phone number by clicking the Call button and reading from dialog"""
        if not self.driver:
            return None

        try:
            # Wait for page to be fully loaded
            time.sleep(1)

            # Look for the Call button with aria-label="Call"
            call_buttons = self.driver.find_elements(By.CSS_SELECTOR, 'button[aria-label="Call"]')

            if not call_buttons:
                # Try alternative selector for call button
                call_buttons = self.driver.find_elements(By.XPATH, '//button[contains(., "Call")]')

            if call_buttons:
                # Find a clickable Call button (not disabled or hidden)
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
                        EC.element_to_be_clickable((By.CSS_SELECTOR, 'button[aria-label="Call"]'))
                    )
                except:
                    # If wait fails, try with the button we already found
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
                        print(f"Could not click Call button: {e1}, {e2}")
                        return None

                # Wait for dialog to appear
                try:
                    # Wait for dialog with aria-label="Dialog"
                    dialog = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'div[aria-label="Dialog"]'))
                    )

                    # Give it a moment to fully load
                    time.sleep(0.5)

                    # Try to find phone link in dialog
                    phone_links = dialog.find_elements(By.CSS_SELECTOR, 'a[aria-label="Listing phone number"]')
                    if phone_links:
                        phone_href = phone_links[0].get_attribute('href')
                        if phone_href and phone_href.startswith('tel:'):
                            phone = phone_href.replace('tel:', '').strip()

                            # Close dialog by clicking close button or pressing ESC
                            try:
                                close_button = dialog.find_element(By.CSS_SELECTOR, 'button[aria-label="Close button"]')
                                close_button.click()
                                time.sleep(0.3)
                            except:
                                # If close button not found, try pressing ESC
                                from selenium.webdriver.common.keys import Keys
                                self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                                time.sleep(0.3)

                            return phone

                    # Alternative: try to find phone in span with dir="ltr"
                    phone_spans = dialog.find_elements(By.CSS_SELECTOR, 'span[dir="ltr"]')
                    for span in phone_spans:
                        text = span.text.strip()
                        # Check if it looks like a phone number
                        if text and (text.startswith('+') or text.startswith('0')) and len(text) > 8:
                            # Close dialog
                            try:
                                close_button = dialog.find_element(By.CSS_SELECTOR, 'button[aria-label="Close button"]')
                                close_button.click()
                                time.sleep(0.3)
                            except:
                                from selenium.webdriver.common.keys import Keys
                                self.driver.find_element(By.TAG_NAME, 'body').send_keys(Keys.ESCAPE)
                                time.sleep(0.3)

                            return text

                except Exception as e:
                    print(f"Error waiting for dialog: {e}")

        except Exception as e:
            # Don't print full stack trace, just a simple message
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
            # UAE phone pattern: +971-XX-XXXXXXX or similar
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
        """Extract property owner information"""
        owners = []

        # Look for agent name in <a> tag with aria-label="Agent name"
        name_elem = self.soup.find('a', {'aria-label': 'Agent name'})
        if name_elem:
            owner = PropertyOwner()
            # Extract name from h2 tag inside the link
            h2_elem = name_elem.find('h2')
            if h2_elem:
                owner.name = h2_elem.text.strip()
            else:
                owner.name = name_elem.text.strip()

            # Try to get phone number by clicking the Call button
            owner.phone = self._extract_phone_from_dialog()

            # If no phone found from dialog, try alternative extraction
            if not owner.phone:
                owner.phone = self._extract_phone_alternative()

            # If still no phone found, try direct extraction from HTML
            if not owner.phone:
                # Look for phone number with aria-label="Listing phone number"
                phone_elem = self.soup.find('a', {'aria-label': 'Listing phone number'})
                if phone_elem:
                    # Extract phone from href (tel:+971-56-9851155)
                    phone_href = phone_elem.get('href', '')
                    if phone_href.startswith('tel:'):
                        owner.phone = phone_href.replace('tel:', '').strip()
                    else:
                        # Try to get from text content
                        phone_span = phone_elem.find('span', attrs={'dir': 'ltr'})
                        if phone_span:
                            owner.phone = phone_span.text.strip()

            if owner.name or owner.phone:
                owners.append(owner)
        else:
            # Fallback: Look for agent/owner information using old method
            agent_section = self.soup.find('div', class_=re.compile('agent', re.I))
            if agent_section:
                owner = PropertyOwner()

                # Extract name
                name_elem = agent_section.find('div', class_=re.compile('name', re.I))
                if name_elem:
                    owner.name = name_elem.text.strip()

                # Extract phone
                phone_elem = agent_section.find('a', href=re.compile('tel:'))
                if phone_elem:
                    owner.phone = phone_elem.get('href', '').replace('tel:', '').strip()

                if owner.name or owner.phone:
                    owners.append(owner)

        return owners

