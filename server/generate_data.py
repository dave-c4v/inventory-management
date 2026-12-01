"""
Generate sample orders and backlog items spread across all months of 2025.

The product catalog, categories and warehouses are read from data/inventory.json, so generated
orders always reference real SKUs and match the values the filter bar uses. Backlog items are
derived from the generated Backordered orders (an item is backlogged when the order needs more
than the SKU's quantity_on_hand), so every backlog item links to a real order and SKU.

Usage (from the server directory):
    uv run python generate_data.py                       # overwrite data/orders.json + data/backlog_items.json
    uv run python generate_data.py --output-dir /tmp/x   # write somewhere else to inspect first
    uv run python generate_data.py --seed 7              # different, but still reproducible, data

Regenerating backlog items changes their IDs and order links, so it also empties
data/purchase_orders.json (written to the same output directory), since existing POs would
otherwise point at backlog items that no longer exist.
"""
import argparse
import json
import random
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Customer names already used in the app; ja.js has Japanese translations for these
CUSTOMERS = [
    "Acme Manufacturing Corp", "Advanced Components Inc", "Advanced Electronics Systems",
    "Apex Engineering", "BuildTech Co", "Cascade Manufacturing", "DataCenter Dynamics",
    "Dynamic Systems Ltd", "Electronics Warehouse", "Elite Systems Corp", "FastAssembly Ltd",
    "Fusion Industries", "Global Parts Ltd", "Global Tech Distributors", "Horizon Technologies",
    "Industrial Automation Inc", "Innovative Parts Co", "Manufacturing Solutions Inc",
    "MegaCorp Industries", "Network Infrastructure Ltd", "Nexus Engineering",
    "Omega Manufacturing", "PowerTech Solutions", "Precision Tools Inc", "PrecisionWorks Inc",
    "Premier Industries", "ProManufacturing LLC", "Quantum Manufacturing", "Smart Systems Corp",
    "Stellar Components Ltd", "Summit Parts Corp", "Superior Manufacturing",
    "TechBuild Industries", "TechSolutions Group", "TechnoLabs Corp", "Titan Products Inc",
    "Vanguard Systems", "Velocity Industries",
]

STATUSES = ["Delivered", "Shipped", "Processing", "Backordered"]


def status_weights(month: int) -> list:
    """Earlier orders are more likely to be delivered; recent ones are still in flight."""
    if month <= 8:
        return [70, 15, 7, 8]
    if month <= 10:
        return [45, 30, 15, 10]
    return [15, 30, 35, 20]


def generate_orders(rng: random.Random, inventory: list) -> list:
    warehouses = sorted({item["warehouse"] for item in inventory})
    by_category = {}
    for item in inventory:
        by_category.setdefault(item["category"], []).append(item)
    # Weight categories by catalog size so order volume roughly tracks product range
    categories = sorted(by_category)
    category_weights = [len(by_category[c]) for c in categories]

    orders = []
    order_id = 1
    for month in range(1, 13):
        for _ in range(rng.randint(17, 27)):
            order_dt = datetime(2025, month, rng.randint(1, 28), rng.randint(8, 17), rng.randint(0, 59))
            delivery_days = rng.randint(7, 14)
            expected = order_dt + timedelta(days=delivery_days)
            status = rng.choices(STATUSES, weights=status_weights(month))[0]

            # Every item in an order shares the order's category, matching how filters work
            category = rng.choices(categories, weights=category_weights)[0]
            pool = by_category[category]
            products = rng.sample(pool, rng.randint(1, min(3, len(pool))))

            items = []
            total_value = 0.0
            for product in products:
                quantity = rng.randint(25, 1100)
                # Sell at a markup over inventory unit cost
                unit_price = round(product["unit_cost"] * rng.uniform(1.2, 2.5), 2)
                total_value += quantity * unit_price
                items.append({
                    "sku": product["sku"],
                    "name": product["name"],
                    "quantity": quantity,
                    "unit_price": unit_price,
                })

            order = {
                "id": str(order_id),
                "order_number": f"ORD-2025-{order_id:04d}",
                "customer": rng.choice(CUSTOMERS),
                "items": items,
                "status": status,
                "warehouse": rng.choice(warehouses),
                "category": category,
                "order_date": order_dt.strftime("%Y-%m-%dT%H:%M:%S"),
                "expected_delivery": expected.strftime("%Y-%m-%dT%H:%M:%S"),
                "total_value": round(total_value, 2),
            }
            if status == "Delivered":
                actual = order_dt + timedelta(days=rng.randint(max(1, delivery_days - 2), delivery_days + 3))
                order["actual_delivery"] = actual.strftime("%Y-%m-%dT%H:%M:%S")

            orders.append(order)
            order_id += 1
    return orders


def generate_backlog(rng: random.Random, orders: list, inventory: list) -> list:
    """One backlog item per Backordered order line that needs more than is on hand."""
    stock = {item["sku"]: item for item in inventory}
    backlog = []
    for order in orders:
        if order["status"] != "Backordered":
            continue
        for line in order["items"]:
            available = stock[line["sku"]]["quantity_on_hand"]
            if line["quantity"] <= available:
                continue
            shortage_ratio = (line["quantity"] - available) / line["quantity"]
            priority = "high" if shortage_ratio >= 0.6 else "medium" if shortage_ratio >= 0.25 else "low"
            backlog.append({
                "id": str(len(backlog) + 1),
                "order_id": order["order_number"],
                "item_sku": line["sku"],
                "item_name": line["name"],
                "quantity_needed": line["quantity"],
                "quantity_available": available,
                "days_delayed": rng.randint(1, 14),
                "priority": priority,
            })
    return backlog


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR,
                        help="Where to write orders.json, backlog_items.json and purchase_orders.json (default: server/data)")
    parser.add_argument("--seed", type=int, default=2025, help="Random seed, for reproducible output (default: 2025)")
    args = parser.parse_args()

    with open(DATA_DIR / "inventory.json") as f:
        inventory = json.load(f)

    rng = random.Random(args.seed)
    orders = generate_orders(rng, inventory)
    backlog = generate_backlog(rng, orders, inventory)

    write_json(args.output_dir / "orders.json", orders)
    write_json(args.output_dir / "backlog_items.json", backlog)
    write_json(args.output_dir / "purchase_orders.json", [])

    print(f"Wrote {len(orders)} orders and {len(backlog)} backlog items to {args.output_dir}")
    per_month = Counter(order["order_date"][:7] for order in orders)
    for month in sorted(per_month):
        print(f"  {month}: {per_month[month]} orders")


if __name__ == "__main__":
    main()
