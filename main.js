/* ═══════════════════════════════════════════════
   ShopEase — Main JavaScript
   Features: Cart, Wishlist, Live Search, Toast, Theme
   ═══════════════════════════════════════════════ */

/* ── Storage Keys ── */
const CART_KEY      = "shopease_cart";
const WISH_KEY      = "shopease_wishlist";
const VIEWED_KEY    = "shopease_viewed";
const THEME_KEY     = "shopease_theme";

/* ══════════════════════════════════════════
   CART FUNCTIONS
══════════════════════════════════════════ */
function getCart() {
  try { return JSON.parse(localStorage.getItem(CART_KEY)) || []; }
  catch { return []; }
}
function saveCart(cart) { localStorage.setItem(CART_KEY, JSON.stringify(cart)); }

function quickAdd(id, name, price, img, qty = 1) {
  let cart = getCart();
  const idx = cart.findIndex(i => i.id === id);
  if (idx > -1) { cart[idx].qty += qty; }
  else { cart.push({ id, name, price: Number(price), image: img, qty }); }
  saveCart(cart);
  updateBadge();
  showToast(`<i class="fa fa-cart-plus"></i> <span><strong>${name}</strong> added to cart!</span>`);
}

function updateBadge() {
  const cart  = getCart();
  const total = cart.reduce((s, i) => s + i.qty, 0);
  document.querySelectorAll("#cartBadge").forEach(el => {
    el.textContent = total;
    el.classList.remove("bump");
    void el.offsetWidth;
    el.classList.add("bump");
  });
}

/* ══════════════════════════════════════════
   WISHLIST FUNCTIONS
══════════════════════════════════════════ */
function getWishlist() {
  try { return JSON.parse(localStorage.getItem(WISH_KEY)) || []; }
  catch { return []; }
}
function saveWishlist(w) { localStorage.setItem(WISH_KEY, JSON.stringify(w)); }

function toggleWishlist(id, name, price, img) {
  let wish = getWishlist();
  const idx = wish.findIndex(i => i.id === id);
  let added = false;
  if (idx > -1) { wish.splice(idx, 1); }
  else { wish.push({ id, name, price: Number(price), image: img }); added = true; }
  saveWishlist(wish);
  updateWishlistBadge();
  updateWishlistButtons();
  showToast(added
    ? `<i class="fa fa-heart" style="color:#ef4444"></i> <span><strong>${name}</strong> added to wishlist!</span>`
    : `<i class="fa fa-heart-broken"></i> <span><strong>${name}</strong> removed from wishlist</span>`
  );
}

function isWishlisted(id) { return getWishlist().some(i => i.id === id); }

function updateWishlistBadge() {
  const count = getWishlist().length;
  document.querySelectorAll(".wishlist-badge").forEach(el => { el.textContent = count; el.style.display = count ? "flex" : "none"; });
}

function updateWishlistButtons() {
  document.querySelectorAll("[data-wish-id]").forEach(btn => {
    const id = btn.dataset.wishId;
    if (isWishlisted(id)) { btn.classList.add("wishlisted"); btn.title = "Remove from wishlist"; }
    else { btn.classList.remove("wishlisted"); btn.title = "Add to wishlist"; }
  });
}

/* ══════════════════════════════════════════
   TOAST NOTIFICATIONS
══════════════════════════════════════════ */
function showToast(html, duration = 3000) {
  let container = document.getElementById("toastContainer");
  if (!container) {
    container = document.createElement("div");
    container.id = "toastContainer";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.innerHTML = html;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.animation = "toastOut 0.35s ease forwards";
    setTimeout(() => toast.remove(), 350);
  }, duration);
}

/* ══════════════════════════════════════════
   LIVE SEARCH DROPDOWN (navbar)
══════════════════════════════════════════ */
let allProducts = [];
let searchDebounce;

async function initNavSearch() {
  const searchWrap = document.querySelector(".nav-search");
  if (!searchWrap) return;

  const input = searchWrap.querySelector("input");
  if (!input) return;

  // Fetch products for live search
  try {
    const res = await fetch("/api/products");
    allProducts = await res.json();
  } catch(e) { allProducts = []; }

  // Create dropdown
  const dropdown = document.createElement("div");
  dropdown.className = "search-dropdown";
  dropdown.id = "searchDropdown";
  searchWrap.style.position = "relative";
  searchWrap.appendChild(dropdown);

  input.addEventListener("input", () => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(() => performLiveSearch(input.value, dropdown), 200);
  });

  input.addEventListener("focus", () => {
    if (input.value.length > 1) dropdown.classList.add("open");
  });

  document.addEventListener("click", e => {
    if (!searchWrap.contains(e.target)) dropdown.classList.remove("open");
  });

  // Keyboard navigation
  input.addEventListener("keydown", e => {
    if (e.key === "Escape") { dropdown.classList.remove("open"); input.blur(); }
    if (e.key === "Enter" && input.value.trim()) {
      dropdown.classList.remove("open");
      window.location.href = "/products?q=" + encodeURIComponent(input.value.trim());
    }
  });
}

function performLiveSearch(query, dropdown) {
  const q = query.trim().toLowerCase();
  if (!q || q.length < 2) { dropdown.classList.remove("open"); return; }

  const results = allProducts.filter(p =>
    p.name.toLowerCase().includes(q) ||
    p.category.toLowerCase().includes(q) ||
    (p.description && p.description.toLowerCase().includes(q))
  ).slice(0, 6);

  if (!results.length) {
    dropdown.innerHTML = `<div class="sd-empty"><i class="fa fa-magnifying-glass"></i> No products found for "${query}"</div>`;
    dropdown.classList.add("open");
    return;
  }

  dropdown.innerHTML = `
    <div class="sd-header">Products (${results.length})</div>
    ${results.map(p => `
      <div class="sd-item" onclick="window.location.href='/product/${p.id}'">
        <img src="${p.image}" alt="${p.name}" onerror="this.src='https://via.placeholder.com/44x44'"/>
        <div class="sd-item-info">
          <h4>${highlightMatch(p.name, q)}</h4>
          <span>₹${p.price.toLocaleString()}</span>
        </div>
        <button class="pa-btn" style="width:32px;height:32px;font-size:13px;" 
                onclick="event.stopPropagation();quickAdd('${p.id}','${p.name}',${p.price},'${p.image}')"
                title="Add to cart">
          <i class="fa fa-cart-plus"></i>
        </button>
      </div>
    `).join("")}
    <div class="sd-item" onclick="window.location.href='/products?q=${encodeURIComponent(query)}'"
         style="justify-content:center;color:var(--accent);font-weight:600;font-size:13px;">
      See all results for "${query}" <i class="fa fa-arrow-right" style="margin-left:6px;"></i>
    </div>
  `;
  dropdown.classList.add("open");
}

function highlightMatch(text, query) {
  const idx = text.toLowerCase().indexOf(query);
  if (idx === -1) return text;
  return text.slice(0, idx) + `<mark style="background:rgba(255,107,53,0.2);border-radius:2px;">${text.slice(idx, idx + query.length)}</mark>` + text.slice(idx + query.length);
}

/* ══════════════════════════════════════════
   RECENTLY VIEWED
══════════════════════════════════════════ */
function trackViewed(product) {
  try {
    let viewed = JSON.parse(localStorage.getItem(VIEWED_KEY)) || [];
    viewed = viewed.filter(p => p.id !== product.id);
    viewed.unshift(product);
    viewed = viewed.slice(0, 10);
    localStorage.setItem(VIEWED_KEY, JSON.stringify(viewed));
  } catch(e) {}
}

function renderRecentlyViewed(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  try {
    const viewed = JSON.parse(localStorage.getItem(VIEWED_KEY)) || [];
    if (!viewed.length) { el.closest(".recently-section")?.remove(); return; }
    el.innerHTML = viewed.map(p => `
      <div class="product-card">
        <div class="product-img-wrap" style="cursor:pointer" onclick="window.location.href='/product/${p.id}'">
          <img src="${p.image}" alt="${p.name}" loading="lazy"/>
        </div>
        <div class="product-info">
          <h3 class="product-name"><a href="/product/${p.id}">${p.name}</a></h3>
          <div class="product-price"><span class="price-current">₹${p.price.toLocaleString()}</span></div>
          <button class="add-cart-btn" onclick="quickAdd('${p.id}','${p.name}',${p.price},'${p.image}')">
            <i class="fa fa-cart-plus"></i> Add to Cart
          </button>
        </div>
      </div>
    `).join("");
  } catch(e) {}
}

/* ══════════════════════════════════════════
   MOBILE MENU
══════════════════════════════════════════ */
function toggleMenu() {
  const menu = document.getElementById("mobileMenu");
  if (menu) menu.classList.toggle("open");
}

/* ══════════════════════════════════════════
   NAVBAR SCROLL EFFECT
══════════════════════════════════════════ */
function initScrollEffect() {
  const nav = document.querySelector(".navbar");
  if (!nav) return;
  window.addEventListener("scroll", () => {
    nav.classList.toggle("scrolled", window.scrollY > 20);
  }, { passive: true });
}

/* ══════════════════════════════════════════
   COUPON / PROMO CODE
══════════════════════════════════════════ */
const VALID_COUPONS = {
  "SAVE10":  { type: "percent", val: 10, label: "10% off" },
  "FLAT100": { type: "flat",    val: 100, label: "₹100 off" },
  "WELCOME": { type: "percent", val: 15, label: "15% off" },
};

function applyCoupon() {
  const input = document.getElementById("couponInput");
  const msg   = document.getElementById("couponMsg");
  if (!input || !msg) return;

  const code = input.value.trim().toUpperCase();
  const coupon = VALID_COUPONS[code];

  if (!coupon) {
    msg.innerHTML = `<span style="color:var(--danger)"><i class="fa fa-times-circle"></i> Invalid coupon code</span>`;
    return;
  }

  const subtotalEl = document.getElementById("sumSubtotal");
  const totalEl    = document.getElementById("sumTotal");
  const discEl     = document.getElementById("sumDiscount");

  const subtotal = Number(subtotalEl?.textContent?.replace(/[₹,]/g, "")) || 0;
  let discount = coupon.type === "percent" ? Math.floor(subtotal * coupon.val / 100) : coupon.val;
  discount = Math.min(discount, subtotal);
  const newTotal = subtotal - discount;

  if (discEl) { discEl.textContent = `-₹${discount}`; discEl.closest(".summary-row").style.display = "flex"; }
  if (totalEl) { totalEl.textContent = `₹${newTotal}`; }
  msg.innerHTML = `<span style="color:var(--success)"><i class="fa fa-check-circle"></i> Coupon applied! ${coupon.label}</span>`;
  input.disabled = true;
  document.querySelector(".coupon-row button").textContent = "Applied ✓";
  document.getElementById("orderTotal") && (document.getElementById("orderTotal").value = newTotal);
  showToast(`<i class="fa fa-tag"></i> <span>Coupon <strong>${code}</strong> applied — ${coupon.label}!</span>`);
}

/* ══════════════════════════════════════════
   PRODUCT IMAGE ZOOM (detail page)
══════════════════════════════════════════ */
function initImageZoom() {
  const frame = document.querySelector(".detail-img-frame");
  const img   = document.getElementById("mainImg");
  if (!frame || !img) return;

  frame.addEventListener("mousemove", e => {
    const rect = frame.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 100;
    const y = ((e.clientY - rect.top) / rect.height) * 100;
    img.style.transformOrigin = `${x}% ${y}%`;
    img.style.transform = "scale(1.4)";
  });
  frame.addEventListener("mouseleave", () => { img.style.transform = "scale(1)"; });
}

/* ══════════════════════════════════════════
   BACK TO TOP
══════════════════════════════════════════ */
function initBackToTop() {
  const btn = document.createElement("button");
  btn.id = "backToTop";
  btn.innerHTML = '<i class="fa fa-chevron-up"></i>';
  btn.style.cssText = `
    position:fixed;bottom:80px;right:24px;z-index:999;
    width:44px;height:44px;border-radius:50%;
    background:var(--accent);color:white;font-size:16px;
    border:none;cursor:pointer;opacity:0;transition:opacity 0.3s;
    display:flex;align-items:center;justify-content:center;
    box-shadow:0 4px 16px rgba(255,107,53,0.4);
  `;
  btn.onclick = () => window.scrollTo({ top: 0, behavior: "smooth" });
  document.body.appendChild(btn);

  window.addEventListener("scroll", () => {
    btn.style.opacity = window.scrollY > 300 ? "1" : "0";
    btn.style.pointerEvents = window.scrollY > 300 ? "auto" : "none";
  }, { passive: true });
}

/* ══════════════════════════════════════════
   NEWSLETTER
══════════════════════════════════════════ */
function subscribeNewsletter(e) {
  if (e) e.preventDefault();
  const input = document.getElementById("newsletterEmail");
  if (!input || !input.value) return;
  showToast(`<i class="fa fa-envelope"></i> <span>Thanks! <strong>${input.value}</strong> subscribed.</span>`);
  input.value = "";
}

/* ══════════════════════════════════════════
   DEAL TIMER
══════════════════════════════════════════ */
function initDealTimer() {
  const hrEl = document.getElementById("dealHr");
  const minEl = document.getElementById("dealMin");
  const secEl = document.getElementById("dealSec");
  if (!hrEl) return;

  // Set end time 8 hours from now, or use stored
  let end;
  const stored = localStorage.getItem("shopease_deal_end");
  if (stored && parseInt(stored) > Date.now()) {
    end = parseInt(stored);
  } else {
    end = Date.now() + 8 * 60 * 60 * 1000;
    localStorage.setItem("shopease_deal_end", end);
  }

  function tick() {
    const diff = end - Date.now();
    if (diff <= 0) { hrEl.textContent = "00"; minEl.textContent = "00"; secEl.textContent = "00"; return; }
    const h = Math.floor(diff / 3600000);
    const m = Math.floor((diff % 3600000) / 60000);
    const s = Math.floor((diff % 60000) / 1000);
    hrEl.textContent  = String(h).padStart(2, "0");
    minEl.textContent = String(m).padStart(2, "0");
    secEl.textContent = String(s).padStart(2, "0");
  }
  tick();
  setInterval(tick, 1000);
}

/* ══════════════════════════════════════════
   INIT ON DOM READY
══════════════════════════════════════════ */
document.addEventListener("DOMContentLoaded", () => {
  updateBadge();
  updateWishlistBadge();
  updateWishlistButtons();
  initNavSearch();
  initScrollEffect();
  initBackToTop();
  initDealTimer();
  initImageZoom();
  renderRecentlyViewed("recentlyViewedList");
});
