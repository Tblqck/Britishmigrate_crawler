import pandas as pd
import time
from scraper import scrape_govuk_page
from cleaner import remove_common_phrases_and_structure
from saver import save_to_csv
from clean_csv_duplicates import clean_exact_duplicates

# === CONFIG ===
CSV_PATH = r"C:\Users\kate\Documents\packing---Tblack\Migrate-AI\govuk_nigeria_sections.csv"
WAIT_BETWEEN_REQUESTS = 1  # seconds
TEST_URL = "https://www.gov.uk/world/nigeria"  # single page to test

def load_existing_links(csv_path):
    """Load existing Article_Link entries from CSV to avoid duplicates."""
    try:
        try:
            df = pd.read_csv(csv_path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            print("⚠️ UTF-8 decode failed, retrying with latin1 (Windows-1252)...")
            df = pd.read_csv(csv_path, encoding="latin1")

        if "Article_Link" not in df.columns:
            print("⚠️ CSV missing 'Article_Link' column. Returning empty set.")
            return set()

        return set(df["Article_Link"].dropna().unique())

    except FileNotFoundError:
        print(f"⚠️ CSV not found at {csv_path}. Starting fresh.")
        return set()

    except Exception as e:
        print(f"⚠️ Failed to load CSV: {e}")
        return set()

def single_page_test(url, csv_path):
    """Scrape, clean, save, and deduplicate a single page."""
    visited_links = set()
    all_links_to_process = {url} - visited_links

    for link in all_links_to_process:
        try:
            # Scrape
            print(f"\n🌐 Scraping: {link}")
            scraped_content = scrape_govuk_page(link)

            # Clean
            df, _ = remove_common_phrases_and_structure(scraped_content, page_url=link)

            # Save
            save_to_csv(df, csv_path)

            # Deduplicate
            clean_exact_duplicates(csv_path, csv_path)
            print("🧹 Cleaned duplicate rows.")

            visited_links.add(link)
            time.sleep(WAIT_BETWEEN_REQUESTS)

        except Exception as e:
            print(f"❌ Error processing {link}: {e}")

    print("\n✅ Single-page test completed.")

# === Run ===
if __name__ == "__main__":
    single_page_test(TEST_URL, CSV_PATH)
