import pandas as pd
import re
import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# === CONFIG ===
OPENROUTER_API_KEY = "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"
MAIN_CSV_PATH = r"C:\Users\kate\Documents\packing---Tblack\Migrate-AI\__pycache__\govuk_nigeria_sections.csv"
AI_CSV_PATH = r"C:\Users\kate\Documents\packing---Tblack\Migrate-AI\ai_summary_demo.csv"
MAX_WORKERS = 2
REQUEST_DELAY = 1
DEMO_PAGES = 2
MAX_RETRIES = 3

# -------------------------------
# 1️⃣ Merge all descriptions per page
# -------------------------------
def merge_page_descriptions(df, limit=None):
    merged_pages = []
    for i, (page_url, group) in enumerate(df.groupby("Page_URL")):
        if limit and i >= limit:
            break
        descriptions = group["Article_Description"].dropna().tolist()
        merged_pages.append({
            "Page_URL": page_url,
            "Descriptions": descriptions,
            "Clean_Links": " | ".join(group["Article_Link"].dropna().unique())
        })
    return pd.DataFrame(merged_pages)

# -------------------------------
# 2️⃣ Send chunk to AI for key points
# -------------------------------
def send_to_ai(prompt, page_url):
    payload = {
        "model": "deepseek/deepseek-r1-0528:free",
        "messages": [{"role": "user", "content": prompt}]
    }
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": page_url,
        "X-Title": "GovUK Nigeria Summarizer"
    }
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                data=json.dumps(payload),
                timeout=30
            )
            response.raise_for_status()
            data = response.json()
            return data['choices'][0]['message']['content']
        except Exception as e:
            print(f"⚠️ AI request failed for {page_url} (attempt {attempt+1}): {e}")
            time.sleep(REQUEST_DELAY)
    return ""

# -------------------------------
# 3️⃣ Process a single page
# -------------------------------
def process_page(row):
    page_url = row["Page_URL"]
    descriptions = row["Descriptions"]
    key_points = []

    # Step 1: summarize each description into a short key point
    for desc in descriptions:
        prompt = f"Extract the key points from the following text in 1-2 sentences:\n{desc}"
        key_point = send_to_ai(prompt, page_url)
        if key_point:
            key_points.append(key_point.strip())
        time.sleep(REQUEST_DELAY)

    # Step 2: combine all key points into final page summary
    combined_text = "\n".join(key_points)
    final_prompt = f"Combine the following key points into a concise page summary (4-5 sentences):\n{combined_text}"
    final_summary = send_to_ai(final_prompt, page_url)

    return {
        "Page_URL": page_url,
        "Clean_Original_Links": row["Clean_Links"],
        "AI_Summary": final_summary if final_summary else ""
    }

# -------------------------------
# 4️⃣ Main processing
# -------------------------------
def process_main_csv(demo_pages=DEMO_PAGES):
    try:
        df = pd.read_csv(MAIN_CSV_PATH, encoding="utf-8-sig")
    except:
        df = pd.read_csv(MAIN_CSV_PATH, encoding="latin1")

    merged_df = merge_page_descriptions(df, limit=demo_pages)
    print(f"⚡ Processing {len(merged_df)} page(s).")

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_page, row): row["Page_URL"] for _, row in merged_df.iterrows()}
        for future in as_completed(futures):
            res = future.result()
            results.append(res)
            print(f"✅ Done: {res['Page_URL']}")

    # Save to CSV
    pd.DataFrame(results).to_csv(AI_CSV_PATH, index=False, encoding="utf-8-sig")
    print(f"\n✅ CSV saved: {AI_CSV_PATH}")

# -------------------------------
# Run
# -------------------------------
if __name__ == "__main__":
    process_main_csv()

