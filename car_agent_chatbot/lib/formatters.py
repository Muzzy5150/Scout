"""
Message formatting utilities for WhatsApp
"""

import logging

logger = logging.getLogger(__name__)


class MessageFormatter:
    """Format various types of messages for WhatsApp"""
    
    @staticmethod
    def format_car_appointment(record):
        """
        Format car appointment details into an engaging WhatsApp message
        
        Args:
            record: MongoDB document with car and appointment details
            
        Returns:
            str: Formatted message text
        """
        try:
            # Extract relevant fields
            make = record.get('make', 'Unknown')
            model = record.get('model_name', 'Unknown')
            year = record.get('model_year', 'N/A')
            price = record.get('price', 'N/A')
            vin = record.get('vin', 'N/A')
            title = record.get('title', '')
            state = record.get('State', '')
            time_of_meeting = record.get('time_of_meeting', '')
            
            # Format the message
            message = f"🚗 *Check this car out!* 🚗\n\n"
            
            if title:
                message += f"*{title}*\n\n"
            
            message += f"📋 *Details:*\n"
            message += f"• Make: {make}\n"
            message += f"• Model: {model}\n"
            message += f"• Year: {year}\n"
            message += f"• Price: {price}\n"
            
            if vin and vin != 'N/A':
                message += f"• VIN: {vin}\n"
            
            if state:
                message += f"• Location: {state}\n"
            
            if time_of_meeting:
                message += f"\n⏰ *Appointment Time:*\n{time_of_meeting}\n"
            
            message += f"\nDon't miss out on this opportunity! 🚀"
            logger.info(f"Formatted appointment message for {make} {model}")
            return message
            
        except Exception as e:
            logger.error(f"Error formatting appointment message: {str(e)}")
            return "Check out this car appointment!"
    
    @staticmethod
    def format_search_results(results_data):
        """
        Format scraper results into a beautiful WhatsApp message
        
        Args:
            results_data: Response from scraper endpoint with 'count' and 'results'
            
        Returns:
            str: Formatted message
        """
        try:
            count = results_data.get('count', 0)
            results = results_data.get('results', [])
            
            if count == 0:
                return "🔍 *No cars found matching your search criteria.*\n\nTry adjusting your filters and search again!"
            
            message = f"🚗 *Found {count} car{'s' if count != 1 else ''}!* 🚗\n\n"
            
            for idx, car in enumerate(results[:10], 1):  # Limit to 10 for WhatsApp
                message += f"*{idx}. {car.get('title', 'Unknown Car')}*\n"
                
                # Price
                price = car.get('price', 'N/A')
                if price:
                    message += f"💰 Price: {price}\n"
                
                # Odometer
                odometer = car.get('odometer', '')
                if odometer:
                    message += f"🛣️ Miles: {odometer}\n"
                
                # VIN
                vin = car.get('vin', '')
                if vin:
                    message += f"🔢 VIN: {vin}\n"
                
                # Region
                region = car.get('_region_base', '')
                if region:
                    region_name = 'LA' if 'losangeles' in region else 'SF' if 'sfbay' in region else 'Sacramento' if 'sacramento' in region else 'Unknown'
                    message += f"📍 Location: {region_name}\n"
                
                # URL
                url = car.get('url', '')
                if url:
                    message += f"🔗 Link: {url}\n"
                
                message += "\n"
            
            if count > 10:
                message += f"_...and {count - 10} more results_\n\n"
            
            message += "✨ *Happy car hunting!* ✨"
            
            return message
            
        except Exception as e:
            logger.error(f"Error formatting search results: {str(e)}")
            return "✅ Search completed! Found some cars but couldn't format the results properly."

    # ========================= START: SSE SINGLE LISTING FORMATTER =========================
    @staticmethod
    def format_single_listing(car, listing_number, region=None):
        """
        Format a single car listing for SSE streaming (sent immediately as found).
        
        Args:
            car: Single car listing dictionary
            listing_number: Sequential number of this listing
            region: Region name (e.g., "Los Angeles", "San Francisco")
            
        Returns:
            str: Formatted message for a single listing
        """
        try:
            logger.info(f"[FORMATTER-SSE] Formatting listing #{listing_number}")
            
            title = car.get('title', 'Unknown item')
            make = car.get('make', '')
            model = car.get('model_name', '')
            year = car.get('model_year', '')
            
            # Vehicles retain structured make/model/year; all other items use title.
            if make and model:
                car_desc = f"{year} {make} {model}" if year else f"{make} {model}"
            else:
                car_desc = title
            
            # ===== FANCY HEADER =====
            message = f"╔═══════════════════════════════════════╗\n"
            message += f"║  🎯 *MARKETPLACE LISTING #{listing_number}*\n"
            message += f"╚═══════════════════════════════════════╝\n\n"
            
            # ===== CAR TITLE WITH ICON =====
            message += f"📦 *{car_desc}*\n"
            message += f"{'─' * 45}\n\n"
            
            # ===== PRICE WITH HIGHLIGHT =====
            price = car.get('price', 'N/A')
            if price and price != 'N/A':
                message += f"💵 *PRICE:* `{price}`\n\n"
            
            # ===== KEY DETAILS SECTION =====
            message += f"📊 *KEY DETAILS:*\n"

            category = car.get('category')
            source = car.get('source')
            condition = car.get('condition')
            if category:
                message += f"   🗂️  Category: *{category}*\n"
            if source:
                message += f"   🛍️  Source: *{source.title()}*\n"
            if condition:
                message += f"   ✨  Condition: *{condition}*\n"
            
            # Odometer
            odometer = car.get('odometer_miles') or car.get('odometer', '')
            if odometer:
                if isinstance(odometer, int):
                    message += f"   🛣️  Mileage: *{odometer:,}* miles\n"
                else:
                    message += f"   🛣️  Mileage: *{odometer}*\n"
            
            # VIN
            vin = car.get('vin', '')
            if vin:
                message += f"   🔢  VIN: `{vin}`\n"
            
            # Location
            if region:
                message += f"   📍  Location: *{region}*\n"
            elif car.get('State'):
                message += f"   📍  Location: *{car.get('State')}*\n"
            
            message += f"\n"
            
            # ===== CONTACT SECTION =====
            contact_info = car.get('contact_info', {})
            if isinstance(contact_info, dict):
                phone = contact_info.get('phone', '')
                email = contact_info.get('email', '')
                
                if phone or email:
                    message += f"📞 *CONTACT INFO:*\n"
                    if phone:
                        message += f"   ☎️  Phone: *{phone}*\n"
                    if email:
                        message += f"   ✉️  Email: {email}\n"
                    message += f"\n"
            
            # ===== LINK SECTION =====
            url = car.get('source_url') or car.get('url', '')
            if url:
                message += f"🔗 *VIEW FULL LISTING:*\n"
                message += f"   {url}\n"
            
            # ===== FOOTER =====
            message += f"\n{'─' * 45}\n"
            message += f"💡 *Type {listing_number} to select this item*\n"
            
            logger.info(f"[FORMATTER-SSE] Successfully formatted listing #{listing_number}")
            return message
            
        except Exception as e:
            logger.error(f"[FORMATTER-SSE] Error formatting single listing: {str(e)}")
            return f"📦 *Listing #{listing_number}*\n\nFound an item but couldn't format its details."
    # ========================= END: SSE SINGLE LISTING FORMATTER =========================
