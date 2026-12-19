from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlparse
import json
import secrets

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "orders.json"

PRODUCTS = [
    {"id": 1, "name": "Classic Sneakers", "category": "Fashion", "price": 1499, "oldPrice": 1999, "badge": "Bestseller", "image": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=700&q=82"},
    {"id": 2, "name": "Smart Watch", "category": "Electronics", "price": 2499, "oldPrice": 3299, "badge": "New", "image": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=700&q=82"},
    {"id": 3, "name": "Travel Backpack", "category": "Accessories", "price": 999, "oldPrice": 1499, "badge": "", "image": "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=700&q=82"},
    {"id": 4, "name": "Wireless Headphones", "category": "Electronics", "price": 1799, "oldPrice": 2499, "badge": "Popular", "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=700&q=82"},
    {"id": 5, "name": "Heavyweight T-Shirt", "category": "Fashion", "price": 599, "oldPrice": 899, "badge": "", "image": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=700&q=82"},
    {"id": 6, "name": "Classic Sunglasses", "category": "Accessories", "price": 799, "oldPrice": 1199, "badge": "Sale", "image": "https://images.unsplash.com/photo-1511499767150-a48a237f0083?auto=format&fit=crop&w=700&q=82"},
    {"id": 7, "name": "Everyday Trainers", "category": "Fashion", "price": 1899, "oldPrice": 2599, "badge": "", "image": "https://images.unsplash.com/photo-1549298916-b41d501d3772?auto=format&fit=crop&w=700&q=82"},
    {"id": 8, "name": "Minimal Wrist Watch", "category": "Accessories", "price": 2199, "oldPrice": 2999, "badge": "Limited", "image": "https://images.unsplash.com/photo-1524805444758-089113d48a6d?auto=format&fit=crop&w=700&q=82"},
]

CARTS = {}


def read_orders():
    if not DATA_FILE.exists():
        return []
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def write_orders(orders):
    DATA_FILE.write_text(json.dumps(orders, ensure_ascii=False, indent=2), encoding="utf-8")


class ShopHandler(BaseHTTPRequestHandler):
    server_version = "ShoporaServer/1.0"

    def send_json(self, status, payload, cookie=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def session_id(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        session_id = cookie.get("shopora_session")
        if session_id:
            return session_id.value
        return None

    def cart(self):
        session_id = self.session_id()
        if not session_id:
            session_id = secrets.token_hex(16)
            CARTS.setdefault(session_id, {})
            cookie = f"shopora_session={session_id}; Path=/; HttpOnly; SameSite=Lax"
            return session_id, CARTS[session_id], cookie
        CARTS.setdefault(session_id, {})
        return session_id, CARTS[session_id], None

    def cart_payload(self):
        cart_items = []
        session_id, quantities, cookie = self.cart()
        subtotal = 0
        for product in PRODUCTS:
            quantity = quantities.get(str(product["id"]), 0)
            if quantity > 0:
                item = {**product, "quantity": quantity}
                cart_items.append(item)
                subtotal += product["price"] * quantity
        return {"items": cart_items, "count": sum(quantities.values()), "subtotal": subtotal}, cookie

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/products":
            self.send_json(200, {"products": PRODUCTS})
            return
        if path == "/api/cart":
            payload, cookie = self.cart_payload()
            self.send_json(200, payload, cookie)
            return
        if path in ("/", "/index.html"):
            file_path = ROOT / "index.html"
        else:
            file_path = ROOT / path.lstrip("/")
            if file_path.resolve().is_relative_to(ROOT.resolve()) is False:
                self.send_error(403)
                return
        if not file_path.is_file():
            self.send_error(404)
            return
        content = file_path.read_bytes()
        content_type = "text/html; charset=utf-8" if file_path.suffix == ".html" else "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/cart/items":
            data = self.read_json()
            product_id = str(data.get("productId", ""))
            delta = int(data.get("delta", 1))
            product = next((item for item in PRODUCTS if str(item["id"]) == product_id), None)
            if not product:
                self.send_json(400, {"error": "Invalid product"})
                return
            session_id, quantities, cookie = self.cart()
            quantities[product_id] = max(0, quantities.get(product_id, 0) + delta)
            if quantities[product_id] == 0:
                quantities.pop(product_id, None)
            payload, second_cookie = self.cart_payload()
            self.send_json(200, payload, cookie or second_cookie)
            return
        if path == "/api/checkout":
            payload, cookie = self.cart_payload()
            if not payload["items"]:
                self.send_json(400, {"error": "Cart is empty"})
                return
            session_id = self.session_id()
            orders = read_orders()
            order = {
                "orderId": "SHO-" + secrets.token_hex(4).upper(),
                "items": payload["items"],
                "count": payload["count"],
                "subtotal": payload["subtotal"],
                "status": "confirmed",
            }
            orders.append(order)
            write_orders(orders)
            if session_id:
                CARTS[session_id] = {}
            self.send_json(201, {"order": order, "bill": payload}, cookie)
            return
        self.send_json(404, {"error": "Not found"})

    def log_message(self, format, *args):
        print(f"[Shopora] {self.address_string()} - {format % args}")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8000), ShopHandler)
    print("Shopora running at:")
    print("  http://localhost:8000")
    print("  Share your computer's LAN IP with the same Wi-Fi users.")
    server.serve_forever()
