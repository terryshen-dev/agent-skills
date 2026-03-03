# Amazon Product Page Structure

This document describes the structure of Amazon.com product pages for maintenance and troubleshooting.

## Page Layout

### Header Area
- **Title**: `#productTitle` - H1 tag at top of page
- **Breadcrumbs**: `#wayfinding-breadcrumbs_container` - Navigation links showing category hierarchy
- **Add to Cart/Buy Now**: `#add-to-cart-button`, `#buy-now-button`

### Main Content Area (Left Column)

#### Product Images
- **Main Image**: `#landingImage` - Primary product image
  - High-res version in `data-old-hires` attribute
  - Standard version in `src` attribute
- **Image Gallery**: `#altImages` - Thumbnail images below main image

#### Product Info
- **Title**: `#productTitle`
- **Rating Block**: `#averageReviews` - Star rating with text
- **Review Count**: `#acrCustomerReviewText` - "X ratings" link
- **Price**: Multiple possible locations:
  - `.a-price .a-offscreen` - Screen reader price (most reliable)
  - `#priceblock_ourprice` - Standard price block
  - `#priceblock_dealprice` - Deal price
- **Merchant Info**: `#merchant-info` - "Sold by [seller] info"

### Feature Bullets
- **Container**: `#feature-bullets`
- **Individual Points**: `#feature-bullets li span` - Each bullet point

### Product Description
- **Short Description**: `#productDescription` - Full HTML description
- **Technical Details**: `#productDetails_techSpec_section_1` - Table format
- **Additional Info**: `#productDetails_detailBullets_sections1` - Bullet format

### Reviews Section
- **Customer Reviews**: `#reviews-medley-footer` - Main reviews block
- **Review Cards**: `[data-hook="review"]` - Individual review elements

## Product Details Sections

### Technical Specifications Table
Located in `#productDetails_techSpec_section_1`

Format:
```
Item Dimensions: 10 x 8 x 2 inches
Item Weight: 1.5 pounds
Package Dimensions: 12 x 10 x 4 inches
```

### Detail Bullets
Located in `#productDetails_detailBullets_sections1`

Contains:
- **Best Sellers Rank**: Ranked positions in categories
- **ASIN**: Amazon Standard Identification Number
- **Date First Available**

## Common Page Variations

### Variation Products (Size/Color)
- **Variation Selector**: `.variation-select`
- **Current Selection**: `.selection`
- **Variation Grid**: `#variation_size_name`, `#variation_color_name`

### Sponsored Products
- **Sponsored Badge**: `[data-ad-details*="sponsored"]`
- **Ad Badge**: `.puis-sponsored-label`

### Out of Stock
- **Availability**: `#availability` - Shows "Currently unavailable"
- **Stock Status**: `#availability span` - Specific stock message

### Amazon Prime
- **Prime Badge**: `.prime-icon`
- **Delivery Info**: `#delivery-block`

## Anti-Bot Measures

### CAPTCHA Types
1. **Image CAPTCHA**: "Type the characters you see"
2. **Puzzle CAPTCHA**: Select all images with [object]
3. **JavaScript Challenges**: Hidden form validation

### Detection Indicators
- URL contains "captcha"
- Form action contains "/captcha"
- CAPTCHA form elements present
- CAPTCHA text visible

### Rate Limiting
- Too many requests from same IP
- Rapid page navigation
- Missing or inconsistent cookies

## Best Practices for Scraping

1. **Use Real Browser Headers**: Match Chrome/Firefox user agents
2. **Randomize Delays**: 2-5 seconds between requests
3. **Session Management**: Maintain cookies across requests
4. **Headless=False**: Keep browser visible for CAPTCHA solving
5. **Error Recovery**: Implement retry logic for transient failures

## Maintenance Notes

- Amazon frequently changes page structure
- CSS selectors may break without notice
- Test selectors regularly against different product types
- Keep fallback selectors for critical fields
- Monitor for new anti-bot measures

## Product Types

Selectors may vary by product type:
- **Books**: ISBN, publisher, publication date
- **Electronics**: Technical specs, compatibility
- **Clothing**: Size charts, color variations
- **Grocery**: Expiration dates, nutrition info
- **Digital**: Delivery method, system requirements

Always test with products from the target category.
