import notifications
import getpass
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

def test_email_config():
    print("--- Test Email Configuration ---")
    sender_email = input("Sender Email (Gmail): ")
    sender_password = getpass.getpass("App Password: ")
    recipient_email = input("Recipient Email: ")
    
    print("\nSending test email...")
    
    # We'll rely on the logging inside notifications.py to see if it worked or failed
    try:
        notifications.send_price_alert(
            product_name="TEST PRODUCT", 
            new_price=123.45, 
            url="http://example.com", 
            recipient_email=recipient_email, 
            sender_email=sender_email, 
            sender_password=sender_password
        )
        print("\nIf no error appeared above, the email was sent successfully!")
        print("Check your inbox (and spam folder) for a 'Price Drop Alert'.")
    except Exception as e:
        print(f"\nFailed: {e}")

if __name__ == "__main__":
    test_email_config()
