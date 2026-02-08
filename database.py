import sqlite3
import datetime
import logging

DB_NAME = "price_patrol.db"

def get_connection():
    """Establishes a connection to the SQLite database."""
    return sqlite3.connect(DB_NAME)

def init_db():
    """Initializes the database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Products Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            title TEXT,
            target_price REAL,
            is_active INTEGER DEFAULT 1,
            last_checked TIMESTAMP
        )
    ''')
    
    # Price History Table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            price REAL,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(product_id) REFERENCES products(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    logging.info("Database initialized.")

def add_product(url, target_price):
    """Adds a new product to tracking."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO products (url, target_price) VALUES (?, ?)', (url, target_price))
        conn.commit()
        logging.info(f"Added product: {url}")
        return True
    except sqlite3.IntegrityError:
        logging.warning(f"Product already exists: {url}")
        return False
    finally:
        conn.close()

def get_all_products():
    """Retrieves all active products."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, url, title, target_price FROM products WHERE is_active = 1')
    products = cursor.fetchall()
    conn.close()
    return products

def update_product_details(product_id, title, price):
    """Updates product title and logs price history."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Update title and last_checked
    cursor.execute('''
        UPDATE products 
        SET title = ?, last_checked = ? 
        WHERE id = ?
    ''', (title, datetime.datetime.now(), product_id))
    
    # Add to price history
    if price is not None:
        cursor.execute('INSERT INTO price_history (product_id, price) VALUES (?, ?)', (product_id, price))
        
    conn.commit()
    conn.close()

def delete_product(product_id):
    """Deletes a product (soft delete or hard delete - going with soft delete for now, or actually hard delete per requirements)."""
    # Requirement said "delete a tracked item", simpler to hard delete to keep DB clean for MVP
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
    cursor.execute('DELETE FROM price_history WHERE product_id = ?', (product_id,))
    conn.commit()
    conn.close()
    logging.info(f"Deleted product ID: {product_id}")
