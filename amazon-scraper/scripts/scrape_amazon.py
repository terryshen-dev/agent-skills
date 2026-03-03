#!/usr/bin/env python3
"""
Amazon Product Scraper using Playwright

Scrapes detailed product information from Amazon US (amazon.com) for a list of ASINs.
Handles CAPTCHAs, rate limiting, and errors gracefully.
Enhanced version with customer reviews, multiple images, and technical specs.
"""

import asyncio
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

try:
    from playwright.async_api import async_playwright, Page, Browser, Download
except ImportError:
    print("Error: playwright not installed. Install with: pip install playwright")
    print("Then run: playwright install chromium")
    sys.exit(1)


class AmazonScraper:
    """Scrape Amazon product details for multiple ASINs with enhanced data extraction."""

    BASE_URL = "https://www.amazon.com/dp/"
    USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(self, output_file: str = "amazon_products.csv"):
        self.output_file = output_file
        self.results: List[Dict[str, Any]] = []
        self.failed_asins: List[Dict[str, str]] = []

    async def scrape_asin(self, page: Page, asin: str) -> Optional[Dict[str, Any]]:
        """Scrape a single Amazon product by ASIN."""
        url = f"{self.BASE_URL}{asin}"
        product_data = {"asin": asin, "url": url}

        try:
            # Navigate to product page
            response = await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=30000
            )

            if response.status != 200:
                raise Exception(f"HTTP {response.status}")

            # Check for CAPTCHA
            if await self._is_captcha(page):
                print(f"\n🚨 CAPTCHA detected for ASIN {asin}")
                print("Please solve the CAPTCHA in the browser window...")
                print("Waiting for CAPTCHA to be resolved...")

                # Wait for user to solve CAPTCHA (max 5 minutes)
                for i in range(60):
                    await asyncio.sleep(5)
                    if not await self._is_captcha(page):
                        print("✅ CAPTCHA resolved!")
                        break
                    if i % 6 == 0:  # Every 30 seconds
                        print(f"Still waiting... ({i*5}s elapsed)")
                else:
                    raise Exception("CAPTCHA not resolved in time")

            # Wait for main content to load
            await page.wait_for_selector("#productTitle", timeout=10000)

            # Extract product information
            product_data.update(await self._extract_product_info(page))

            print(f"✅ Successfully scraped: {product_data.get('title', asin)[:50]}...")
            return product_data

        except Exception as e:
            error_msg = str(e)
            print(f"❌ Failed to scrape ASIN {asin}: {error_msg}")
            self.failed_asins.append({
                "asin": asin,
                "url": url,
                "error": error_msg,
                "timestamp": datetime.now().isoformat()
            })
            return None

        finally:
            # Rate limiting - random delay between requests
            await asyncio.sleep(2)

    async def _is_captcha(self, page: Page) -> bool:
        """Check if CAPTCHA is present on the page."""
        captcha_selectors = [
            "form[action*='/captcha']",
            "#captcha-form",
            ".captcha",
            "[data-captcha]",
            "text=Type the characters you see in this image"
        ]

        for selector in captcha_selectors:
            try:
                if await page.query_selector(selector):
                    return True
            except:
                continue

        # Check URL
        if "captcha" in page.url.lower():
            return True

        return False

    async def _extract_product_info(self, page: Page) -> Dict[str, Any]:
        """Extract all product fields from the page."""
        data = {}

        # Title
        try:
            data["title"] = (await page.inner_text("#productTitle")).strip()
        except:
            data["title"] = ""

        # Brand
        try:
            brand_text = await page.inner_text("#bylineInfo")
            # Clean up brand text (remove "Visit the ... Store" etc.)
            brand = brand_text.replace("Visit the", "").replace("Store", "").replace("Brand:", "").strip()
            data["brand"] = brand
        except:
            data["brand"] = ""

        # Description
        try:
            data["description"] = (await page.inner_text("#productDescription")).strip()
        except:
            data["description"] = ""

        # Bullets (feature bullets)
        try:
            bullets = await page.query_selector_all("#feature-bullets li span")
            data["bullets"] = " | ".join([await b.inner_text() for b in bullets if await b.is_visible()])
        except:
            data["bullets"] = ""

        # Sales rank (Best Sellers Rank) - Enhanced
        try:
            rank_text = await page.inner_text("#productDetails_detailBullets_sections1")
            ranks = re.findall(r'#([\d,]+) in ([^\n]+)', rank_text)
            data["sales_rank"] = "; ".join([f"#{rank} in {cat}" for rank, cat in ranks])
        except:
            data["sales_rank"] = ""

        # Review count
        try:
            review_count = await page.inner_text("#acrCustomerReviewText")
            data["review_count"] = re.search(r'([\d,]+)', review_count).group(1) if review_count else "0"
        except:
            data["review_count"] = "0"

        # Rating
        try:
            rating_text = await page.inner_text("[data-hook='average-star-rating']")
            match = re.search(r'([\d.]+)', rating_text)
            data["rating"] = match.group(1) if match else ""
        except:
            try:
                rating = await page.get_attribute("#averageReviews", "title")
                if rating:
                    match = re.search(r'([\d.]+)', rating)
                    data["rating"] = match.group(1) if match else ""
                else:
                    data["rating"] = ""
            except:
                data["rating"] = ""

        # Price
        try:
            # Try whole price first
            price = await page.inner_text(".a-price .a-offscreen")
            if not price:
                price = await page.inner_text("#priceblock_ourprice")
            if not price:
                price = await page.inner_text("#priceblock_dealprice")
            data["price"] = price.strip() if price else ""
        except:
            data["price"] = ""

        # Availability
        try:
            availability = await page.inner_text("#availability")
            # Clean up availability text
            availability = availability.split("{")[0].strip()
            data["availability"] = availability
        except:
            data["availability"] = ""

        # Main image
        try:
            data["image_url"] = await page.get_attribute("#landingImage", "data-old-hires")
            if not data["image_url"]:
                data["image_url"] = await page.get_attribute("#landingImage", "src")
        except:
            data["image_url"] = ""

        # All product images from gallery
        try:
            all_images = await self._extract_all_images(page)
            data["all_images"] = json.dumps(all_images)
        except:
            data["all_images"] = ""

        # Customer reviews (top 5)
        try:
            reviews = await self._extract_customer_reviews(page)
            data["customer_reviews"] = json.dumps(reviews)
        except:
            data["customer_reviews"] = ""

        # Technical specifications (JSON)
        try:
            tech_specs = await self._extract_technical_specs(page)
            data["technical_specs"] = json.dumps(tech_specs)
        except:
            data["technical_specs"] = ""

        # Product variations
        try:
            variations = await self._extract_variations(page)
            data["variations"] = json.dumps(variations)
        except:
            data["variations"] = ""

        # Category
        try:
            breadcrumbs = await page.query_selector_all("#wayfinding-breadcrumbs_container a")
            categories = " > ".join([await b.inner_text() for b in breadcrumbs])
            data["category"] = categories
        except:
            data["category"] = ""

        # Sales quantity (not publicly available)
        data["sales_quantity"] = ""

        # Dimensions and weight from product details
        try:
            details_section = await page.inner_text("#productDetails_techSpec_section_1")
            details = self._parse_product_details(details_section)
            data.update(details)
        except:
            pass

        # Ship from and Sold by
        try:
            merchant_info = await page.inner_text("#merchant-info")
            data["ship_from"] = ""
            data["sold_by"] = merchant_info.replace("Sold by", "").strip()
        except:
            data["ship_from"] = ""
            data["sold_by"] = ""

        return data

    async def _extract_all_images(self, page: Page) -> List[str]:
        """Extract all product images from the image gallery."""
        images = []

        try:
            # Get all images from altImages container
            img_elements = await page.query_selector_all("#altImages img")

            for img in img_elements:
                src = await img.get_attribute("src")
                data_src = await img.get_attribute("data-src")

                # Use the highest resolution version
                image_url = data_src or src

                if image_url and "spinner" not in image_url:
                    # Convert thumbnail to full size
                    full_image_url = image_url.replace("._US100_", "").replace("._AC_US100_", "")
                    if full_image_url not in images:
                        images.append(full_image_url)

            # Also check for main landing image
            landing_img = await page.get_attribute("#landingImage", "data-old-hires")
            if landing_img and landing_img not in images:
                images.insert(0, landing_img)

        except Exception as e:
            print(f"Warning: Could not extract all images: {e}")

        return images

    async def _extract_customer_reviews(self, page: Page) -> List[Dict[str, str]]:
        """Extract top 5 customer reviews."""
        reviews = []

        try:
            # Scroll to reviews section
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(1)

            # Wait for reviews to load
            await page.wait_for_selector("[data-hook='review']", timeout=5000)

            review_elements = await page.query_selector_all("[data-hook='review']")

            for i, review_el in enumerate(review_elements[:5]):  # Limit to 5 reviews
                try:
                    review = {}

                    # Review title
                    title_el = await review_el.query_selector("[data-hook='review-title'] span")
                    if title_el:
                        review["title"] = (await title_el.inner_text()).strip()

                    # Review rating
                    rating_el = await review_el.query_selector("[data-hook='review-star-rating'] span")
                    if rating_el:
                        review["rating"] = (await rating_el.inner_text()).strip()

                    # Review author
                    author_el = await review_el.query_selector(".a-profile-name")
                    if author_el:
                        review["author"] = (await author_el.inner_text()).strip()

                    # Review date
                    date_el = await review_el.query_selector("[data-hook='review-date']")
                    if date_el:
                        review["date"] = (await date_el.inner_text()).strip()

                    # Review body (first 500 chars)
                    body_el = await review_el.query_selector("[data-hook='review-body'] span")
                    if body_el:
                        body_text = (await body_el.inner_text()).strip()
                        review["body"] = body_text[:500] + "..." if len(body_text) > 500 else body_text

                    # Helpful votes
                    helpful_el = await review_el.query_selector("[data-hook='helpful-vote-statement']")
                    if helpful_el:
                        review["helpful_votes"] = (await helpful_el.inner_text()).strip()

                    # Verified purchase
                    verified_el = await review_el.query_selector("[data-hook='avp-badge']")
                    review["verified_purchase"] = "Yes" if verified_el else "No"

                    if review:
                        reviews.append(review)

                except Exception as e:
                    print(f"Warning: Could not extract review {i+1}: {e}")
                    continue

        except Exception as e:
            print(f"Warning: Could not extract reviews: {e}")

        return reviews

    async def _extract_technical_specs(self, page: Page) -> Dict[str, str]:
        """Extract technical specifications from product details table."""
        specs = {}

        try:
            # Try tech specs section first
            rows = await page.query_selector_all("#productDetails_techSpec_section_1 tr")

            if not rows:
                # Alternative: detail bullets section
                rows = await page.query_selector_all("#productDetails_detailBullets_sections tr")

            for row in rows:
                try:
                    th = await row.query_selector("th")
                    td = await row.query_selector("td")

                    if th and td:
                        key = (await th.inner_text()).strip()
                        value = (await td.inner_text()).strip()
                        specs[key] = value
                except:
                    continue

        except Exception as e:
            print(f"Warning: Could not extract technical specs: {e}")

        return specs

    async def _extract_variations(self, page: Page) -> Dict[str, List[str]]:
        """Extract product variations (color, size, etc.)."""
        variations = {}

        try:
            # Find all variation dropdowns
            dropdowns = await page.query_selector_all(".a-row.a-spacing-base .a-native-dropdown")

            for dropdown in dropdowns:
                try:
                    label = await dropdown.get_attribute("aria-label")
                    if not label:
                        # Try to find label from parent
                        parent = await dropdown.query_selector("..")
                        if parent:
                            label_el = await parent.query_selector("label")
                            if label_el:
                                label = await label_el.inner_text()

                    options = await dropdown.query_selector_all("option")
                    option_values = []
                    for opt in options:
                        value = await opt.inner_text()
                        if value and value.strip() not in ["Select", "Choose an option"]:
                            option_values.append(value.strip())

                    if label and option_values:
                        variations[label.strip()] = option_values
                except:
                    continue

            # Also check for variation swatches
            variation_sections = await page.query_selector_all("#variation_color_name, #variation_size_name")
            for section in variation_sections:
                try:
                    section_name = await section.get_attribute("id")
                    swatches = await section.query_selector_all(".swatchOption, .swatchSelect")
                    swatch_values = []
                    for swatch in swatches:
                        value = await swatch.get_attribute("data-dp-url-params")
                        alt_text = await swatch.get_attribute("alt")
                        if alt_text:
                            swatch_values.append(alt_text)

                    if swatch_values:
                        variations[section_name] = swatch_values
                except:
                    continue

        except Exception as e:
            print(f"Warning: Could not extract variations: {e}")

        return variations

    def _parse_product_details(self, details_text: str) -> Dict[str, str]:
        """Parse the product details section."""
        details = {
            "item_dimensions": "",
            "package_dimensions": "",
            "item_weight": "",
            "package_weight": "",
            "dimensions": "",
        }

        lines = details_text.split("\n")
        for i, line in enumerate(lines):
            line_lower = line.lower()
            if "item dimensions" in line_lower and i + 1 < len(lines):
                details["item_dimensions"] = lines[i + 1].strip()
            elif "package dimensions" in line_lower and i + 1 < len(lines):
                details["package_dimensions"] = lines[i + 1].strip()
            elif "item weight" in line_lower and i + 1 < len(lines):
                details["item_weight"] = lines[i + 1].strip()
            elif "package weight" in line_lower and i + 1 < len(lines):
                details["package_weight"] = lines[i + 1].strip()

        return details

    async def scrape_multiple(self, asins: List[str]) -> List[Dict[str, Any]]:
        """Scrape multiple ASINs."""
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,  # Show browser for CAPTCHA handling
                args=['--start-maximized']
            )

            context = await browser.new_context(
                user_agent=self.USER_AGENT,
                viewport={'width': 1920, 'height': 1080}
            )

            page = await context.new_page()

            for asin in asins:
                print(f"\n📦 Processing ASIN: {asin}")
                product_data = await self.scrape_asin(page, asin)

                if product_data:
                    self.results.append(product_data)

            await browser.close()

        return self.results

    def save_to_csv(self):
        """Save results to CSV file."""
        if not self.results:
            print("No products to save.")
            return

        fieldnames = [
            "asin", "url", "title", "brand", "description", "bullets",
            "sales_rank", "review_count", "rating", "price", "availability",
            "image_url", "all_images", "customer_reviews", "technical_specs",
            "variations", "category", "sales_quantity", "item_dimensions",
            "package_dimensions", "item_weight", "package_weight",
            "dimensions", "ship_from", "sold_by"
        ]

        with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.results)

        print(f"\n✅ Saved {len(self.results)} products to {self.output_file}")

        if self.failed_asins:
            print(f"\n⚠️  Failed to scrape {len(self.failed_asins)} ASINs:")
            for failed in self.failed_asins:
                print(f"   - {failed['asin']}: {failed['error']}")


async def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python scrape_amazon.py <ASIN1> [ASIN2] [ASIN3] ...")
        print("Example: python scrape_amazon.py B08N5WRWNW B075H6BWD2")
        sys.exit(1)

    asins = sys.argv[1:]
    output_file = f"amazon_products_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    scraper = AmazonScraper(output_file=output_file)
    await scraper.scrape_multiple(asins)
    scraper.save_to_csv()


if __name__ == "__main__":
    asyncio.run(main())
