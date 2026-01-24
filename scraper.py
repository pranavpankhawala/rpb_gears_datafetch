import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re
import argparse
import sys
from openpyxl import load_workbook
import os

# List of User-Agents to rotate
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"
    " Chrome/114.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko)"
    " Version/15.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:115.0) Gecko/20100101 Firefox/115.0",
    "Mozilla/5.0 (Linux; Android 10; SM-G975F) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/115.0.0.0 Mobile Safari/537.36",
]

# Website configurations
WEBSITES = {
    "ls2": {
        "name": "LS2 Helmets India",
        "type": "woocommerce",
        "categories": {
            "helmets": "https://ls2helmetsindia.com/collections/full-face-1/",
            "jackets": "https://ls2helmetsindia.com/product-category/apparel/jackets/",
            "pants": "https://ls2helmetsindia.com/shop/?product_cat=pant&filter=1",
            "gloves": "https://ls2helmetsindia.com/product-category/apparel/gloves/"
        }
    },
    "powersports": {
        "name": "PowerSports India",
        "type": "shopify",
        "base_url": "https://powersports.in",
        "categories": {
            "helmets": "https://powersports.in/collections/helmets",
            "jackets": "https://powersports.in/collections/riding-jackets",
            "pants": "https://powersports.in/collections/riding-pants",
            "gloves": "https://powersports.in/collections/riding-gloves",
            "boots": "https://powersports.in/collections/riding-boots"
        }
    },
    "motocentral": {
        "name": "Moto Central India",
        "type": "shopify",
        "base_url": "https://motocentral.in",
        "categories": {
            "helmets": "https://motocentral.in/collections/helmets",
            "jackets": "https://motocentral.in/collections/riding-jackets",
            "pants": "https://motocentral.in/collections/riding-pants",
            "gloves": "https://motocentral.in/collections/riding-gloves",
            "boots": "https://motocentral.in/collections/riding-boots"
        }
    },
    "ahhelmets": {
        "name": "AH Helmets India",
        "type": "shopify",
        "base_url": "https://ahhelmets.in",
        "categories": {
            "helmets": "https://ahhelmets.in/collections/helmets",
            "jackets": "https://ahhelmets.in/collections/riding-jackets",
            "pants": "https://ahhelmets.in/collections/riding-pants",
            "gloves": "https://ahhelmets.in/collections/riding-gloves"
        }
    },
    "ridersjunction": {
        "name": "Riders Junction",
        "type": "woocommerce",
        "base_url": "https://ridersjunction.com",
        "categories": {
            "helmets": "https://ridersjunction.com/product-category/helmets/",
            "jackets": "https://ridersjunction.com/product-category/riding-gears/riding-jackets/",
            "pants": "https://ridersjunction.com/product-category/riding-gears/riding-pants/",
            "gloves": "https://ridersjunction.com/product-category/riding-gears/gloves/",
            "boots": "https://ridersjunction.com/product-category/riding-gears/riding-boots/"
        }
    },
    "helmetwala": {
        "name": "Helmet Wala",
        "type": "shopify",
        "base_url": "https://www.helmetwala.com",
        "categories": {
            "helmets": "https://www.helmetwala.com/collections/helmets",
            "jackets": "https://www.helmetwala.com/collections/riding-jackets",
            "gloves": "https://www.helmetwala.com/collections/riding-gloves"
        }
    },
    "store4riders": {
        "name": "Store4Riders",
        "type": "magento",
        "base_url": "https://www.store4riders.com",
        "categories": {
            "helmets": "https://www.store4riders.com/riding-gear/helmets.html",
            "jackets": "https://www.store4riders.com/riding-gear/jackets.html",
            "pants": "https://www.store4riders.com/riding-gear/pants.html",
            "gloves": "https://www.store4riders.com/riding-gear/gloves.html",
            "boots": "https://www.store4riders.com/riding-gear/boots.html"
        }
    },
    "6kiom": {
        "name": "6KIOM",
        "type": "shopify",
        "base_url": "https://6kiom.com",
        "categories": {
            "helmets": "https://6kiom.com/collections/helmets",
            "jackets": "https://6kiom.com/collections/jackets",
            "pants": "https://6kiom.com/collections/pants",
            "gloves": "https://6kiom.com/collections/gloves",
            "boots": "https://6kiom.com/collections/boots"
        }
    }
}


def get_headers():
    return {"User-Agent": random.choice(USER_AGENTS)}


def get_product_links(category_url):
    """Get all product links from a category page"""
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
    """Split description and technical specifications"""
    split_keyword = "TECHNICAL SPECIFICATIONS"
    if split_keyword in full_text:
        desc, tech = full_text.split(split_keyword, 1)
        return desc.strip(), "TECHNICAL SPECIFICATIONS\n" + tech.strip()
    else:
        return full_text.strip(), None


def extract_general_specs(text):
    """Extract general specifications from text"""
    specs = {}
    
    # Common patterns
    patterns = {
        "Material": r'Material\s*:\s*(.+)',
        "Protection": r'Protection\s*:\s*(.+)',
        "Features": r'Features\s*:\s*(.+)',
        "Certification": r'Certification:\s*([\w\s,.-]+)',
        "Shell": r'SHELL:\s*(.+)',
        "Visor": r'VISOR:\s*(.+)',
        "Security Features": r'SECURITY:\s*(.+)',
        "Comfort Features": r'COMFORT:\s*(.+)',
        "Ventilation": r'VENTILATION:\s*(.+)',
        "Size Chart": r'SIZE CHART:(.+)'
    }
    
    for key, pattern in patterns.items():
        matches = re.findall(pattern, text, re.I | re.S)
        if matches:
            specs[key] = matches[0].strip()
    
    return specs


def scrape_ls2_product(url, category_type):
    """Scrape a single LS2 product"""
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
        specs = extract_general_specs(tech_text or "")

        return {
            "Category": category_type.capitalize(),
            "Product Name": title,
            "Price": price,
            "Description": description,
            "Technical Specifications": tech_text,
            "Image URL": image_url,
            "Product URL": url,
            **specs
        }
    except Exception as e:
        print(f"   ⚠️  Error scraping {url}: {e}")
        return None


def scrape_ls2(categories=None):
    """Scrape LS2 website"""
    website_config = WEBSITES["ls2"]
    
    if categories is None:
        categories = list(website_config["categories"].keys())
    
    all_products = []
    
    for category in categories:
        if category not in website_config["categories"]:
            print(f"⚠️  Category '{category}' not found for LS2")
            continue
        
        print(f"\n🔍 Scraping LS2 - {category.capitalize()}...")
        category_url = website_config["categories"][category]
        product_links = get_product_links(category_url)
        print(f"   Found {len(product_links)} products")
        
        for i, url in enumerate(product_links, 1):
            print(f"   Scraping product {i}/{len(product_links)}...", end="\r")
            product_data = scrape_ls2_product(url, category)
            if product_data:
                all_products.append(product_data)
            time.sleep(random.uniform(0.5, 1.5))
        
        print(f"   ✅ Scraped {len([p for p in all_products if p['Category'].lower() == category])} {category}")
    
    return all_products


def get_shopify_product_links(category_url):
    """Get all product links from a Shopify category page"""
    product_links = []
    page = 1
    
    while True:
        url = f"{category_url}?page={page}"
        
        try:
            response = requests.get(url, headers=get_headers(), timeout=10)
            soup = BeautifulSoup(response.text, "html.parser")
            
            # Shopify product links - common selectors
            product_cards = soup.select("a.product-item__title, a[href*='/products/'], .product-card a")
            
            if not product_cards:
                break
            
            new_links_found = False
            for card in product_cards:
                href = card.get("href")
                if href and "/products/" in href:
                    # Make absolute URL
                    if href.startswith("/"):
                        base_url = category_url.split("/collections/")[0]
                        href = base_url + href
                    if href not in product_links:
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


def scrape_shopify_product(url, category_type):
    """Scrape a single Shopify product"""
    try:
        response = requests.get(url, headers=get_headers(), timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Common Shopify selectors
        title = (soup.select_one("h1.product-title") or 
                soup.select_one("h1.product__title") or 
                soup.select_one("h1[class*='product']") or
                soup.select_one("h1"))
        title = title.get_text(strip=True) if title else None
        
        price = (soup.select_one("span.price") or 
                soup.select_one("span.product-price") or
                soup.select_one("[class*='price']"))
        price = price.get_text(strip=True) if price else None
        
        desc = (soup.select_one("div.product-description") or
               soup.select_one("div[class*='description']") or
               soup.select_one("div.rte"))
        description = desc.get_text("\n", strip=True) if desc else ""
        
        image = (soup.select_one("img.product-image") or
                soup.select_one("div.product-gallery img") or
                soup.select_one("img[class*='product']"))
        image_url = image.get("src") or image.get("data-src") if image else None
        if image_url and image_url.startswith("//"):
            image_url = "https:" + image_url
        
        return {
            "Category": category_type.capitalize(),
            "Product Name": title,
            "Price": price,
            "Description": description[:500] if description else "",  # Limit description length
            "Image URL": image_url,
            "Product URL": url
        }
    except Exception as e:
        print(f"   ⚠️  Error scraping {url}: {e}")
        return None


def scrape_shopify_site(website_key, categories=None):
    """Scrape a Shopify-based website"""
    website_config = WEBSITES[website_key]
    
    if categories is None:
        categories = list(website_config["categories"].keys())
    
    all_products = []
    
    for category in categories:
        if category not in website_config["categories"]:
            print(f"⚠️  Category '{category}' not found for {website_config['name']}")
            continue
        
        print(f"\n🔍 Scraping {website_config['name']} - {category.capitalize()}...")
        category_url = website_config["categories"][category]
        product_links = get_shopify_product_links(category_url)
        print(f"   Found {len(product_links)} products")
        
        for i, url in enumerate(product_links, 1):
            print(f"   Scraping product {i}/{len(product_links)}...", end="\r")
            product_data = scrape_shopify_product(url, category)
            if product_data:
                all_products.append(product_data)
            time.sleep(random.uniform(0.5, 1.5))
        
        print(f"   ✅ Scraped {len([p for p in all_products if p['Category'].lower() == category])} {category}")
    
    return all_products


def scrape_woocommerce_site(website_key, categories=None):
    """Scrape a WooCommerce-based website (like LS2, Riders Junction)"""
    website_config = WEBSITES[website_key]
    
    if categories is None:
        categories = list(website_config["categories"].keys())
    
    all_products = []
    
    for category in categories:
        if category not in website_config["categories"]:
            print(f"⚠️  Category '{category}' not found for {website_config['name']}")
            continue
        
        print(f"\n🔍 Scraping {website_config['name']} - {category.capitalize()}...")
        category_url = website_config["categories"][category]
        product_links = get_product_links(category_url)
        print(f"   Found {len(product_links)} products")
        
        for i, url in enumerate(product_links, 1):
            print(f"   Scraping product {i}/{len(product_links)}...", end="\r")
            product_data = scrape_ls2_product(url, category)  # Reuse LS2 scraper for WooCommerce
            if product_data:
                all_products.append(product_data)
            time.sleep(random.uniform(0.5, 1.5))
        
        print(f"   ✅ Scraped {len([p for p in all_products if p['Category'].lower() == category])} {category}")
    
    return all_products


def save_to_excel(data, website_name, output_file="riding_gears.xlsx"):
    """Save data to Excel with website as sheet name"""
    if not data:
        print("❌ No data to save")
        return
    
    df = pd.DataFrame(data)
    
    # Check if file exists
    if os.path.exists(output_file):
        # Append to existing file
        with pd.ExcelWriter(output_file, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            df.to_excel(writer, sheet_name=website_name, index=False)
        print(f"✅ Updated sheet '{website_name}' in {output_file}")
    else:
        # Create new file
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name=website_name, index=False)
        print(f"✅ Created {output_file} with sheet '{website_name}'")


def main():
    parser = argparse.ArgumentParser(
        description="Scrape riding gear websites",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Available Websites:
  ls2             - LS2 Helmets India
  powersports     - PowerSports India
  motocentral     - Moto Central India
  ahhelmets       - AH Helmets India
  ridersjunction  - Riders Junction
  helmetwala      - Helmet Wala
  store4riders    - Store4Riders
  6kiom           - 6KIOM

Examples:
  # Scrape all categories from LS2
  python scraper.py --website ls2

  # Scrape all categories from PowerSports
  python scraper.py --website powersports

  # Scrape specific categories from Moto Central
  python scraper.py --website motocentral --categories helmets jackets

  # Scrape with custom output file
  python scraper.py --website ahhelmets --output my_gears.xlsx
        """
    )
    
    parser.add_argument(
        '--website',
        type=str,
        required=True,
        choices=list(WEBSITES.keys()),
        help='Website to scrape'
    )
    
    parser.add_argument(
        '--categories',
        nargs='+',
        help='Specific categories to scrape (default: all categories)'
    )
    
    parser.add_argument(
        '--output',
        type=str,
        default='riding_gears.xlsx',
        help='Output Excel file name (default: riding_gears.xlsx)'
    )
    
    args = parser.parse_args()
    
    website_config = WEBSITES[args.website]
    
    print(f"\n{'='*60}")
    print(f"Riding Gear Scraper")
    print(f"{'='*60}")
    print(f"Website: {website_config['name']}")
    print(f"Type: {website_config.get('type', 'custom')}")
    print(f"Output file: {args.output}")
    print(f"Sheet name: {args.website}")
    print(f"{'='*60}")
    
    # Scrape based on website type
    website_type = website_config.get('type', 'woocommerce')
    
    if website_type == 'shopify':
        data = scrape_shopify_site(args.website, args.categories)
    elif website_type == 'woocommerce':
        data = scrape_woocommerce_site(args.website, args.categories)
    elif website_type == 'magento':
        print(f"⚠️  Magento scraper not yet implemented for {args.website}")
        print(f"💡 You can help implement it by analyzing the site structure")
        data = []
    else:
        print(f"❌ Unknown website type '{website_type}' for {args.website}")
        sys.exit(1)
    
    # Save to Excel
    if data:
        print(f"\n📊 Exporting {len(data)} products to Excel...")
        save_to_excel(data, args.website, args.output)
        print(f"\n✨ Done! Scraped {len(data)} total products")
    else:
        print("\n❌ No data scraped")


if __name__ == "__main__":
    main()
