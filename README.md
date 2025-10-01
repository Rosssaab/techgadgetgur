# TechGadgetGuruUk 🚀

A modern, professional affiliate marketing website for tech gadgets with an intelligent admin panel and automated product management.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-2.3.3-green.svg)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

### 🎯 Frontend
- **Modern Responsive Design** - Mobile-first Bootstrap 5 interface
- **Product Catalog** - Filterable product listings by category
- **Product Detail Pages** - Professional layout with ratings and reviews
- **SEO Optimized** - Meta tags and structured data ready

### 🔐 Secure Admin Panel
- **Secret Admin URL** - Customizable hidden admin path
- **Password Protected** - Session-based authentication
- **Product Management** - Add, edit, and delete products easily
- **Credentials in .env** - Secure configuration management

### 🤖 Auto-Fetch Technology
- **Automatic Product Import** - Paste Amazon URL and auto-extract:
  - Product name
  - Full price (including decimals)
  - Product rating
  - Number of reviews
  - High-resolution product images
  - Detailed descriptions with bullet points
- **Smart Category Detection** - AI-powered category suggestions
- **Formatted Descriptions** - Beautiful bullet-point displays

### 📦 Product Features
- **Real Amazon Products** - Direct integration with Amazon UK
- **Persistent Storage** - JSON-based product database
- **Multiple Categories** - Car Accessories, Electronics, Audio, Gaming, etc.
- **Rating & Review Display** - Show customer feedback
- **Buy Buttons** - Direct Amazon affiliate links

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/Rosssaab/techgadgetgur.git
cd techgadgetgur
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables**

Create a `.env` file in the project root:
```env
ADMIN_USERNAME=your_admin_username
ADMIN_PASSWORD=your_strong_password
ADMIN_SECRET_PATH=your-secret-admin-url-123
SECRET_KEY=your-secret-key-here
```

**Important:** Change these values to your own secure credentials!

4. **Run the application**
```bash
python app.py
```

5. **Access the site**
- **Public Site:** http://localhost:8124
- **Admin Panel:** http://localhost:8124/your-secret-admin-url-123/login

## 📋 How to Add Products

1. Go to your admin panel (secret URL)
2. Log in with your credentials
3. Paste an Amazon UK product URL
4. Click **"Auto-Fetch"** - the form fills automatically!
5. Review the details (category is auto-detected)
6. Click **"Add Product"**

### Getting Product Images
- Right-click on the Amazon product image
- Select "Copy image address"
- The Auto-Fetch feature handles this automatically!

## 🗂️ Project Structure

```
techgadgetgur/
├── app.py                  # Main Flask application
├── products.json           # Product database (auto-generated)
├── requirements.txt        # Python dependencies
├── .env                   # Environment variables (create this)
├── .gitignore            # Git ignore rules
├── templates/            # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── products.html
│   ├── product_detail.html
│   ├── admin.html
│   ├── admin_login.html
│   ├── contact.html
│   ├── privacy.html
│   ├── terms.html
│   └── cookies.html
└── static/              # Static assets
    ├── css/
    │   └── style.css
    └── js/
        └── main.js
```

## 🔧 Configuration

### Admin Settings (.env)
- `ADMIN_USERNAME` - Your admin username
- `ADMIN_PASSWORD` - Your admin password
- `ADMIN_SECRET_PATH` - Custom admin URL path (e.g., "my-secret-panel-abc123")
- `SECRET_KEY` - Flask secret key for sessions

### Categories
The system supports automatic detection for:
- Car Accessories
- Electronics
- Audio
- Accessories
- Smart Home
- Computer Accessories
- Gaming
- Phone Accessories

## 🛡️ Security Features

- ✅ Secret admin URL (not /admin)
- ✅ Password-protected admin panel
- ✅ Session-based authentication
- ✅ Environment variables for credentials
- ✅ .gitignore for sensitive files
- ✅ Input validation and sanitization

## 🚧 Roadmap

- [ ] Amazon Product Advertising API integration
- [ ] User comments and reviews
- [ ] Product comparison feature
- [ ] Email notifications for new products
- [ ] Advanced analytics dashboard
- [ ] Multi-language support

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

## 👨‍💻 Author

**Ross**
- GitHub: [@Rosssaab](https://github.com/Rosssaab)

## 🙏 Acknowledgments

- Built with Flask and Bootstrap
- Product data from Amazon UK
- Beautiful Icons by Bootstrap Icons

---

**Note:** This is an affiliate marketing website. Ensure you comply with Amazon Associates terms and conditions before going live.
