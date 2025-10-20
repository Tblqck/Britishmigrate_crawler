import requests
from bs4 import BeautifulSoup

def scrape_govuk_page(url):
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    output_lines = []

    # Page title
    if soup.title:
        output_lines.append(f"Page Title: {soup.title.string.strip()}")
        output_lines.append("=" * 60)

    # Walk through HTML body
    for tag in soup.body.find_all(recursive=True):
        if tag.name in ['h1', 'h2', 'h3']:
            output_lines.append(f"\n{tag.name.upper()}: {tag.get_text(strip=True)}")

        elif tag.name == 'p':
            full_text = ""
            for child in tag.children:
                if isinstance(child, str):
                    full_text += child.strip()
                elif child.name == 'a' and child.get('href'):
                    link_text = child.get_text(strip=True)
                    href = child['href']
                    full_text += f"{link_text} ({href})"
                else:
                    full_text += child.get_text(strip=True)
            output_lines.append(f"Paragraph: {full_text.strip()}")

        elif tag.name == 'ul':
            for li in tag.find_all('li'):
                output_lines.append(f" - {li.get_text(strip=True)}")

        elif tag.name == 'table':
            output_lines.append("\n[Table]")
            for row in tag.find_all('tr'):
                cols = [col.get_text(strip=True) for col in row.find_all(['td', 'th'])]
                output_lines.append(" | ".join(cols))

    return output_lines