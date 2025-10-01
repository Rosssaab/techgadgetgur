# Admin Panel Setup Instructions

## 🔐 Setting Up Your Secure Admin Panel

### Step 1: Create Your `.env` File

1. Copy the `.env.example` file to create a new `.env` file:
   ```bash
   copy .env.example .env
   ```

2. Open `.env` and customize your credentials:
   ```
   ADMIN_USERNAME=your_username_here
   ADMIN_PASSWORD=your_strong_password_here
   ADMIN_SECRET_PATH=your-secret-admin-url-123
   ```

   **Important:** 
   - Choose a strong password
   - Change the `ADMIN_SECRET_PATH` to something unique and hard to guess
   - Never commit the `.env` file to git (it's already in .gitignore)

### Step 2: Install Dependencies

```bash
pip install python-dotenv
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

### Step 3: Access Your Admin Panel

Your secret admin URL will be:
```
http://localhost:8124/your-secret-admin-url-123/login
```

Replace `your-secret-admin-url-123` with whatever you set in `ADMIN_SECRET_PATH`

### Default Credentials (if you didn't create .env yet):
- **Username:** admin
- **Password:** admin

## 📝 How to Add Products

1. Go to your secret admin login URL
2. Log in with your credentials
3. Fill in the product form:
   - **Product Name:** Copy from Amazon
   - **Price:** Copy from Amazon (e.g., £12.99)
   - **Category:** Select appropriate category
   - **Rating & Reviews:** Copy from Amazon
   - **Amazon Link:** Paste the full Amazon product URL
   - **Image URL:** 
     - Go to the Amazon product page
     - Right-click on the main product image
     - Select "Copy image address"
     - Paste it in the Image URL field
   - **Description:** Copy or write product description

4. Click "Add Product"

## 🔒 Security Features

- ✅ Secret admin URL (not /admin)
- ✅ Username/password authentication
- ✅ Session-based login
- ✅ Credentials stored in .env (not in code)
- ✅ Login required for all admin actions

## 📌 Important URLs

- **Public Site:** http://localhost:8124
- **Admin Login:** http://localhost:8124/[your-secret-path]/login
- **Admin Logout:** http://localhost:8124/[your-secret-path]/logout

## 🎯 Tips

- Keep your `.env` file secure and never share it
- Change the default credentials immediately
- Choose a random, hard-to-guess admin URL path
- Products are saved in `products.json` automatically

