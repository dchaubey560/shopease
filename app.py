"""
ShopEase — Enhanced Flask E-Commerce App
BCA Major Project 2024
Features: Products, Cart, Wishlist, Orders, Admin, Live Search API, Coupons,
          TXT File Manager (upload, view, edit, download, delete, bulk import)
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory, Response
import json, os, uuid, shutil, datetime, csv, io
from werkzeug.utils import secure_filename
from functools import wraps

app = Flask(__name__)
app.secret_key = "shopease_bca_project_2024_secure_key"

# ── Paths ──────────────────────────────────────────────
BASE        = os.path.dirname(__file__)
DATA_DIR    = os.path.join(BASE, "data")
UPLOAD_DIR  = os.path.join(BASE, "static", "images", "products")
TXT_DIR     = os.path.join(BASE, "data", "txt_files")   # ← TXT storage folder
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(DATA_DIR,   exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(TXT_DIR,    exist_ok=True)

# ── JSON helpers ───────────────────────────────────────
def read_json(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def write_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

# ── TXT File helpers ───────────────────────────────────
def list_txt_files():
    """Return metadata list of all .txt files in TXT_DIR."""
    files = []
    for fname in sorted(os.listdir(TXT_DIR)):
        if fname.endswith(".txt"):
            fpath = os.path.join(TXT_DIR, fname)
            stat  = os.stat(fpath)
            files.append({
                "name":     fname,
                "size":     stat.st_size,
                "size_kb":  round(stat.st_size / 1024, 2),
                "lines":    _count_lines(fpath),
                "modified": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%d %b %Y, %I:%M %p"),
            })
    return files

def _count_lines(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return sum(1 for _ in f)
    except Exception:
        return 0

def read_txt(filename):
    path = os.path.join(TXT_DIR, filename)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()

def write_txt(filename, content):
    path = os.path.join(TXT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def safe_txt_name(name):
    """Sanitize filename — keep only safe chars, force .txt extension."""
    name = secure_filename(name)
    if not name.endswith(".txt"):
        name = name.rsplit(".", 1)[0] + ".txt" if "." in name else name + ".txt"
    return name or "file.txt"

def parse_txt_products(content):
    """
    Parse a plain-text product list into product dicts.
    Supported formats:

    Format A — pipe-separated (one product per line):
        Name | Price | Original | Category | Description | Stock | Rating
        e.g.: Wireless Mouse | 499 | 999 | Electronics | Compact optical mouse | 50 | 4.3

    Format B — key:value blocks (blank-line separated):
        name: Wireless Mouse
        price: 499
        original_price: 999
        category: Electronics
        description: Compact optical mouse
        stock: 50
        rating: 4.3

    Returns list of product dicts and a list of error strings.
    """
    products, errors = [], []
    lines = content.strip().splitlines()

    # Detect format by first non-comment, non-blank line
    first = next((l.strip() for l in lines if l.strip() and not l.startswith("#")), "")
    
    if "|" in first:
        # ── Format A: pipe-separated ──
        for i, line in enumerate(lines, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Skip header/separator rows
            if line.lower().startswith("name") or set(line.replace("|","").replace(" ","")).issubset({"-","=","─"}):
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) < 4:
                errors.append(f"Line {i}: Need at least Name|Price|Category|Description — skipped.")
                continue
            try:
                name  = parts[0]
                price = int(float(parts[1]))
                orig  = int(float(parts[2])) if len(parts) > 2 and parts[2] else price
                cat   = parts[3] if len(parts) > 3 else "Electronics"
                desc  = parts[4] if len(parts) > 4 else name
                stock = int(parts[5]) if len(parts) > 5 and parts[5] else 50
                rating= float(parts[6]) if len(parts) > 6 and parts[6] else 4.0
                products.append(_make_product(name, price, orig, cat, desc, stock, rating))
            except (ValueError, IndexError) as e:
                errors.append(f"Line {i}: Parse error — {e}")

    else:
        # ── Format B: key:value blocks ──
        blocks = "\n".join(lines).split("\n\n")
        for bi, block in enumerate(blocks, 1):
            block = block.strip()
            if not block or block.startswith("#"):
                continue
            d = {}
            for line in block.splitlines():
                line = line.strip()
                if ":" in line and not line.startswith("#"):
                    key, _, val = line.partition(":")
                    d[key.strip().lower().replace(" ", "_")] = val.strip()
            if not d.get("name"):
                continue
            try:
                products.append(_make_product(
                    name   = d.get("name", "Unknown"),
                    price  = int(float(d.get("price", 0))),
                    orig   = int(float(d.get("original_price", d.get("mrp", d.get("price", 0))))),
                    cat    = d.get("category", "Electronics"),
                    desc   = d.get("description", d.get("desc", "")),
                    stock  = int(d.get("stock", 50)),
                    rating = float(d.get("rating", 4.0)),
                ))
            except (ValueError, KeyError) as e:
                errors.append(f"Block {bi}: Parse error — {e}")

    return products, errors

def _make_product(name, price, orig, cat, desc, stock, rating):
    return {
        "id":             "P" + str(uuid.uuid4())[:4].upper(),
        "name":           name,
        "price":          max(1, price),
        "original_price": max(price, orig),
        "category":       cat if cat in ("Electronics", "Fashion", "Home & Kitchen") else "Electronics",
        "description":    desc or name,
        "image":          "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400",
        "stock":          max(0, stock),
        "rating":         min(5.0, max(1.0, rating)),
        "reviews":        0,
    }

def export_products_txt(products):
    """Export product list as pipe-separated .txt content."""
    lines = ["# ShopEase Product Export", "# Format: Name | Price | Original | Category | Description | Stock | Rating", ""]
    lines.append("Name | Price | Original | Category | Description | Stock | Rating")
    lines.append("-" * 80)
    for p in products:
        lines.append(f"{p['name']} | {p['price']} | {p['original_price']} | {p['category']} | {p.get('description','')} | {p['stock']} | {p['rating']}")
    return "\n".join(lines)

def export_orders_txt(orders):
    """Export orders as a formatted .txt report."""
    lines = ["=" * 60, "  ShopEase — Orders Report", f"  Generated: {datetime.datetime.now().strftime('%d %b %Y %I:%M %p')}", "=" * 60, ""]
    total_rev = 0
    for o in orders:
        try:
            rev = float(o.get("total", 0))
        except (ValueError, TypeError):
            rev = 0
        total_rev += rev
        lines += [
            f"Order #: {o.get('id','-')}",
            f"Customer: {o.get('name','-')} | Phone: {o.get('phone','-')}",
            f"Address:  {o.get('address','-')}",
            f"Payment:  {o.get('payment','-')} | Status: {o.get('status','-')}",
            f"Total:    ₹{o.get('total',0)}",
            "-" * 40,
        ]
    lines += ["", f"TOTAL REVENUE: ₹{total_rev:.0f}", f"TOTAL ORDERS:  {len(orders)}", "=" * 60]
    return "\n".join(lines)

# ── Seed products ─────────────────────────────────────
def seed_products():
    if read_json("products.json"):
        return
    products = [
        {"id":"P001","name":"Wireless Earbuds Pro","price":1499,"original_price":2999,"category":"Electronics","description":"Crystal-clear sound with active noise cancellation, 24hr battery life, IPX5 water resistant. Comes with a sleek charging case.","image":"https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=400","stock":30,"rating":4.5,"reviews":128},
        {"id":"P002","name":"Slim Laptop Backpack","price":899,"original_price":1499,"category":"Fashion","description":"Water-resistant nylon build with USB charging port, anti-theft hidden pocket, fits up to 15.6\" laptops comfortably.","image":"https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=400","stock":45,"rating":4.3,"reviews":87},
        {"id":"P003","name":"Smart LED Desk Lamp","price":649,"original_price":999,"category":"Home & Kitchen","description":"Touch-controlled LED lamp with 5 brightness levels, 3 colour temperatures, and a USB charging port. Eye-care technology.","image":"https://images.unsplash.com/photo-1534073828943-f801091bb18c?w=400","stock":20,"rating":4.6,"reviews":54},
        {"id":"P004","name":"Running Sneakers","price":1999,"original_price":3499,"category":"Fashion","description":"Lightweight EVA foam sole with breathable mesh upper, anti-slip rubber grip, and cushioned insole for all-day comfort.","image":"https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400","stock":60,"rating":4.7,"reviews":210},
        {"id":"P005","name":"Stainless Steel Mixer","price":2499,"original_price":3999,"category":"Home & Kitchen","description":"700W powerful motor with 3-speed settings, overload protection, and a 1.5L stainless steel jar. 2-year warranty.","image":"https://images.unsplash.com/photo-1585515320310-259814833e62?w=400","stock":15,"rating":4.4,"reviews":66},
        {"id":"P006","name":"Smartphone 5G","price":12999,"original_price":18999,"category":"Electronics","description":"6.5\" AMOLED display, 108MP triple camera system, 5000mAh battery, 128GB internal storage, 5G connectivity.","image":"https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=400","stock":25,"rating":4.8,"reviews":342},
        {"id":"P007","name":"Cotton Casual T-Shirt","price":349,"original_price":599,"category":"Fashion","description":"100% premium combed cotton, pre-shrunk, available in 8 vibrant colours. Unisex relaxed fit for everyday comfort.","image":"https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400","stock":100,"rating":4.2,"reviews":175},
        {"id":"P008","name":"Wooden Bookshelf","price":3499,"original_price":5499,"category":"Home & Kitchen","description":"5-tier solid engineered wood bookshelf with easy tool-free assembly. Holds up to 50kg. Minimalist oak finish.","image":"https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=400","stock":8,"rating":4.5,"reviews":43},
        {"id":"P009","name":"Bluetooth Speaker","price":1299,"original_price":2199,"category":"Electronics","description":"360° immersive sound, IPX7 fully waterproof, 12hr playtime, built-in mic for calls, pairs with 2 devices simultaneously.","image":"https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=400","stock":35,"rating":4.6,"reviews":99},
        {"id":"P010","name":"Leather Handbag","price":2199,"original_price":3799,"category":"Fashion","description":"Genuine top-grain leather with spacious main compartment, 3 pockets, gold-tone hardware, and a detachable shoulder strap.","image":"https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=400","stock":22,"rating":4.4,"reviews":61},
        {"id":"P011","name":"Smart Watch Series 5","price":4999,"original_price":7999,"category":"Electronics","description":"1.4\" AMOLED always-on display, heart rate & SpO2 monitor, 14-day battery, 100+ watch faces, IP68 waterproof.","image":"https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=400","stock":18,"rating":4.6,"reviews":156},
        {"id":"P012","name":"Air Purifier Pro","price":6499,"original_price":9999,"category":"Home & Kitchen","description":"True HEPA H13 filter removes 99.97% of dust, allergens & PM2.5. 360° air intake, quiet sleep mode, covers 400 sq ft.","image":"https://images.unsplash.com/photo-1585771724684-38269d6639fd?w=400","stock":12,"rating":4.7,"reviews":78},
    ]
    write_json("products.json", products)

seed_products()

# ── Custom template filters ───────────────────────────
@app.template_filter("min")
def min_filter(value, other):
    return min(value, other)

# ── Context processor ─────────────────────────────────
@app.context_processor
def inject_globals():
    return {"current_year": 2024}

# ══════════════════════════════════════════
# ROUTES
# ══════════════════════════════════════════

@app.route("/")
def index():
    products = read_json("products.json")
    featured = products[:8]
    return render_template("index.html", featured=featured)


@app.route("/products")
def products():
    items       = read_json("products.json")
    query       = request.args.get("q", "").strip().lower()
    category    = request.args.get("category", "All")
    sort        = request.args.get("sort", "default")
    max_price   = request.args.get("max_price", type=int)
    min_rating  = request.args.get("min_rating", 0, type=float)

    # Filters
    if query:
        items = [p for p in items if
                 query in p["name"].lower() or
                 query in p.get("category", "").lower() or
                 query in p.get("description", "").lower()]

    if category != "All":
        items = [p for p in items if p["category"] == category]

    if max_price:
        items = [p for p in items if p["price"] <= max_price]

    if min_rating > 0:
        items = [p for p in items if p.get("rating", 0) >= min_rating]

    # Sort
    if sort == "low":
        items.sort(key=lambda x: x["price"])
    elif sort == "high":
        items.sort(key=lambda x: x["price"], reverse=True)
    elif sort == "rating":
        items.sort(key=lambda x: x.get("rating", 0), reverse=True)

    categories = ["All", "Electronics", "Fashion", "Home & Kitchen"]
    return render_template("products.html", products=items, categories=categories,
                           selected_cat=category, query=query, sort=sort,
                           max_price=max_price, min_rating=min_rating)


@app.route("/product/<pid>")
def product_detail(pid):
    products = read_json("products.json")
    product  = next((p for p in products if p["id"] == pid), None)
    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("products"))
    return render_template("product_detail.html", product=product)


@app.route("/cart")
def cart():
    return render_template("cart.html")


@app.route("/wishlist")
def wishlist():
    return render_template("wishlist.html")


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    if request.method == "POST":
        orders = read_json("orders.json")
        cart_data = request.form.get("cart_data", "[]")
        try:
            cart_items = json.loads(cart_data)
        except json.JSONDecodeError:
            cart_items = []

        order = {
            "id":      "ORD" + str(uuid.uuid4())[:6].upper(),
            "user":    session.get("user", "guest"),
            "name":    request.form.get("name", "").strip(),
            "phone":   request.form.get("phone", "").strip(),
            "address": request.form.get("address", "").strip(),
            "items":   cart_items,
            "total":   request.form.get("total", "0"),
            "payment": request.form.get("payment", "COD"),
            "status":  "Confirmed"
        }
        orders.append(order)
        write_json("orders.json", orders)
        return render_template("order_success.html", order=order)

    return render_template("checkout.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("index"))
    if request.method == "POST":
        users    = read_json("users.json")
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user     = next((u for u in users
                         if u["email"].lower() == email and u["password"] == password), None)
        if user:
            session["user"]  = user["email"]
            session["uname"] = user["name"]
            flash(f"Welcome back, {user['name']}! 🎉", "success")
            next_url = request.args.get("next", url_for("index"))
            return redirect(next_url)
        flash("Invalid email or password. Please try again.", "error")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user"):
        return redirect(url_for("index"))
    if request.method == "POST":
        users    = read_json("users.json")
        name     = request.form.get("name", "").strip()
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif any(u["email"].lower() == email for u in users):
            flash("That email is already registered. Please login.", "error")
        else:
            users.append({"name": name, "email": email, "password": password})
            write_json("users.json", users)
            flash(f"Account created for {name}! Please login. 🎉", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully. See you soon!", "success")
    return redirect(url_for("index"))


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        products = read_json("products.json")
        image_url = "https://via.placeholder.com/400x400?text=Product"

        if "image" in request.files:
            file = request.files["image"]
            if file and file.filename and allowed_file(file.filename):
                ext            = file.filename.rsplit(".", 1)[1].lower()
                img_name       = str(uuid.uuid4())[:8] + "." + ext
                save_path      = os.path.join(UPLOAD_DIR, img_name)
                file.save(save_path)
                image_url = "/static/images/products/" + img_name

        try:
            price    = int(request.form.get("price", 0))
            orig     = int(request.form.get("original_price", 0)) or price
            stock    = int(request.form.get("stock", 0))
            rating   = float(request.form.get("rating", 4.0))
        except ValueError:
            flash("Invalid number values provided.", "error")
            return redirect(url_for("admin"))

        new_product = {
            "id":             "P" + str(uuid.uuid4())[:4].upper(),
            "name":           request.form.get("name", "").strip(),
            "price":          price,
            "original_price": max(orig, price),
            "category":       request.form.get("category", "Electronics"),
            "description":    request.form.get("description", "").strip(),
            "image":          image_url,
            "stock":          stock,
            "rating":         min(5.0, max(1.0, rating)),
            "reviews":        0
        }
        products.append(new_product)
        write_json("products.json", products)
        flash(f"✅ Product '{new_product['name']}' added successfully!", "success")
        return redirect(url_for("admin"))

    products = read_json("products.json")
    orders   = read_json("orders.json")
    return render_template("admin.html", products=products, orders=orders)


# ══════════════════════════════════════════
# API ENDPOINTS
# ══════════════════════════════════════════

@app.route("/api/products")
def api_products():
    """JSON API: all products — used by live search dropdown"""
    products = read_json("products.json")
    q = request.args.get("q", "").strip().lower()
    cat = request.args.get("category", "")

    if q:
        products = [p for p in products if
                    q in p["name"].lower() or
                    q in p.get("category","").lower() or
                    q in p.get("description","").lower()]
    if cat:
        products = [p for p in products if p["category"] == cat]

    return jsonify(products)


@app.route("/api/products/<pid>")
def api_product(pid):
    """JSON API: single product by ID"""
    products = read_json("products.json")
    product  = next((p for p in products if p["id"] == pid), None)
    if not product:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(product)


@app.route("/api/search")
def api_search():
    """JSON API: search suggestions for autocomplete"""
    q = request.args.get("q", "").strip().lower()
    if len(q) < 2:
        return jsonify([])
    products = read_json("products.json")
    results = [
        {"id": p["id"], "name": p["name"], "price": p["price"], "image": p["image"], "category": p["category"]}
        for p in products
        if q in p["name"].lower() or q in p.get("category","").lower()
    ][:8]
    return jsonify(results)


@app.route("/api/orders")
def api_orders():
    """JSON API: all orders (admin use)"""
    return jsonify(read_json("orders.json"))


# ══════════════════════════════════════════
# TXT FILE MANAGER ROUTES
# ══════════════════════════════════════════

@app.route("/files")
def file_manager():
    """List all .txt files with metadata."""
    files = list_txt_files()
    return render_template("file_manager.html", files=files)


@app.route("/files/upload", methods=["POST"])
def file_upload():
    """Upload one or more .txt files."""
    uploaded = request.files.getlist("txtfiles")
    if not uploaded or all(f.filename == "" for f in uploaded):
        flash("No files selected.", "error")
        return redirect(url_for("file_manager"))

    ok, fail = 0, 0
    for f in uploaded:
        if not f.filename:
            continue
        if not f.filename.lower().endswith(".txt"):
            flash(f"'{f.filename}' skipped — only .txt files are allowed.", "error")
            fail += 1
            continue
        fname = safe_txt_name(f.filename)
        # Avoid overwriting — append timestamp if exists
        if os.path.exists(os.path.join(TXT_DIR, fname)):
            base = fname[:-4]
            fname = f"{base}_{int(datetime.datetime.now().timestamp())}.txt"
        content = f.read().decode("utf-8", errors="replace")
        write_txt(fname, content)
        ok += 1

    if ok:
        flash(f"✅ {ok} file(s) uploaded successfully!", "success")
    if fail:
        flash(f"⚠️ {fail} file(s) skipped (invalid type).", "error")
    return redirect(url_for("file_manager"))


@app.route("/files/create", methods=["POST"])
def file_create():
    """Create a new .txt file with typed content."""
    name    = request.form.get("filename", "").strip()
    content = request.form.get("content", "")
    if not name:
        flash("Please enter a filename.", "error")
        return redirect(url_for("file_manager"))
    fname = safe_txt_name(name)
    if os.path.exists(os.path.join(TXT_DIR, fname)):
        flash(f"File '{fname}' already exists. Use Edit to modify it.", "error")
        return redirect(url_for("file_manager"))
    write_txt(fname, content)
    flash(f"✅ File '{fname}' created!", "success")
    return redirect(url_for("file_view", filename=fname))


@app.route("/files/view/<filename>")
def file_view(filename):
    """View a single .txt file."""
    filename = secure_filename(filename)
    content  = read_txt(filename)
    if content is None:
        flash(f"File '{filename}' not found.", "error")
        return redirect(url_for("file_manager"))
    fpath   = os.path.join(TXT_DIR, filename)
    stat    = os.stat(fpath)
    meta    = {
        "name":     filename,
        "size_kb":  round(stat.st_size / 1024, 2),
        "lines":    content.count("\n") + 1,
        "modified": datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%d %b %Y, %I:%M %p"),
    }
    return render_template("file_view.html", filename=filename, content=content, meta=meta)


@app.route("/files/edit/<filename>", methods=["GET", "POST"])
def file_edit(filename):
    """Edit a .txt file in browser."""
    filename = secure_filename(filename)
    if request.method == "POST":
        content = request.form.get("content", "")
        write_txt(filename, content)
        flash(f"✅ '{filename}' saved successfully!", "success")
        return redirect(url_for("file_view", filename=filename))
    content = read_txt(filename)
    if content is None:
        flash(f"File '{filename}' not found.", "error")
        return redirect(url_for("file_manager"))
    return render_template("file_edit.html", filename=filename, content=content)


@app.route("/files/download/<filename>")
def file_download(filename):
    """Download a .txt file."""
    filename = secure_filename(filename)
    path = os.path.join(TXT_DIR, filename)
    if not os.path.exists(path):
        flash(f"File '{filename}' not found.", "error")
        return redirect(url_for("file_manager"))
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.route("/files/delete/<filename>", methods=["POST"])
def file_delete(filename):
    """Delete a .txt file."""
    filename = secure_filename(filename)
    path = os.path.join(TXT_DIR, filename)
    if os.path.exists(path):
        os.remove(path)
        flash(f"🗑️ '{filename}' deleted.", "success")
    else:
        flash(f"File '{filename}' not found.", "error")
    return redirect(url_for("file_manager"))


@app.route("/files/rename/<filename>", methods=["POST"])
def file_rename(filename):
    """Rename a .txt file."""
    filename  = secure_filename(filename)
    new_name  = safe_txt_name(request.form.get("new_name", "").strip())
    old_path  = os.path.join(TXT_DIR, filename)
    new_path  = os.path.join(TXT_DIR, new_name)
    if not os.path.exists(old_path):
        flash("Original file not found.", "error")
    elif os.path.exists(new_path):
        flash(f"A file named '{new_name}' already exists.", "error")
    elif not new_name:
        flash("New name cannot be empty.", "error")
    else:
        os.rename(old_path, new_path)
        flash(f"✅ Renamed to '{new_name}'.", "success")
    return redirect(url_for("file_manager"))


@app.route("/files/duplicate/<filename>", methods=["POST"])
def file_duplicate(filename):
    """Duplicate a .txt file."""
    filename = secure_filename(filename)
    content  = read_txt(filename)
    if content is None:
        flash("File not found.", "error")
        return redirect(url_for("file_manager"))
    base      = filename[:-4]
    new_name  = f"{base}_copy.txt"
    if os.path.exists(os.path.join(TXT_DIR, new_name)):
        new_name = f"{base}_copy_{int(datetime.datetime.now().timestamp())}.txt"
    write_txt(new_name, content)
    flash(f"✅ Duplicated as '{new_name}'.", "success")
    return redirect(url_for("file_manager"))


# ── TXT ↔ Data Import/Export ──────────────────────────

@app.route("/files/import-products/<filename>", methods=["POST"])
def file_import_products(filename):
    """Parse a .txt file and bulk-import products from it."""
    filename = secure_filename(filename)
    content  = read_txt(filename)
    if content is None:
        flash("File not found.", "error")
        return redirect(url_for("file_manager"))

    new_products, errors = parse_txt_products(content)
    if not new_products and not errors:
        flash("File appears empty or has no valid product data.", "error")
        return redirect(url_for("file_view", filename=filename))

    if new_products:
        existing = read_json("products.json")
        existing.extend(new_products)
        write_json("products.json", existing)
        flash(f"✅ {len(new_products)} product(s) imported from '{filename}'!", "success")

    for err in errors[:5]:   # show first 5 errors max
        flash(f"⚠️ {err}", "error")

    return redirect(url_for("products"))


@app.route("/files/export-products")
def file_export_products():
    """Export all products as a downloadable .txt file."""
    prods   = read_json("products.json")
    content = export_products_txt(prods)
    fname   = f"products_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    # Also save to TXT_DIR
    write_txt(fname, content)
    flash(f"✅ Products exported as '{fname}' — also saved in File Manager.", "success")
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={fname}"}
    )


@app.route("/files/export-orders")
def file_export_orders():
    """Export all orders as a formatted .txt report."""
    orders  = read_json("orders.json")
    if not orders:
        flash("No orders to export yet.", "error")
        return redirect(url_for("file_manager"))
    content = export_orders_txt(orders)
    fname   = f"orders_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    write_txt(fname, content)
    flash(f"✅ Orders report saved as '{fname}'.", "success")
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={fname}"}
    )


@app.route("/files/export-users")
def file_export_users():
    """Export all registered users (no passwords) as .txt."""
    users   = read_json("users.json")
    lines   = [f"# ShopEase Users Export — {datetime.datetime.now().strftime('%d %b %Y')}", ""]
    lines.append(f"{'Name':<25} {'Email':<35}")
    lines.append("-" * 60)
    for u in users:
        lines.append(f"{u.get('name',''):<25} {u.get('email',''):<35}")
    lines += ["", f"Total Users: {len(users)}"]
    content = "\n".join(lines)
    fname   = f"users_export_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.txt"
    write_txt(fname, content)
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={fname}"}
    )


@app.route("/api/files")
def api_files():
    """JSON list of all .txt files."""
    return jsonify(list_txt_files())


# ── Error handlers ────────────────────────────────────
@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404 if os.path.exists(os.path.join(BASE, "templates/404.html")) else (
        "<h1>404 – Page Not Found</h1><p><a href='/'>Go Home</a></p>", 404
    )

@app.errorhandler(413)
def too_large(e):
    flash("File is too large! Maximum size is 5MB.", "error")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True, port=5000, host="0.0.0.0")
