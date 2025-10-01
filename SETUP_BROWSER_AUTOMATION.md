# Browser Automation Setup for Bulk Import

## Overview
The bulk import feature now includes **automated browser scraping** using Playwright, making it much easier to import products from Amazon without manually copying HTML.

## Installation Steps

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Playwright Browsers
After installing the Python package, you need to install the browser binaries:

```bash
playwright install chromium
```

This downloads the Chromium browser (~100MB) that Playwright will use for scraping.

### Optional: Install all browsers
```bash
playwright install
```

## How to Use

### Method 1: Automatic Scraping (Recommended) 🤖

1. Go to your admin panel
2. Click **"Bulk Import"**
3. Select the **"Automatic Scraping"** tab
4. Paste any Amazon UK category or search URL, for example:
   - `https://www.amazon.co.uk/s?k=car+electronics`
   - `https://www.amazon.co.uk/s?k=bluetooth+headphones`
   - Any Amazon UK browse or search page
5. Click **"Auto-Scrape Products"**
6. Wait 15-30 seconds while the browser automatically:
   - Launches in the background
   - Navigates to Amazon
   - Waits for products to load
   - Scrolls the page
   - Extracts up to 20 products
7. Review products and select which ones to import
8. Click **"Import Selected Products"**

### Method 2: Manual HTML (Fallback)

If automatic scraping fails, you can still use the manual method:

1. Go to the Amazon page in your browser
2. Right-click → **Inspect** (or press F12)
3. In the Elements tab, right-click the `<html>` tag at the top
4. Select **Copy → Copy outerHTML**
5. Paste into the "Manual HTML" tab
6. Click "Extract Products"

## Features

### What Gets Extracted:
- ✅ Product name
- ✅ Price (with proper formatting £X.XX)
- ✅ Rating (1-5 stars)
- ✅ Review count
- ✅ Product image (high resolution)
- ✅ Amazon product link
- ✅ Auto-detected category
- ✅ Product description

### Advantages of Automatic Scraping:
- **No manual copying** - Just paste the URL
- **More reliable** - Gets the fully rendered page
- **Better data quality** - Can extract more accurate information
- **Easier to use** - One click operation
- **Handles JavaScript** - Gets dynamically loaded content

## Troubleshooting

### Error: "playwright not found"
```bash
pip install playwright==1.40.0
playwright install chromium
```

### Error: "Browser not installed"
```bash
playwright install chromium
```

### Error: "No products found"
- Make sure you're using an Amazon.co.uk URL (not .com or other domains)
- Try a different Amazon page (category or search page)
- Check that the URL contains actual products
- Try the manual HTML method as a fallback

### Slow performance
- First run may be slower (browser needs to initialize)
- Network speed affects scraping time
- 15-30 seconds is normal for 20 products

## Technical Details

- **Library**: Playwright (async browser automation)
- **Browser**: Chromium (headless mode)
- **Timeout**: 30 seconds for page load
- **Max Products**: 20 per scrape
- **User Agent**: Modern Chrome on Windows
- **Viewport**: 1920x1080 (desktop)

## Security Notes

- Scraping runs server-side in headless mode
- No personal Amazon data is accessed
- Only publicly available product information is extracted
- Admin authentication required
- Amazon may rate-limit excessive requests

## Performance

- **Time per scrape**: 15-30 seconds
- **Products per scrape**: Up to 20
- **Browser memory**: ~100-200MB during operation
- **Concurrent scrapes**: Sequential (one at a time)

## Alternative: Manual Import

For single products, you can still use the regular "Add Product" form which can fetch details from individual product URLs.

---

**Need Help?** Check that Playwright and Chromium are properly installed, and that you have a stable internet connection.

