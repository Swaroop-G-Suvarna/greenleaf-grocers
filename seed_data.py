"""Fill the database with demo data:  python seed_data.py  (add --reset to start over)."""
import argparse
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

from app import create_app, models
from app.database import connect

CATALOG = {
    "Fruits": "Banana 1kg:60,Apple 1kg:180,Orange 1kg:90,Papaya:55,Grapes 500g:70,Pomegranate 1kg:200",
    "Vegetables": "Tomato 1kg:40,Onion 1kg:35,Potato 1kg:30,Carrot 500g:30,Spinach bunch:20,Capsicum 500g:45,Cauliflower:40",
    "Dairy": "Milk 1L:66,Curd 500g:40,Paneer 200g:95,Butter 100g:60,Cheese slices:140,Ghee 500ml:340,Lassi 200ml:25",
    "Bakery": "Bread loaf:45,Multigrain bread:60,Buns 4 pack:35,Rusk 300g:50,Cake slice:40",
    "Grains": "Basmati rice 5kg:620,Atta 5kg:260,Poha 1kg:80,Toor dal 1kg:160,Moong dal 1kg:135,Chana dal 1kg:100,Oats 1kg:190,Rava 1kg:55",
    "Beverages": "Tea 500g:270,Coffee 200g:320,Mango juice 1L:110,Coconut water:45,Soda 750ml:20,Green tea 25 bags:175",
    "Snacks": "Potato chips:20,Namkeen 400g:100,Biscuits pack:30,Peanuts 500g:90,Chocolate bar:50,Noodles 4 pack:60",
    "Spices": "Turmeric 200g:60,Chilli powder 200g:95,Cumin 100g:70,Garam masala 100g:85,Salt 1kg:28,Coriander powder 200g:65",
    "Household": "Detergent 1kg:140,Dish soap 500ml:99,Floor cleaner 1L:180,Toilet cleaner:105,Garbage bags:80",
    "Personal Care": "Bath soap:40,Shampoo 340ml:260,Toothpaste 150g:110,Hand wash 250ml:99",
}
SHELF_LIFE = {"Fruits": (5, 25), "Vegetables": (4, 20), "Dairy": (6, 60), "Bakery": (3, 30)}


def seed(path, months=6, bills=900, today=None):
    rng = random.Random(42)
    today = today or date.today()
    create_app({"DATABASE": path, "SECRET_KEY": "seed"})
    db = connect(path)
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
        raise SystemExit("Database already has data. Run with --reset to replace it.")
    admin = models.create_user(db, "admin", "admin123", "admin")
    cashiers = [models.create_user(db, name, "cashier123", "cashier")
                for name in ("cashier", "priya")]
    suppliers = []
    for name in ("Fresh Farms", "Daily Dairy Co", "Metro Wholesale", "HomeCare Distributors"):
        suppliers.append(db.execute(
            "INSERT INTO suppliers (name, phone, email) VALUES (?, ?, ?)",
            (name, f"00000 {rng.randint(10000, 99999)}",
             name.lower().replace(" ", ".") + "@example.com")).lastrowid)

    products = []
    for category, entries in CATALOG.items():
        for entry in entries.split(","):
            name, price = entry.rsplit(":", 1)
            low, high = SHELF_LIFE.get(category, (90, 540))
            pid = models.save_product(db, {
                "name": name, "category": category, "unit_price": price,
                "stock_qty": rng.randint(25, 150), "reorder_level": rng.randint(8, 20),
                "expiry_date": (today + timedelta(days=rng.randint(low, high))).isoformat(),
                "supplier_id": rng.choice(suppliers)})
            products.append((pid, int(price) * 100))
    # A few products sell often, many sell occasionally, four have stopped selling.
    slow = {pid for pid, _ in rng.sample(products, 4)}
    weights = [1 / price ** 0.5 * rng.uniform(0.3, 3) for _, price in products]

    start = today - timedelta(days=months * 30)
    stamps = []
    for _ in range(bills):
        day = start + timedelta(days=rng.randint(0, (today - start).days))
        stamp = datetime.combine(day, time(rng.randint(8, 20), rng.randint(0, 59)))
        if day == today:
            stamp = min(stamp, datetime.now())
        stamps.append(stamp)

    db.execute("BEGIN")
    for stamp in sorted(stamps):
        lines = {}
        for pid, price in rng.choices(products, weights, k=rng.randint(1, 6)):
            if pid in slow and (today - stamp.date()).days < 30:
                continue
            lines[pid] = (rng.randint(1, 3), price)
        if not lines:
            continue
        subtotal = sum(q * p for q, p in lines.values())
        discount = subtotal * rng.choice([0, 0, 0, 0, 5, 10]) // 100
        sale_id = db.execute(
            "INSERT INTO sales (sale_date, sale_time, user_id, discount, total_amount)"
            " VALUES (?, ?, ?, ?, ?)",
            (stamp.date().isoformat(), stamp.strftime("%H:%M:%S"),
             rng.choice(cashiers + [admin]), discount, subtotal - discount)).lastrowid
        db.executemany(
            "INSERT INTO sale_items (sale_id, product_id, quantity, price) VALUES (?, ?, ?, ?)",
            [(sale_id, pid, q, p) for pid, (q, p) in lines.items()])
    # Leave some items low so the alerts have something to show.
    for pid, _ in rng.sample(products, 8):
        db.execute("UPDATE products SET stock_qty = ? WHERE product_id = ?",
                   (rng.randint(0, 6), pid))
    db.execute("COMMIT")
    db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true")
    args = parser.parse_args()
    target = Path(__file__).parent / "instance" / "greenleaf.db"
    if args.reset:
        target.unlink(missing_ok=True)
    target.parent.mkdir(exist_ok=True)
    seed(str(target))
    print("Demo data ready. Logins: admin/admin123, cashier/cashier123")
