from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from functools import wraps
import requests
from bs4 import BeautifulSoup
import re
import sqlite3
import asyncio
from playwright.async_api import async_playwright
import logging
import base64

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')

# Admin credentials from .env
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin')
ADMIN_SECRET_PATH = os.getenv('ADMIN_SECRET_PATH', 'admin')

# Database file path
DATABASE_FILE = 'products.db'

# Initialize database
def init_db():
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price TEXT NOT NULL,
            rating REAL NOT NULL,
            reviews INTEGER NOT NULL,
            image TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            amazon_link TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    
    # Migrate from JSON if exists
    migrate_from_json()

# Migrate existing JSON data to SQLite
def migrate_from_json():
    json_file = 'products.json'
    if os.path.exists(json_file):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                products = json.load(f)
            
            if products:
                conn = sqlite3.connect(DATABASE_FILE)
                cursor = conn.cursor()
                
                # Check if we already have data
                cursor.execute('SELECT COUNT(*) FROM products')
                count = cursor.fetchone()[0]
                
                if count == 0:
                    # Migrate data
                    for product in products:
                        cursor.execute('''
                            INSERT INTO products (name, price, rating, reviews, image, description, category, amazon_link)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            product['name'],
                            product['price'],
                            product['rating'],
                            product['reviews'],
                            product['image'],
                            product['description'],
                            product['category'],
                            product['amazon_link']
                        ))
                    
                    conn.commit()
                    print(f"Migrated {len(products)} products from JSON to SQLite")
                
                conn.close()
                
                # Backup and remove JSON file
                os.rename(json_file, json_file + '.backup')
        except Exception as e:
            print(f"Migration error: {e}")

# Database helper functions
def get_db():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def get_products():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
    rows = cursor.fetchall()
    conn.close()
    
    # Convert to list of dicts
    return [dict(row) for row in rows]

def get_product_by_id(product_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products WHERE id = ?', (product_id,))
    row = cursor.fetchone()
    conn.close()
    
    return dict(row) if row else None

def add_product(product_data):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO products (name, price, rating, reviews, image, description, category, amazon_link)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        product_data['name'],
        product_data['price'],
        product_data['rating'],
        product_data['reviews'],
        product_data['image'],
        product_data['description'],
        product_data['category'],
        product_data['amazon_link']
    ))
    
    conn.commit()
    product_id = cursor.lastrowid
    conn.close()
    
    return product_id

def delete_product(product_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()

def get_products_count():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM products')
    count = cursor.fetchone()[0]
    conn.close()
    return count

# Initialize database on startup
init_db()

# Admin authentication decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Please log in to access the admin panel', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# Database is now initialized

def detect_category(name, description):
    """Detect product category based on name and description"""
    text = (name + ' ' + description).lower()
    
    # Define category keywords
    categories = {
        'Car Accessories': [
            'car', 'vehicle', 'automotive', 'dashboard', 'windscreen', 'sat nav', 'gps',
            'fm transmitter', 'car charger', 'bluetooth car', 'dash cam', 'dashcam',
            'cigarette lighter', 'battery charger', 'optimate', 'motorcycle', 'bike',
            'truck', 'van', 'mount holder', 'phone holder car'
        ],
        'Audio': [
            'headphones', 'earphones', 'earbuds', 'speaker', 'audio', 'sound',
            'wireless earbuds', 'bluetooth headphones', 'noise cancel', 'microphone',
            'headset', 'music', 'acousti', 'soundbar', 'amplifier'
        ],
        'Electronics': [
            'projector', 'recorder', 'voice recorder', 'camera', 'webcam',
            'electronic', 'display', 'monitor', 'screen', 'digital', 'device',
            'portable', 'tech gadget', 'smart device'
        ],
        'Accessories': [
            'strap', 'band', 'watch band', 'watch strap', 'apple watch',
            'belt', 'holder', 'case', 'cover', 'protection', 'grip',
            'stand', 'mount', 'adapter', 'cable', 'cord'
        ],
        'Smart Home': [
            'smart home', 'alexa', 'echo', 'google home', 'smart bulb',
            'smart light', 'wifi', 'iot', 'home automation', 'smart plug',
            'smart switch', 'thermostat', 'security camera', 'doorbell'
        ],
        'Computer Accessories': [
            'mouse', 'keyboard', 'usb', 'hard drive', 'ssd', 'storage',
            'laptop', 'computer', 'pc', 'desktop', 'monitor', 'webcam',
            'hub', 'adapter', 'dock', 'ram', 'memory'
        ],
        'Gaming': [
            'gaming', 'game', 'controller', 'playstation', 'xbox', 'nintendo',
            'console', 'joystick', 'gaming chair', 'rgb', 'mechanical keyboard',
            'gaming mouse', 'headset gaming'
        ],
        'Phone Accessories': [
            'phone', 'iphone', 'samsung', 'android', 'mobile', 'smartphone',
            'phone case', 'screen protector', 'phone charger', 'power bank',
            'portable charger', 'charging cable', 'phone holder'
        ]
    }
    
    # Count matches for each category
    category_scores = {}
    for category, keywords in categories.items():
        score = sum(1 for keyword in keywords if keyword in text)
        if score > 0:
            category_scores[category] = score
    
    # Return category with highest score
    if category_scores:
        return max(category_scores, key=category_scores.get)
    
    return None

@app.route('/')
def home():
    products = get_products()
    featured_products = products[:4]  # Show first 4 products on home page
    return render_template('index.html', products=featured_products)

@app.route('/products')
def products():
    return render_template('products.html', products=get_products())

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = get_product_by_id(product_id)
    if not product:
        flash('Product not found', 'error')
        return redirect(url_for('products'))
    return render_template('product_detail.html', product=product)

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        subject = request.form['subject']
        message = request.form['message']
        
        # Here you would typically save to database or send email
        flash('Thank you for your message! We\'ll get back to you soon.', 'success')
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/terms')
def terms():
    return render_template('terms.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/cookies')
def cookies():
    return render_template('cookies.html')

@app.route(f'/{ADMIN_SECRET_PATH}/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash('Successfully logged in!', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('admin_login.html')

@app.route(f'/{ADMIN_SECRET_PATH}/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Successfully logged out', 'success')
    return redirect(url_for('home'))

@app.route(f'/{ADMIN_SECRET_PATH}/fetch-product', methods=['POST'])
@admin_required
def fetch_product_details():
    """Fetch product details from Amazon URL"""
    try:
        amazon_url = request.json.get('url')
        if not amazon_url:
            return jsonify({'error': 'No URL provided'}), 400
        
        # Set headers to mimic a browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-GB,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
        
        # Fetch the page
        response = requests.get(amazon_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract product details
        product_data = {}
        
        # Product Name
        title_elem = soup.find('span', {'id': 'productTitle'})
        if title_elem:
            product_data['name'] = title_elem.get_text().strip()
        
        # Price - try multiple selectors and get full price with decimals
        price = None
        
        # First try to get the complete price from a-offscreen (most reliable)
        price_elem = soup.find('span', {'class': 'a-offscreen'})
        if price_elem:
            price_text = price_elem.get_text().strip()
            price_match = re.search(r'£(\d+\.?\d*)', price_text)
            if price_match:
                price = f"£{price_match.group(1)}"
        
        # If not found, try combining whole and fraction parts
        if not price:
            whole_elem = soup.find('span', {'class': 'a-price-whole'})
            fraction_elem = soup.find('span', {'class': 'a-price-fraction'})
            
            if whole_elem:
                whole = whole_elem.get_text().strip().replace('.', '').replace(',', '')
                fraction = ''
                if fraction_elem:
                    fraction = fraction_elem.get_text().strip()
                price = f"£{whole}.{fraction}" if fraction else f"£{whole}.00"
        
        # Fallback to other price elements
        if not price:
            price_selectors = [
                ('span', {'id': 'priceblock_ourprice'}),
                ('span', {'id': 'priceblock_dealprice'}),
            ]
            
            for tag, attrs in price_selectors:
                price_elem = soup.find(tag, attrs)
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    price_match = re.search(r'£(\d+\.?\d*)', price_text)
                    if price_match:
                        price = f"£{price_match.group(1)}"
                        break
        
        if price:
            product_data['price'] = price
        
        # Rating
        rating_elem = soup.find('span', {'class': 'a-icon-alt'})
        if rating_elem:
            rating_text = rating_elem.get_text().strip()
            rating_match = re.search(r'(\d+\.?\d*)', rating_text)
            if rating_match:
                product_data['rating'] = float(rating_match.group(1))
        
        # Review Count
        review_elem = soup.find('span', {'id': 'acrCustomerReviewText'})
        if review_elem:
            review_text = review_elem.get_text().strip()
            review_match = re.search(r'([\d,]+)', review_text)
            if review_match:
                product_data['reviews'] = int(review_match.group(1).replace(',', ''))
        
        # Product Image - try to get the main image
        image = None
        # Try main image
        img_elem = soup.find('img', {'id': 'landingImage'})
        if not img_elem:
            img_elem = soup.find('img', {'class': 'a-dynamic-image'})
        if not img_elem:
            # Try image in script
            scripts = soup.find_all('script', {'type': 'text/javascript'})
            for script in scripts:
                if script.string and 'ImageBlockATF' in script.string:
                    # Try to extract image URL from JSON
                    match = re.search(r'"hiRes":"(https://[^"]+)"', script.string)
                    if match:
                        image = match.group(1)
                        break
        
        if img_elem and not image:
            image = img_elem.get('src') or img_elem.get('data-old-hires') or img_elem.get('data-a-dynamic-image')
            if image and image.startswith('data:'):
                # If it's a data URL, try to get from other attributes
                image = img_elem.get('data-old-hires')
        
        if image:
            # Clean up image URL - get high res version
            if isinstance(image, str) and 'images-amazon.com' in image:
                # Try to get larger version by modifying URL
                image = re.sub(r'\._.*?_\.', '.', image)
            product_data['image'] = image
        
        # Description - prioritize "About this item" bullet points
        description = None
        
        # Try to get feature bullets (About this item section) - most informative
        feature_bullets_div = soup.find('div', {'id': 'feature-bullets'})
        if feature_bullets_div:
            bullets = feature_bullets_div.find_all('span', {'class': 'a-list-item'})
            if bullets:
                # Extract and clean bullet points
                bullet_texts = []
                for bullet in bullets:
                    text = bullet.get_text().strip()
                    # Skip empty bullets and "About this item" header
                    if text and len(text) > 3 and 'about this item' not in text.lower():
                        # Remove extra whitespace and newlines
                        text = ' '.join(text.split())
                        bullet_texts.append(text)
                
                # Join bullets with proper formatting (up to 5 bullets)
                if bullet_texts:
                    description = ' • '.join(bullet_texts[:5])
        
        # Fallback to product description if feature bullets not found
        if not description:
            desc_elem = soup.find('div', {'id': 'productDescription'})
            if desc_elem:
                desc_text = desc_elem.get_text().strip()
                # Clean up the text
                desc_text = ' '.join(desc_text.split())
                description = desc_text[:300] if len(desc_text) > 300 else desc_text
        
        # Another fallback - try product description paragraph
        if not description:
            desc_para = soup.find('div', {'data-feature-name': 'productDescription'})
            if desc_para:
                desc_text = desc_para.get_text().strip()
                desc_text = ' '.join(desc_text.split())
                description = desc_text[:300] if len(desc_text) > 300 else desc_text
        
        if description:
            product_data['description'] = description
        
        # Auto-detect category based on product name and description
        category = detect_category(product_data.get('name', ''), product_data.get('description', ''))
        if category:
            product_data['category'] = category
        
        # If we got at least a name, return success
        if 'name' in product_data:
            return jsonify({'success': True, 'data': product_data})
        else:
            return jsonify({'error': 'Could not extract product details. Amazon may be blocking automated requests. Please enter details manually.'}), 400
            
    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Failed to fetch page: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': f'Error parsing product: {str(e)}'}), 400

@app.route(f'/{ADMIN_SECRET_PATH}')
@admin_required
def admin():
    products = get_products()
    return render_template('admin.html', products=products)

@app.route(f'/{ADMIN_SECRET_PATH}/add', methods=['POST'])
@admin_required
def admin_add_product():
    # Create new product
    product_data = {
        'name': request.form['name'],
        'price': request.form['price'],
        'rating': float(request.form['rating']),
        'reviews': int(request.form['reviews']),
        'image': request.form['image'],
        'description': request.form['description'],
        'category': request.form['category'],
        'amazon_link': request.form['amazon_link']
    }
    
    add_product(product_data)
    
    flash('Product added successfully!', 'success')
    return redirect(url_for('admin'))

@app.route(f'/{ADMIN_SECRET_PATH}/delete/<int:product_id>', methods=['POST'])
@admin_required
def admin_delete_product(product_id):
    delete_product(product_id)
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin'))

@app.route(f'/{ADMIN_SECRET_PATH}/bulk-import', methods=['GET', 'POST'])
@admin_required
def bulk_import():
    if request.method == 'POST':
        # Get selected products to import
        selected_products = request.form.getlist('selected_products')
        if selected_products:
            for base64_product in selected_products:
                # Decode base64 to get JSON string
                json_string = base64.b64decode(base64_product).decode('utf-8')
                product_data = json.loads(json_string)
                add_product(product_data)
            
            flash(f'Successfully imported {len(selected_products)} products!', 'success')
            return redirect(url_for('admin'))
    
    return render_template('bulk_import.html')

@app.route(f'/{ADMIN_SECRET_PATH}/extract-bulk', methods=['POST'])
@admin_required
def extract_bulk_products():
    """Extract multiple products from Amazon category page"""
    try:
        html_content = request.json.get('html')
        if not html_content:
            return jsonify({'error': 'No HTML content provided'}), 400
        
        # Parse HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Find all product containers
        products = []
        
        # Amazon uses different selectors for product listings - try them all
        
        # First try: Octopus card layout (category browse pages)
        product_containers = soup.find_all('li', {'class': 'octopus-pc-item'})
        layout_type = "octopus"
        
        if not product_containers:
            # Second try: Standard search results
            product_containers = soup.find_all('div', {'data-component-type': 's-search-result'})
            layout_type = "search"
        
        if not product_containers:
            product_containers = soup.find_all('div', {'data-asin': True, 'class': lambda x: x and 's-result-item' in x})
            layout_type = "search"
        
        if not product_containers:
            # Try finding by data-asin attribute (most reliable)
            product_containers = soup.find_all('div', attrs={'data-asin': True, 'data-index': True})
            layout_type = "search"
        
        if not product_containers:
            # Last resort - any div with data-asin
            product_containers = [div for div in soup.find_all('div', attrs={'data-asin': True}) if div.get('data-asin') and len(div.get('data-asin')) > 5]
            layout_type = "search"
        
        logging.info(f"Manual HTML extraction found {len(product_containers)} containers using {layout_type} layout")
        
        for container in product_containers[:20]:  # Limit to first 20 products
            try:
                product_data = {}
                
                # Extract based on layout type
                if layout_type == "octopus":
                    # Octopus layout extraction
                    
                    # Product Name - from title attribute or span
                    link_elem = container.find('a', {'class': 'octopus-pc-item-link'})
                    if link_elem and link_elem.get('title'):
                        product_data['name'] = link_elem.get('title').strip()
                    else:
                        title_elem = container.find('span', {'class': 'a-size-base a-color-base'})
                        if title_elem:
                            product_data['name'] = title_elem.get_text().strip()
                    
                    # Price - from a-offscreen
                    price_elem = container.find('span', {'class': 'a-offscreen'})
                    if price_elem:
                        price_text = price_elem.get_text().strip()
                        if '£' in price_text:
                            product_data['price'] = price_text
                    
                    # Rating - from star icon
                    rating_elem = container.find('i', {'class': lambda x: x and 'a-icon-star-mini' in x})
                    if rating_elem:
                        rating_span = rating_elem.find('span', {'class': 'a-icon-alt'})
                        if rating_span:
                            rating_text = rating_span.get_text().strip()
                            rating_match = re.search(r'(\d+\.?\d*)', rating_text)
                            if rating_match:
                                product_data['rating'] = float(rating_match.group(1))
                    
                    # Review count
                    if not 'rating' in product_data:
                        product_data['rating'] = 4.5
                    
                    review_spans = container.find_all('span', {'class': 'a-size-mini a-color-tertiary'})
                    for span in review_spans:
                        text = span.get_text().strip().replace(',', '')
                        if text.isdigit():
                            product_data['reviews'] = int(text)
                            break
                    
                    if 'reviews' not in product_data:
                        product_data['reviews'] = 100
                    
                    # Image
                    img_elem = container.find('img', {'class': 'octopus-pc-item-image'})
                    if img_elem:
                        img_url = img_elem.get('data-a-hires') or img_elem.get('src')
                        if img_url:
                            product_data['image'] = img_url
                    
                    # Amazon Link
                    if link_elem:
                        href = link_elem.get('href')
                        if href:
                            if href.startswith('/'):
                                product_data['amazon_link'] = f"https://www.amazon.co.uk{href}"
                            else:
                                product_data['amazon_link'] = href
                    
                    # Description (use name for now)
                    if 'name' in product_data:
                        product_data['description'] = product_data['name'][:200]
                
                else:
                    # Standard search layout extraction
                    # Product Name
                    title_elem = container.find('h2') or container.find('span', {'class': 'a-text-normal'})
                    if title_elem:
                        product_data['name'] = title_elem.get_text().strip()
                    
                    # Price
                    if 'price' not in product_data:
                        price_whole = container.find('span', {'class': 'a-price-whole'})
                        price_fraction = container.find('span', {'class': 'a-price-fraction'})
                        
                        if price_whole:
                            whole = price_whole.get_text().strip().replace('.', '')
                            fraction = price_fraction.get_text().strip() if price_fraction else '00'
                            product_data['price'] = f"£{whole}.{fraction}"
                    
                    # Rating
                    if 'rating' not in product_data:
                        rating_elem = container.find('span', {'class': 'a-icon-alt'})
                        if rating_elem:
                            rating_text = rating_elem.get_text().strip()
                            rating_match = re.search(r'(\d+\.?\d*)', rating_text)
                            if rating_match:
                                product_data['rating'] = float(rating_match.group(1))
                        else:
                            product_data['rating'] = 4.5  # Default
                    
                    # Review count
                    if 'reviews' not in product_data:
                        review_elem = container.find('span', {'class': 'a-size-base'})
                        if review_elem:
                            review_text = review_elem.get_text().strip()
                            review_match = re.search(r'([\d,]+)', review_text)
                            if review_match:
                                product_data['reviews'] = int(review_match.group(1).replace(',', ''))
                        
                        if 'reviews' not in product_data:
                            product_data['reviews'] = 100  # Default
                    
                    # Image
                    if 'image' not in product_data:
                        img_elem = container.find('img', {'class': 's-image'})
                        if img_elem:
                            img_url = img_elem.get('src')
                            # Try to get higher resolution
                            if img_url and '_AC_' in img_url:
                                img_url = re.sub(r'_AC_.*?_', '_AC_SL500_', img_url)
                            product_data['image'] = img_url
                    
                    # Amazon Link
                    if 'amazon_link' not in product_data:
                        link_elem = container.find('a', {'class': 'a-link-normal'})
                        if link_elem:
                            href = link_elem.get('href')
                            if href:
                                if href.startswith('/'):
                                    product_data['amazon_link'] = f"https://www.amazon.co.uk{href}"
                                else:
                                    product_data['amazon_link'] = href
                    
                    # Description (use product name for now)
                    if 'name' in product_data and 'description' not in product_data:
                        product_data['description'] = product_data['name'][:200]
                
                # Auto-detect category
                if 'name' in product_data and 'description' in product_data:
                    category = detect_category(product_data['name'], product_data['description'])
                    product_data['category'] = category or 'Car Accessories'
                
                # Only add if we have essential data
                if 'name' in product_data and 'amazon_link' in product_data and 'image' in product_data:
                    products.append(product_data)
                    
            except Exception as e:
                # Skip products that fail to parse
                continue
        
        if products:
            return jsonify({'success': True, 'products': products, 'count': len(products)})
        else:
            return jsonify({'error': 'No products found in HTML. Make sure you copied the full page source.'}), 400
            
    except Exception as e:
        return jsonify({'error': f'Error parsing products: {str(e)}'}), 400

@app.route(f'/{ADMIN_SECRET_PATH}/auto-scrape', methods=['POST'])
@admin_required
def auto_scrape_amazon():
    """Automatically scrape Amazon category page using browser automation"""
    try:
        amazon_url = request.json.get('url')
        if not amazon_url:
            return jsonify({'error': 'No URL provided'}), 400
        
        # Validate Amazon UK URL
        if 'amazon.co.uk' not in amazon_url:
            return jsonify({'error': 'Please provide a valid Amazon UK URL'}), 400
        
        # Run the async scraping function
        products = asyncio.run(scrape_amazon_category(amazon_url))
        
        if products:
            return jsonify({'success': True, 'products': products, 'count': len(products)})
        else:
            return jsonify({'error': 'No products found. Please check the URL and try again.'}), 400
            
    except Exception as e:
        logging.error(f"Auto-scrape error: {str(e)}")
        return jsonify({'error': f'Error scraping Amazon: {str(e)}'}), 400

async def scrape_amazon_category(url, max_products=20):
    """Scrape Amazon category page using Playwright"""
    products = []
    
    try:
        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                viewport={'width': 1920, 'height': 1080},
                locale='en-GB',
                timezone_id='Europe/London'
            )
            page = await context.new_page()
            
            # Navigate to Amazon category page
            await page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            # Wait a bit for JavaScript to render
            await asyncio.sleep(2)
            
            # Try multiple selectors - Amazon uses different ones
            selectors_to_try = [
                '[data-component-type="s-search-result"]',
                'div.s-result-item[data-asin]',
                'div[data-component-type="s-search-result"]',
                '.s-result-item',
                '[cel_widget_id*="MAIN-SEARCH_RESULTS"]'
            ]
            
            selector_found = None
            for selector in selectors_to_try:
                try:
                    await page.wait_for_selector(selector, timeout=5000)
                    selector_found = selector
                    logging.info(f"Found products with selector: {selector}")
                    break
                except:
                    continue
            
            if not selector_found:
                # If no selector works, just wait and get content
                logging.warning("No standard selector found, using page content")
                await asyncio.sleep(3)
            
            # Scroll to load more products
            for _ in range(3):
                await page.evaluate('window.scrollBy(0, window.innerHeight)')
                await asyncio.sleep(0.5)
            
            # Get page content
            content = await page.content()
            
            # Debug: Save screenshot and HTML for troubleshooting
            try:
                await page.screenshot(path='debug_screenshot.png')
                with open('debug_page.html', 'w', encoding='utf-8') as f:
                    f.write(content)
                logging.info("Debug files saved: debug_screenshot.png and debug_page.html")
            except:
                pass
            
            # Close browser
            await browser.close()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(content, 'html.parser')
            
            # Find all product containers - try multiple methods
            product_containers = soup.find_all('div', {'data-component-type': 's-search-result'})
            
            # Fallback: Try other selectors
            if not product_containers:
                product_containers = soup.find_all('div', {'data-asin': True, 'class': lambda x: x and 's-result-item' in x})
            
            if not product_containers:
                product_containers = soup.find_all('div', attrs={'data-asin': True})
            
            logging.info(f"Found {len(product_containers)} product containers")
            
            for container in product_containers[:max_products]:
                try:
                    product_data = {}
                    
                    # Product Name - try multiple selectors
                    title_elem = container.find('h2')
                    if not title_elem:
                        title_elem = container.find('span', {'class': 'a-size-medium'})
                    if not title_elem:
                        title_elem = container.find('span', {'class': 'a-size-base-plus'})
                    if not title_elem:
                        title_elem = container.find('a', {'class': 'a-link-normal'})
                    
                    if title_elem:
                        # Get text from element or its children
                        name_text = title_elem.get_text().strip()
                        if name_text and len(name_text) > 5:
                            product_data['name'] = name_text
                    
                    # Price - try multiple methods
                    price = None
                    
                    # Method 1: Try a-offscreen (most reliable)
                    price_elem = container.find('span', {'class': 'a-offscreen'})
                    if price_elem:
                        price_text = price_elem.get_text().strip()
                        price_match = re.search(r'£(\d+\.?\d*)', price_text)
                        if price_match:
                            price = f"£{price_match.group(1)}"
                    
                    # Method 2: Try whole and fraction
                    if not price:
                        price_whole = container.find('span', {'class': 'a-price-whole'})
                        price_fraction = container.find('span', {'class': 'a-price-fraction'})
                        
                        if price_whole:
                            whole = price_whole.get_text().strip().replace('.', '').replace(',', '')
                            fraction = price_fraction.get_text().strip() if price_fraction else '00'
                            price = f"£{whole}.{fraction}"
                    
                    if price:
                        product_data['price'] = price
                    
                    # Rating
                    rating_elem = container.find('span', {'class': 'a-icon-alt'})
                    if rating_elem:
                        rating_text = rating_elem.get_text().strip()
                        rating_match = re.search(r'(\d+\.?\d*)', rating_text)
                        if rating_match:
                            product_data['rating'] = float(rating_match.group(1))
                    
                    if 'rating' not in product_data:
                        product_data['rating'] = 4.5  # Default
                    
                    # Review count
                    review_elem = container.find('span', {'class': 'a-size-base', 'dir': 'auto'})
                    if review_elem:
                        review_text = review_elem.get_text().strip()
                        review_match = re.search(r'([\d,]+)', review_text)
                        if review_match:
                            product_data['reviews'] = int(review_match.group(1).replace(',', ''))
                    
                    if 'reviews' not in product_data:
                        product_data['reviews'] = 100  # Default
                    
                    # Image
                    img_elem = container.find('img', {'class': 's-image'})
                    if img_elem:
                        img_url = img_elem.get('src')
                        # Try to get higher resolution
                        if img_url:
                            if '_AC_' in img_url:
                                img_url = re.sub(r'_AC_.*?_', '_AC_SL500_', img_url)
                            elif 'SS' in img_url:
                                img_url = re.sub(r'_SS\d+_', '_SS500_', img_url)
                            product_data['image'] = img_url
                    
                    # Amazon Link
                    link_elem = container.find('a', {'class': 'a-link-normal s-no-outline'})
                    if not link_elem:
                        link_elem = container.find('a', {'class': 'a-link-normal s-underline-text'})
                    if not link_elem:
                        link_elem = container.find('a', href=re.compile(r'/dp/'))
                    
                    if link_elem:
                        href = link_elem.get('href')
                        if href:
                            if href.startswith('/'):
                                product_data['amazon_link'] = f"https://www.amazon.co.uk{href}"
                            elif not href.startswith('http'):
                                product_data['amazon_link'] = f"https://www.amazon.co.uk/{href}"
                            else:
                                product_data['amazon_link'] = href
                    
                    # Description (use product name for now, or extract from bullets)
                    if 'name' in product_data:
                        # Try to get description from details
                        desc_elem = container.find('div', {'class': 'a-section a-spacing-none'})
                        if desc_elem:
                            desc_text = desc_elem.get_text().strip()
                            if desc_text and len(desc_text) > 10:
                                product_data['description'] = ' '.join(desc_text.split())[:300]
                        
                        # Fallback to name
                        if 'description' not in product_data:
                            product_data['description'] = product_data['name'][:200]
                    
                    # Auto-detect category
                    if 'name' in product_data and 'description' in product_data:
                        category = detect_category(product_data['name'], product_data['description'])
                        product_data['category'] = category or 'Car Accessories'
                    
                    # Only add if we have essential data
                    if all(k in product_data for k in ['name', 'amazon_link', 'image', 'price']):
                        products.append(product_data)
                        
                except Exception as e:
                    logging.error(f"Error parsing individual product: {str(e)}")
                    continue
            
    except Exception as e:
        logging.error(f"Playwright error: {str(e)}")
        raise
    
    return products

@app.route('/debug')
def debug():
    products = get_products()
    return {
        'total_products': get_products_count(),
        'products': products,
        'database': DATABASE_FILE
    }

if __name__ == '__main__':
    app.run(debug=True, port=8124)
