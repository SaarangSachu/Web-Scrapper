import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import threading
import logging
import time
import queue

# Import backend logic
import database
import scraper
import main  # We'll use main.check_prices, main.SCHEDULER_RUNNING, etc.
import config

# Setup CustomTkinter appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class TextHandler(logging.Handler):
    """Custom logging handler that sends messages to a text widget."""
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        msg = self.format(record)
        def append():
            self.text_widget.configure(state='normal')
            self.text_widget.insert(tk.END, msg + '\n')
            self.text_widget.configure(state='disabled')
            self.text_widget.see(tk.END)
        # Schedule the update on the main thread
        self.text_widget.after(0, append)

class PricePatrolApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PricePatrol - Price Tracker")
        self.geometry("900x700")

        # Configure grid layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="PricePatrol", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.add_btn = ctk.CTkButton(self.sidebar_frame, text="Add Product", command=self.add_product_dialog)
        self.add_btn.grid(row=1, column=0, padx=20, pady=10)

        self.check_btn = ctk.CTkButton(self.sidebar_frame, text="Check Prices Now", command=self.run_check_prices)
        self.check_btn.grid(row=2, column=0, padx=20, pady=10)

        self.scheduler_btn = ctk.CTkButton(self.sidebar_frame, text="Start Scheduler", command=self.toggle_scheduler)
        self.scheduler_btn.grid(row=3, column=0, padx=20, pady=10)
        
        self.email_btn = ctk.CTkButton(self.sidebar_frame, text="Configure Email", command=self.config_email_dialog)
        self.email_btn.grid(row=5, column=0, padx=20, pady=(10, 10))

        self.telegram_btn = ctk.CTkButton(self.sidebar_frame, text="Configure Telegram", fg_color="#34A853", hover_color="#2D8E46", command=self.config_telegram_dialog)
        self.telegram_btn.grid(row=6, column=0, padx=20, pady=(0, 20))


        # --- Main Area ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=10)
        self.main_frame.grid(row=0, column=1, padx=(20, 20), pady=(20, 0), sticky="nsew")
        
        # Product List (Scrollable)
        self.scrollable_frame = ctk.CTkScrollableFrame(self.main_frame, label_text="Tracked Products")
        self.scrollable_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # --- Logger Area ---
        self.log_frame = ctk.CTkFrame(self, height=150, corner_radius=10)
        self.log_frame.grid(row=1, column=1, padx=(20, 20), pady=(20, 20), sticky="ew")
        
        self.log_label = ctk.CTkLabel(self.log_frame, text="Logs", font=ctk.CTkFont(size=12, weight="bold"))
        self.log_label.pack(anchor="w", padx=10, pady=5)

        self.log_text = ctk.CTkTextbox(self.log_frame, height=120)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_text.configure(state='disabled')

        # Setup Logging redirection
        self.setup_logging()

        # Initial Load
        database.init_db()
        main.load_config()
        self.refresh_product_list()
        
        # Scheduler Status Check loop
        self.after(1000, self.update_scheduler_status)

    def setup_logging(self):
        # Add handler to existing logger
        logger = logging.getLogger()
        handler = TextHandler(self.log_text)
        formatter = logging.Formatter('%(asctime)s - %(message)s', datefmt='%H:%M:%S')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        # Ensure level is info
        logger.setLevel(logging.INFO)

    def refresh_product_list(self):
        # Clear existing
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        products = database.get_all_products()
        
        if not products:
            lbl = ctk.CTkLabel(self.scrollable_frame, text="No products tracked yet.")
            lbl.pack(pady=20)
            return

        # Headers
        # (Using a grid inside user frame is tricky with ScrollableFrame pack, let's just make rows)
        
        for p in products:
            pid, url, title, target = p
            
            # Card Frame
            card = ctk.CTkFrame(self.scrollable_frame)
            card.pack(fill="x", pady=5)
            
            # Info
            display_title = title if title else url
            if len(display_title) > 60: display_title = display_title[:57] + "..."
            
            info_label = ctk.CTkLabel(card, text=f"{display_title}\nTarget: ₹{target}", anchor="w", justify="left")
            info_label.pack(side="left", padx=10, pady=10)
            
            # Actions
            del_btn = ctk.CTkButton(card, text="Delete", width=60, fg_color="red", hover_color="darkred",
                                    command=lambda i=pid: self.delete_product(i))
            del_btn.pack(side="right", padx=10)
            
            # Open Link
            link_btn = ctk.CTkButton(card, text="Open", width=60, 
                                     command=lambda u=url: self.open_link(u))
            link_btn.pack(side="right", padx=5)

    def open_link(self, url):
        import webbrowser
        webbrowser.open(url)

    def delete_product(self, pid):
        if messagebox.askyesno("Delete", "Are you sure you want to delete this product?"):
            database.delete_product(pid)
            logging.info(f"Deleted product ID: {pid}")
            self.refresh_product_list()

    def add_product_dialog(self):
        dialog = ctk.CTkInputDialog(text="Enter Product URL:", title="Add Product")
        url = dialog.get_input()
        if not url: return
        
        dialog_price = ctk.CTkInputDialog(text="Enter Target Price:", title="Target Price")
        price_str = dialog_price.get_input()
        if not price_str: return
        
        try:
            target = float(price_str)
            database.add_product(url, target)
            logging.info(f"Added product: {url}")
            self.refresh_product_list()
        except ValueError:
            messagebox.showerror("Error", "Invalid price format.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def run_check_prices(self):
        # Run in thread to not freeze GUI
        t = threading.Thread(target=self._check_prices_thread)
        t.start()
        
    def _check_prices_thread(self):
        # Disable button?
        logging.info("Starting manual price check...")
        main.check_prices()
        logging.info("Price check complete.")
        # Schedule refresh of list on main thread
        self.after(0, self.refresh_product_list)

    def toggle_scheduler(self):
        if main.SCHEDULER_RUNNING:
            main.stop_scheduler()
            self.scheduler_btn.configure(text="Start Scheduler", fg_color=["#3B8ED0", "#1F6AA5"]) # Default blue
        else:
            # Ask for interval? Default 12 for now
            main.start_scheduler_thread(12)
            self.scheduler_btn.configure(text="Stop Scheduler", fg_color="green", hover_color="darkgreen")

    def update_scheduler_status(self):
        if main.SCHEDULER_RUNNING:
             self.scheduler_btn.configure(text="Stop Scheduler", fg_color="green")
        else:
             self.scheduler_btn.configure(text="Start Scheduler", fg_color=["#3B8ED0", "#1F6AA5"])
        self.after(2000, self.update_scheduler_status)

    def config_email_dialog(self):
        # Simple dialogs for now
        email = ctk.CTkInputDialog(text="Enter Sender Email (Gmail):", title="Config Email").get_input()
        if not email: return
        pwd = ctk.CTkInputDialog(text="Enter App Password:", title="App Password").get_input()
        if not pwd: return
        recipient = ctk.CTkInputDialog(text="Enter Recipient Email:", title="Recipient").get_input()
        if not recipient: return
        
        main.EMAIL_CONFIG['sender_email'] = email
        main.EMAIL_CONFIG['sender_password'] = pwd
        main.EMAIL_CONFIG['recipient_email'] = recipient
        main.save_config()
        logging.info("Email configuration saved.")

    def config_telegram_dialog(self):
        token = ctk.CTkInputDialog(text="Enter Bot Token:", title="Telegram Token").get_input()
        if not token: return
        chat_id = ctk.CTkInputDialog(text="Enter Chat ID:", title="Chat ID").get_input()
        if not chat_id: return
        
        main.EMAIL_CONFIG['telegram_token'] = token
        main.EMAIL_CONFIG['telegram_chat_id'] = chat_id
        main.save_config()
        logging.info("Telegram configuration saved.")

if __name__ == "__main__":
    app = PricePatrolApp()
    app.mainloop()
