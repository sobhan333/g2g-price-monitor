from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from bs4 import BeautifulSoup
import os
import re
import time
import requests # For sending Discord webhooks
import schedule # For scheduling the task

# --- CONFIGURATION ---
# IMPORTANT: Set the DISCORD_WEBHOOK_URL environment variable or replace the default below
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "YOUR_DISCORD_WEBHOOK_URL_HERE")

# G2G URL to scrape
G2G_URL = "https://www.g2g.com/categories/counter-strike-global-offensive-accounts/offer/group?fa=4cbb2c55%3A8ab58cc0%7C50af404e%3A25d9928f%7Cf0647e6c%3A896ecdac&sort=lowest_price"

# --- WebDriver Setup ---
# IMPORTANT: Ensure chromedriver.exe (or equivalent) is in your PATH
# or specify its full path here.
# service = Service(executable_path="/path/to/your/chromedriver") # Uncomment and set if not in PATH

# Configure Chrome options (run headless for background operation)
chrome_options = webdriver.ChromeOptions()
chrome_options.add_argument("--headless") # Run browser in the background (no visible window)
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--window-size=1920,1080") # Set a fixed window size for headless
chrome_options.add_argument("disable-infobars")
chrome_options.add_argument("--disable-extensions")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--log-level=3") # Suppress console logs from Chrome
chrome_options.add_argument(f"user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")


def send_discord_message(message):
    """Sends a message to the configured Discord webhook."""
    if not DISCORD_WEBHOOK_URL or DISCORD_WEBHOOK_URL == "YOUR_DISCORD_WEBHOOK_URL_HERE":
        print("Discord Webhook URL not configured. Skipping message.")
        return

    payload = {
        "content": message
    }
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload)
        response.raise_for_status() # Raise an exception for HTTP errors
        print(f"Discord message sent successfully: {message}")
    except requests.exceptions.RequestException as e:
        print(f"Failed to send Discord message: {e}")

def get_text_after_total_amount(url):
    """
    Fetches the given G2G URL using Selenium, scrapes all visible text,
    and attempts to find the text/number immediately after "Total amount".
    """
    driver = None
    try:
        # Initialize the WebDriver
        driver = webdriver.Chrome(options=chrome_options)

        print(f"Opening browser and navigating to: {url}")
        driver.get(url)

        # --- Initial longer sleep to allow all dynamic content/anti-bot scripts to load ---
        print("Waiting for initial page load and dynamic content (10 seconds)...")
        time.sleep(10) 

        # --- Wait for a general page element to indicate content is loaded ---
        try:
            wait = WebDriverWait(driver, 20)
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body"))) 
            print("Page body loaded.")
        except TimeoutException:
            print("Timeout: Body element not found, page might not have loaded correctly.")
            return None

        # Get the full page source after dynamic content has loaded
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')

        # Extract all visible text from the page
        all_text = soup.get_text(separator=' ', strip=True)
        # print("\n--- All Visible Text (for debugging) ---")
        # print(all_text)
        # print("----------------------------------------")

        # Search for "Total amount" and the value immediately following it
        match = re.search(r"Total amount\s*([$€£]?\s*\d[\d,\.]*\d|\d+)", all_text, re.IGNORECASE)

        if match:
            extracted_value = match.group(1).strip()
            print(f"Text found after 'Total amount': {extracted_value}")
            
            # Clean the extracted value to get just the float
            clean_value_str = re.sub(r'[^\d.]', '', extracted_value)
            try:
                final_value = float(clean_value_str)
                return final_value
            except ValueError:
                print(f"Could not convert '{clean_value_str}' to a number.")
                return None
        else:
            print("The phrase 'Total amount' was not found on the page, or no number followed it.")
            return None

    except TimeoutException:
        error_message = "Timeout: Price element not found within the specified time. Page might have changed or loaded too slowly."
        print(error_message)
        send_discord_message(f"G2G Scraper Error: {error_message}")
        return None
    except WebDriverException as e:
        error_message = f"WebDriver Error: {e}. Ensure ChromeDriver is installed and its version matches your Chrome browser and it's in PATH."
        print(error_message)
        send_discord_message(f"G2G Scraper Error: {error_message}")
        return None
    except Exception as e:
        error_message = f"An unexpected error occurred during scraping: {e}"
        print(error_message)
        send_discord_message(f"G2G Scraper Error: {error_message}")
        return None
    finally:
        if driver:
            driver.quit()

def job():
    """The main job to be scheduled."""
    print(f"\n--- Running G2G Price Check at {time.ctime()} ---")
    extracted_amount = get_text_after_total_amount(G2G_URL)

    if extracted_amount is not None:
        message = f"G2G Lowest Price: ${extracted_amount:.2f} for CS2 primier account, will check again in 15 minutes."
        print(message)
        send_discord_message(message)
    else:
        message = "G2G Scraper: Failed to retrieve the lowest price. Check logs for details. will retry in 15 minutes."
        print(message)
        send_discord_message(message)
    print("--- Job Finished ---")

# --- MAIN SCHEDULER ---
if __name__ == "__main__":
    # Install schedule library: pip install schedule
    # Install requests library: pip install requests

    print("G2G Price Scraper Scheduler Started.")
    print("This script will run the price check every hour.")
    print("Press Ctrl+C to stop the script.")

    # Schedule the job to run every hour
    schedule.every(15).minutes.do(job)

    # Run the job immediately once when the script starts
    job() 

    while True:
        schedule.run_pending()
        time.sleep(1) # Wait 1 second before checking pending jobs again
