import pandas as pd
import re
import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

OPENROUTER_API_KEY = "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"
MAIN_CSV_PATH = r"C:\Users\kate\Documents\packing---Tblack\Migrate-AI\govuk_nigeria_sections.csv"
AI_CSV_PATH = r"C:\Users\kate\Documents\packing---Tblack\Migrate-AI\ai_summary.csv"
MAX_WORKERS = 2        # Adjust threads to avoid throttling
REQUEST_DELAY = 1       # Seconds between AI requests
MAX_RETRIES = 3         # Retry count on 429


def send_page_to_ai(page_content, page_url, retries=MAX_RETRIES):
    """Send merged page content to AI with retry on 429 errors"""
    payload = {
        "model": "deepseek/deepseek-r1-0528:free",
        "messages": [
            {
                "role": "user",
                "content": f"Extract core details and all valid links from this page:\n\n{page_content}"
            }
        ]
    }

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": page_url,
        "X-Title": "GovUK Nigeria Scraper"
    }

    for attempt in range(retries):
        try:
            response = requests.post(
                url="https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                data=json.dumps(payload),
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            ai_text = data['choices'][0]['message']['content']
            return ai_text

        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:
                wait = (attempt + 1) * 2
                print(f"⚠️ 429 Too Many Requests for {page_url}, retrying in {wait}s...")
                time.sleep(wait)
            else:
                print(f"❌ HTTPError for {page_url}: {e}")
                return None
        except Exception as e:
            print(f"❌ Error for {page_url}: {e}")
            return None
    return None


def merge_page_rows(df):
    """Merge rows by Page_URL and remove duplicate content"""
    merged_pages = []
    for page_url, group in df.groupby("Page_URL"):
        article_titles = group["Article_Title"].dropna().unique()
        article_descs = group["Article_Description"].dropna().unique()
        article_links = group["Article_Link"].dropna().unique()

        merged_text = "\n".join(article_titles) + "\n" + "\n".join(article_descs)

        # Clean links
        clean_links = []
        for link_group in article_links:
            for link in link_group.split("|"):
                link = link.strip()
                if link.startswith("http"):
                    clean_links.append(link)
        clean_links = list(set(clean_links))

        merged_pages.append({
            "Page_URL": page_url,
            "Merged_Text": merged_text.strip(),
            "Clean_Links": " | ".join(clean_links)
        })
    return pd.DataFrame(merged_pages)


def process_single_page(row):
    """Process a single page: send to AI, extract links, return result dict"""
    page_url = row["Page_URL"]
    page_text = row["Merged_Text"]

    ai_text = send_page_to_ai(page_text, page_url)
    time.sleep(REQUEST_DELAY)  # avoid throttling
    if ai_text:
        ai_links = list(set(re.findall(r'https?://[^\s\)]+', ai_text)))
        return {
            "Page_URL": page_url,
            "AI_Extracted_Content": ai_text,
            "AI_Extracted_Links": " | ".join(ai_links),
            "Clean_Original_Links": row["Clean_Links"]
        }
    return None


def process_main_csv():
    """Main processing: merge CSV, skip processed pages, run multithreaded AI extraction"""
    try:
        df = pd.read_csv(MAIN_CSV_PATH, encoding="utf-8-sig")
    except UnicodeDecodeError:
        df = pd.read_csv(MAIN_CSV_PATH, encoding="latin1")

    merged_df = merge_page_rows(df)

    # Load already processed pages
    try:
        ai_existing = pd.read_csv(AI_CSV_PATH, encoding="utf-8-sig")
        processed_pages = set(ai_existing["Page_URL"].unique())
    except FileNotFoundError:
        processed_pages = set()

    pages_to_process = merged_df[~merged_df["Page_URL"].isin(processed_pages)]

    print(f"⚡ {len(pages_to_process)} pages to process with AI.")

    ai_rows = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_single_page, row): row["Page_URL"] for _, row in pages_to_process.iterrows()}
        for future in as_completed(futures):
            result = future.result()
            if result:
                ai_rows.append(result)
                print(f"✅ AI done for {result['Page_URL']}")

    if ai_rows:
        ai_df = pd.DataFrame(ai_rows)
        if processed_pages:
            ai_df.to_csv(AI_CSV_PATH, mode='a', index=False, header=False, encoding="utf-8-sig")
        else:
            ai_df.to_csv(AI_CSV_PATH, index=False, encoding="utf-8-sig")
        print(f"\n✅ AI processing completed. Results saved to {AI_CSV_PATH}")
    else:
        print("⚠️ No new pages processed.")


if __name__ == "__main__":
    process_main_csv()
