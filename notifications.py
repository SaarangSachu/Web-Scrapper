import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
import requests
import os

# Configuration for Email (Environment variables are best, but for this standalone CLI I'll ask user for input or use placeholders)
# For the purpose of this script, we'll try to load from env or use defaults which user clearly needs to change.

def get_smtp_server(sender_email):
    if "outlook.com" in sender_email or "hotmail.com" in sender_email or "live.com" in sender_email:
        return "smtp.office365.com"
    return "smtp.gmail.com"

SMTP_PORT = 587

def send_price_alert(product_name, new_price, url, recipient_email, sender_email, sender_password):
    """Sends an email alert when price drops."""
    if not sender_email or not sender_password:
        logging.warning("Email credentials not set. Skipping notification.")
        return

    smtp_server = get_smtp_server(sender_email)


    subject = f"Price Drop Alert! {product_name} is now {new_price}"
    
    body = f"""
    <html>
      <body>
        <h2>Price Drop Alert!</h2>
        <p>The price for <strong>{product_name}</strong> has dropped!</p>
        <p>Current Price: <span style="color:green; font-weight:bold;">{new_price}</span></p>
        <p><a href="{url}">Click here to buy now</a></p>
      </body>
    </html>
    """

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = recipient_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'html'))

    try:
        server = smtplib.SMTP(smtp_server, SMTP_PORT)
        server.starttls()
        server.login(sender_email, sender_password)
        text = msg.as_string()
        server.sendmail(sender_email, recipient_email, text)
        server.quit()
        logging.info(f"Email sent to {recipient_email} for {product_name}")
    except Exception as e:
        logging.error(f"Failed to send email: {e}")

def send_telegram_alert(message, bot_token, chat_id):
    """
    Sends a message to a specific Telegram chat via the Bot API.
    """
    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    payload = {
        'chat_id': chat_id,
        'text': message,
        'parse_mode': 'Markdown'
    }

    try:
        response = requests.post(api_url, json=payload)
        response.raise_for_status() 
        logging.info("Telegram notification sent successfully!")
    except requests.exceptions.RequestException as e:
        logging.error(f"Failed to send Telegram alert: {e}")
