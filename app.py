from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from functools import wraps
import requests
from bs4 import BeautifulSoup
import re

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')

# Admin credentials from .env
ADMIN_USERNAME = os.getenv('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'admin')
ADMIN_SECRET_PATH = os.getenv('ADMIN_SECRET_PATH', 'admin')

# Products JSON file path
PRODUCTS_FILE = 'products.json'

# Load products from JSON file
def load_products():
    if os.path.exists(PRODUCTS_FILE):
        with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

# Save products to JSON file
def save_products(products):
    with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(products, f, indent=2, ensure_ascii=False)

# Get products (load from file)
def get_products():
    return load_products()

# Admin authentication decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash('Please log in to access the admin panel', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

tech_products = get_products()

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
    products = get_products()
    product = next((p for p in products if p['id'] == product_id), None)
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
    products = get_products()
    
    # Get the next ID
    next_id = max([p['id'] for p in products], default=0) + 1
    
    # Create new product
    new_product = {
        'id': next_id,
        'name': request.form['name'],
        'price': request.form['price'],
        'rating': float(request.form['rating']),
        'reviews': int(request.form['reviews']),
        'image': request.form['image'],
        'description': request.form['description'],
        'category': request.form['category'],
        'amazon_link': request.form['amazon_link']
    }
    
    products.append(new_product)
    save_products(products)
    
    flash('Product added successfully!', 'success')
    return redirect(url_for('admin'))

@app.route(f'/{ADMIN_SECRET_PATH}/delete/<int:product_id>', methods=['POST'])
@admin_required
def admin_delete_product(product_id):
    products = get_products()
    products = [p for p in products if p['id'] != product_id]
    save_products(products)
    
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin'))

@app.route('/debug')
def debug():
    products = get_products()
    return {
        'total_products': len(products),
        'products': products
    }

if __name__ == '__main__':
    app.run(debug=True, port=8124)
