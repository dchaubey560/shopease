# ShopEase — Enhanced E-Commerce Project
### BCA Major Project 2024 | Flask + Vanilla JS

---

## 🚀 Features Added / Enhanced

### Frontend
- ✅ **Live Search Dropdown** — real-time product suggestions as you type in navbar
- ✅ **Wishlist System** — add/remove items, persisted in localStorage, badge count
- ✅ **Recently Viewed** — tracks last 10 products, shows on homepage
- ✅ **Deal of the Day** — live countdown timer that persists across refresh
- ✅ **Coupon Codes** — SAVE10, FLAT100, WELCOME (cart page)
- ✅ **Product Tabs** — Description / Specifications / Reviews on detail page
- ✅ **Image Zoom** — hover to zoom on product detail page
- ✅ **Grid / List View Toggle** — products page, preference saved
- ✅ **Password Strength Meter** — on register page
- ✅ **Price Range Slider** — filter by max price
- ✅ **Rating Filter** — filter by minimum rating
- ✅ **Back to Top Button** — appears on scroll
- ✅ **Ticker / Announcement Bar** — scrolling offers banner
- ✅ **Testimonials Section** — on homepage
- ✅ **Newsletter Subscription** — on homepage
- ✅ **Trust Badges** — cart and checkout pages
- ✅ **Toast Notifications** — for add to cart, wishlist, coupon etc.
- ✅ **Scroll Reveal Animations** — product cards animate in on scroll
- ✅ **Navbar Scroll Effect** — glass effect on scroll
- ✅ **Mobile Responsive** — full mobile menu with inline search
- ✅ **Admin: Live Table Search** — search products in admin table
- ✅ **Admin: Export Orders CSV** — one-click CSV download
- ✅ **Admin: Discount Calculator** — shows % discount while filling form
- ✅ **Admin: File Size Validation** — max 5MB image upload

### Backend (app.py)
- ✅ **Price Range Filter** — `?max_price=5000`
- ✅ **Rating Filter** — `?min_rating=4.5`
- ✅ **Full-text Search** — searches name + category + description
- ✅ **API Endpoints** — `/api/products`, `/api/search`, `/api/orders`
- ✅ **Error Handlers** — 404, 413 (file too large)
- ✅ **Input Validation** — all form fields validated server-side
- ✅ **Wishlist Page** — `/wishlist` route
- ✅ **Session-aware Login** — redirect to `?next=` after login

---

## 📁 Project Structure

```
shopease/
├── app.py                  ← Flask application
├── requirements.txt
├── data/
│   ├── products.json       ← auto-seeded on first run
│   ├── orders.json         ← created on first order
│   └── users.json          ← created on first register
├── static/
│   ├── css/
│   │   └── style.css       ← complete design system
│   ├── js/
│   │   └── main.js         ← cart, wishlist, search, toast
│   └── images/
│       └── products/       ← uploaded product images
└── templates/
    ├── base.html           ← navbar, footer, ticker
    ├── index.html          ← hero, stats, categories, deals, testimonials
    ├── products.html       ← shop with filters, search, view toggle
    ├── product_detail.html ← detail with zoom, tabs, recently viewed
    ├── cart.html           ← cart with coupon codes
    ├── checkout.html       ← checkout with payment options
    ├── order_success.html  ← order confirmation
    ├── wishlist.html       ← wishlist page
    ├── login.html          ← login with show/hide password
    ├── register.html       ← register with strength meter
    └── admin.html          ← admin dashboard
```

---

## ⚙️ Setup & Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
python app.py

# 3. Open in browser
http://localhost:5000
```

---

## 🎯 API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/products` | GET | All products (supports `?q=` and `?category=`) |
| `/api/products/<pid>` | GET | Single product by ID |
| `/api/search?q=...` | GET | Search suggestions (autocomplete) |
| `/api/orders` | GET | All orders |

---

## 🎟️ Coupon Codes

| Code | Discount |
|---|---|
| `SAVE10` | 10% off |
| `FLAT100` | ₹100 flat off |
| `WELCOME` | 15% off |

---

## 🛠️ Tech Stack
- **Backend**: Python 3.x + Flask
- **Frontend**: HTML5 + CSS3 + Vanilla JavaScript
- **Storage**: JSON files (no database needed)
- **Fonts**: Syne + DM Sans (Google Fonts)
- **Icons**: Font Awesome 6.5
- **Images**: Unsplash (CDN)
