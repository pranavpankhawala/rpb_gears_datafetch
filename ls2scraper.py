import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
    " Chrome/114.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko)"
    " Version/15.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:115.0) Gecko/20100101 Firefox/115.0",
    "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/115.0.0.0 Mobile Safari/537.36",
]


def get_headers():
    return {"User-Agent": random.choice(USER_AGENTS)}


def get_product_links(category_url):
    product_links = []
    page = 1
    while True:
        if "?" in category_url:
            url = f"{category_url}&paged={page}"
        else:
            url = f"{category_url}page/{page}/"

        try:
            response = requests.get(url, headers=get_headers(), timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")

            product_cards = soup.select("ul.products li.product a.woocommerce-LoopProduct-link")
            if not product_cards:
                break

            new_links_found = False
            for card in product_cards:
                href = card.get("href")
                if href and href not in product_links:
                    product_links.append(href)
                    new_links_found = True

            if not new_links_found:
                break

            page += 1
            time.sleep(random.uniform(1, 2))
        except Exception as e:
            print(f"   ⚠️  Error fetching page {page}: {e}")
            break

    return product_links


def split_description(full_text):
    split_keyword = "TECHNICAL SPECIFICATIONS"
    if split_keyword in full_text:
        desc, tech = full_text.split(split_keyword, 1)
        return desc.strip(), "TECHNICAL SPECIFICATIONS\n" + tech.strip()
    else:
        return full_text.strip(), None


def extract_specs(text, extra_patterns=None):
    """Extract common product specs from description text."""
    specs = {}
    patterns = {
        "Certification": r'Certification:\s*([\w\s,.-]+)',
        "Shell": r'SHELL:\s*(.+)',
        "Visor": r'VISOR:\s*(.+)',
        "Security Features": r'SECURITY:\s*(.+)',
        "Comfort Features": r'COMFORT:\s*(.+)',
        "Ventilation": r'VENTILATION:\s*(.+)',
        "Material": r'Material\s*:\s*(.+)',
        "Protection": r'Protection\s*:\s*(.+)',
        "Features": r'Features\s*:\s*(.+)',
        "Size Chart": r'SIZE CHART:(.+)|Size Chart\s*:\s*(.+)',
    }
    if extra_patterns:
        patterns.update(extra_patterns)

    for key, pattern in patterns.items():
        matches = re.findall(pattern, text, re.I | re.S)
        if matches:
            match = matches[0]
            value = match if isinstance(match, str) else next((m for m in match if m), "")
            specs[key] = value.strip()

    return specs


def scrape_product(url, category_type):
    """Scrape a single WooCommerce LS2 product page."""
    try:
        response = requests.get(url, headers=get_headers(), timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        title = soup.select_one("h1.product_title")
        title = title.get_text(strip=True) if title else None

        price = soup.select_one("p.price")
        price = price.get_text(strip=True) if price else None

        desc_raw = soup.select_one("div.woocommerce-Tabs-panel--description")
        desc_raw = desc_raw.get_text("\n", strip=True) if desc_raw else ""

        image_tag = soup.select_one("figure.woocommerce-product-gallery__wrapper img")
        image_url = image_tag["src"] if image_tag else None

        description, tech_text = split_description(desc_raw)
        specs = extract_specs(tech_text or "")

        return {
            "Category": category_type.capitalize(),
            "Product Name": title,
            "Price": price,
            "Description": description,
            "Technical Specifications": tech_text,
            "Image URL": image_url,
            "Product URL": url,
            **specs,
        }
    except Exception as e:
        print(f"   ⚠️  Error scraping {url}: {e}")
        return None


if __name__ == "__main__":
    CATEGORIES = {
        "Helmets": "https://ls2helmetsindia.com/product-category/helmets/full-face/",
        "Jackets": "https://ls2helmetsindia.com/product-category/apparel/jackets/",
        "Pants": "https://ls2helmetsindia.com/shop/?product_cat=pant&filter=1",
        "Gloves": "https://ls2helmetsindia.com/product-category/apparel/gloves/",
    }

    all_data = {}
    for category, url in CATEGORIES.items():
        print(f"🔍 Scraping {category}...")
        links = get_product_links(url)
        products = []
        for i, link in enumerate(links, 1):
            print(f"   Scraping product {i}/{len(links)}...", end="\r")
            data = scrape_product(link, category)
            if data:
                products.append(data)
            time.sleep(random.uniform(0.5, 1.5))
        print(f"   ✅ {len(products)} {category} scraped")
        all_data[category] = products

    print("📊 Exporting data to Excel...")
    with pd.ExcelWriter("ls2_products_full.xlsx", engine="openpyxl") as writer:
        for sheet_name, rows in all_data.items():
            pd.DataFrame(rows).to_excel(writer, sheet_name=sheet_name, index=False)

    print("✅ Done! Data saved in ls2_products_full.xlsx")
