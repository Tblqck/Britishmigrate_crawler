import pandas as pd
from collections import Counter
import re

def remove_common_phrases_and_structure(scraped_lines, page_url, min_occurrences=5, phrase_length=5):
    # Extract title
    section_title = ""
    for line in scraped_lines:
        if line.startswith("Page Title:"):
            section_title = line.replace("Page Title:", "").strip()
            break

    # Structure content into rows
    data = []
    current_title = ""
    current_desc = ""
    current_links = []

    # Collect text blocks for phrase analysis
    text_blocks = []

    for line in scraped_lines:
        line = line.strip()

        if re.match(r'^(H[1-6]):', line):
            if current_title and current_desc:
                text_blocks.append(current_desc)
                data.append({
                    "Page_URL": page_url,
                    "Section_Title": section_title,
                    "Section_Summary": "",
                    "Article_Title": current_title,
                    "Article_Description": current_desc.strip(),
                    "Article_Link": " | ".join(current_links)
                })
            current_title = re.sub(r'^(H[1-6]):', '', line).strip()
            current_desc = ""
            current_links = []

        elif line.startswith("Paragraph:"):
            if current_desc:
                text_blocks.append(current_desc)
                data.append({
                    "Page_URL": page_url,
                    "Section_Title": section_title,
                    "Section_Summary": "",
                    "Article_Title": current_title,
                    "Article_Description": current_desc.strip(),
                    "Article_Link": " | ".join(current_links)
                })
                current_desc = ""
                current_links = []

            paragraph = line.replace("Paragraph:", "").strip()
            links = re.findall(r'\((https?://[^\)]+)\)', paragraph)
            text_only = re.sub(r'\s*\(https?://[^\)]+\)', '', paragraph)
            current_desc = text_only.strip()
            current_links = links

        else:
            current_desc += " " + line.strip()

    # Final push
    if current_title and current_desc:
        text_blocks.append(current_desc)
        data.append({
            "Page_URL": page_url,
            "Section_Title": section_title,
            "Section_Summary": "",
            "Article_Title": current_title,
            "Article_Description": current_desc.strip(),
            "Article_Link": " | ".join(current_links)
        })

    # Phrase cleaning
    phrase_counter = Counter()
    for text in text_blocks:
        words = text.split()
        for i in range(len(words) - phrase_length + 1):
            phrase = " ".join(words[i:i + phrase_length])
            phrase_counter[phrase] += 1

    frequent_phrases = [phrase for phrase, count in phrase_counter.items() if count >= min_occurrences]

    # Clean text in DataFrame
    for row in data:
        for phrase in frequent_phrases:
            row["Article_Description"] = re.sub(r'\b' + re.escape(phrase) + r'\b', '', row["Article_Description"])
        row["Article_Description"] = row["Article_Description"].strip()

    return pd.DataFrame(data), frequent_phrases