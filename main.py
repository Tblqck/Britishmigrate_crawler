import pandas as pd
import time
import os
from scraper import scrape_govuk_page
from cleaner import remove_common_phrases_and_structure
from saver import save_to_csv
from clean_csv_duplicates import clean_exact_duplicates

# === CONFIG ===
CSV_PATH = r"C:\Users\kate\Documents\packing---Tblack\Migrate-AI\govuk_nigeria_sections.csv"
WAIT_BETWEEN_REQUESTS = 1  # in seconds
MAX_DEPTH = 3  # how many total waves of scraping to allow (avoid infinite loops)


def load_existing_links(csv_path):
    import os
    try:
        abs_path = os.path.abspath(csv_path)
        print(f"📂 Attempting to read: {abs_path}")

        try:
            df = pd.read_csv(csv_path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            print("⚠️ UTF-8 decode failed, retrying with latin1 (Windows-1252)...")
            df = pd.read_csv(csv_path, encoding="latin1")

        print(f"📝 Columns found: {df.columns.tolist()}")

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


def smart_crawl_and_clean(csv_path):
    visited_links = set()
    all_links_to_process = load_existing_links(csv_path)
    round_count = 0

    while all_links_to_process and round_count < MAX_DEPTH:
        print(f"\n🔁 Starting Round {round_count + 1} with {len(all_links_to_process)} links")
        new_links_discovered = set()

        for link in list(all_links_to_process):
            if link in visited_links:
                continue

            try:
                # Scrape
                print(f"\n🌐 Scraping: {link}")
                scraped_content = scrape_govuk_page(link)

                # Clean
                df, _ = remove_common_phrases_and_structure(scraped_content, page_url=link)

                # Save
                save_to_csv(df, csv_path)

                # Add new links found in this run
                if "Article_Link" in df.columns:
                    new_links = set(df["Article_Link"].dropna().unique())
                    new_links_discovered.update(new_links)

                visited_links.add(link)
                time.sleep(WAIT_BETWEEN_REQUESTS)

            except Exception as e:
                print(f"❌ Error processing {link}: {e}")

        # Deduplicate
        clean_exact_duplicates(csv_path, csv_path)
        print("🧹 Cleaned duplicate rows.")

        # Load updated link list and figure out new ones to process
        all_known_links = load_existing_links(csv_path)
        all_links_to_process = new_links_discovered - visited_links

        round_count += 1

    print("✅ Smart crawling completed.")


# === Run ===
if __name__ == "__main__":
    smart_crawl_and_clean(CSV_PATH)
