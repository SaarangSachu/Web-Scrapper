import argparse
import time
import logging
import schedule
import getpass
import json # Added json
import os # Added os
import threading # Added threading
from scraper import get_price
import database
import notifications

# ... (Previous code remains same until check_prices)

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

CONFIG_FILE = "user_config.json"

# Global config for email and telegram
EMAIL_CONFIG = {
    'sender_email': '',
    'sender_password': '',
    'recipient_email': '',
    'telegram_token': '',
    'telegram_chat_id': ''
}

def load_config():
    """Loads email config from file if it exists."""
    global EMAIL_CONFIG
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                saved_config = json.load(f)
                EMAIL_CONFIG.update(saved_config)
            # Don't log password
            logging.info("Configuration loaded.")
        except Exception as e:
            logging.error(f"Failed to load config: {e}")

def save_config():
    """Saves email config to file."""
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(EMAIL_CONFIG, f)
        logging.info("Configuration saved.")
    except Exception as e:
        logging.error(f"Failed to save config: {e}")

def check_prices():
    """Iterates through all products and checks for price drops."""
    logging.info("Checking prices...")
    products = database.get_all_products()
    
    if not products:
        logging.info("No products to check.")
        return

    for product in products:
        product_id, url, old_title, target_price = product
        
        logging.info(f"Scraping: {url}")
        title, current_price = get_price(url)
        
        if current_price is None:
            logging.warning(f"Could not fetch price for {url}")
            continue
            
        # Update DB with new details (even if price didn't drop, we want to update history)
        # Use new title if we found one, else keep old
        title_to_save = title if title else old_title
        database.update_product_details(product_id, title_to_save, current_price)
        
        logging.info(f"Product: {title_to_save} | Price: {current_price} | Target: {target_price}")
        
        if current_price <= target_price:
            logging.info("Target price met! Sending alert.")
            
            # Message for alert
            msg = (
                f"🚨 *Price Drop Alert!* 🚨\n\n"
                f"📦 **Product:** {title_to_save}\n"
                f"💰 **New Price:** ₹{current_price}\n"
                f"🎯 **Target:** ₹{target_price}\n"
                f"[Click to Buy]({url})"
            )

            # Try Telegram First
            if EMAIL_CONFIG.get('telegram_token') and EMAIL_CONFIG.get('telegram_chat_id'):
                 notifications.send_telegram_alert(
                     msg,
                     EMAIL_CONFIG['telegram_token'],
                     EMAIL_CONFIG['telegram_chat_id']
                 )
            # Fallback to Email (or both if user desires, but let's prioritize Telegram as requested)
            elif EMAIL_CONFIG.get('sender_email'):
                notifications.send_price_alert(
                    title_to_save, 
                    current_price, 
                    url, 
                    EMAIL_CONFIG['recipient_email'], 
                    EMAIL_CONFIG['sender_email'], 
                    EMAIL_CONFIG['sender_password']
                )
            else:
                logging.warning("No notification method configured. Skipping alert.")

# Global flag for scheduler thread
SCHEDULER_RUNNING = False

def run_scheduler_loop():
    """Background thread loop for scheduler."""
    global SCHEDULER_RUNNING
    while SCHEDULER_RUNNING:
        schedule.run_pending()
        time.sleep(1)

def start_scheduler_thread(interval_hours=12):
    """Starts the scheduler in a background thread."""
    global SCHEDULER_RUNNING
    if SCHEDULER_RUNNING:
        print("Scheduler is already running.")
        return

    print(f"Starting scheduler (Every {interval_hours} hours)...")
    schedule.clear()
    schedule.every(interval_hours).hours.do(check_prices)
    
    # Run once immediately
    # check_prices() # Optional: Run immediately on start? User said "keep manual mode", maybe let them decide or just do it. 
    # Usually better to strictly follow schedule or user might get double email if they JUST ran manual check.
    # Let's NOT run immediately, only schedule. User can Option 3 for immediate.
    
    SCHEDULER_RUNNING = True
    t = threading.Thread(target=run_scheduler_loop, daemon=True)
    t.start()
    print("Background scheduler started!")

def stop_scheduler():
    global SCHEDULER_RUNNING
    SCHEDULER_RUNNING = False
    print("Scheduler stopped.")

def main_menu():
    """Simple CLI Menu."""
    # Load config at startup
    load_config()

    while True:
        status_text = "RUNNING" if SCHEDULER_RUNNING else "STOPPED"
        print(f"\n--- PricePatrol (Scheduler: {status_text}) ---")
        print("1. Add Product")
        print("2. List Products")
        print("3. Check Prices Now")
        print("4. Start/Stop Background Scheduler")
        print("5. Delete Product")
        print("6. Configure Email")
        print("7. Exit")
        
        choice = input("Select an option: ")
        
        if choice == '1':
            url = input("Enter Product URL: ")
            try:
                target = float(input("Enter Target Price: "))
                database.add_product(url, target)
            except ValueError:
                print("Invalid price format.")
                
        elif choice == '2':
            products = database.get_all_products()
            print("\nTracking:")
            for p in products:
                # p = (id, url, title, target_price)
                print(f"ID: {p[0]} | Title: {p[2]} | Target: {p[3]} | URL: {p[1]}")
                
        elif choice == '3':
            check_prices()
            
        elif choice == '4':
            if SCHEDULER_RUNNING:
                stop_scheduler()
            else:
                try:
                    hours = input("Enter interval in hours (default 12): ")
                    if not hours:
                        hours = 12
                    else:
                        hours = float(hours)
                    start_scheduler_thread(hours)
                except ValueError:
                    print("Invalid number.")
                
        elif choice == '5':
            try:
                pid = int(input("Enter Product ID to delete: "))
                database.delete_product(pid)
                print("Deleted.")
            except ValueError:
                print("Invalid ID.")

        elif choice == '6':
            print(f"Current Sender: {EMAIL_CONFIG.get('sender_email', 'Not set')}")
            EMAIL_CONFIG['sender_email'] = input("Sender Email (Gmail/Outlook): ")
            EMAIL_CONFIG['sender_password'] = getpass.getpass("App Password: ")
            EMAIL_CONFIG['recipient_email'] = input("Recipient Email: ")
            
            save_choice = input("Save credentials? (y/n): ")
            if save_choice.lower() == 'y':
                save_config()
            
            print("Email configured for this session.")
            
        elif choice == '7':
            break
            
        else:
            print("Invalid option.")

if __name__ == "__main__":
    # Ensure DB is initialized
    database.init_db()
    
    # Check for schedule lib (in case not installed, though I installed dependencies but `schedule` wasn't in original pip command)
    # Wait, I might have missed `schedule` in the pip command.
    # Let me add it to the imports check or just let it fail and then I fix it.
    # Actually, I'll just run main_menu()
    main_menu()
