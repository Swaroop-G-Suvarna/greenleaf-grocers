# ER diagram

```mermaid
erDiagram
    USERS ||--o{ SALES : bills
    SALES ||--|{ SALE_ITEMS : contains
    PRODUCTS ||--o{ SALE_ITEMS : "sold as"
    SUPPLIERS |o--o{ PRODUCTS : supplies

    USERS {
        int user_id PK
        text username UK
        text password_hash
        text role "admin or cashier"
    }
    SUPPLIERS {
        int supplier_id PK
        text name UK
        text phone
        text email
    }
    PRODUCTS {
        int product_id PK
        text name "unique among active"
        text category
        int unit_price "paise"
        int stock_qty
        int reorder_level
        text expiry_date
        int supplier_id FK
        int is_active
    }
    SALES {
        int sale_id PK
        text sale_date
        text sale_time
        int user_id FK
        int discount "paise"
        int total_amount "paise"
    }
    SALE_ITEMS {
        int sale_item_id PK
        int sale_id FK
        int product_id FK
        int quantity
        int price "paise, at time of sale"
    }
```

## Normalisation

- **1NF:** every column holds one value; bill lines are rows in `sale_items`, not a list in `sales`.
- **2NF:** each table has a single-column key, so no column depends on part of a key.
- **3NF:** product and cashier details are referenced by ID, not copied into bills.
- **Deliberate exceptions:** `sale_items.price` records the price at the time of sale, so later price
  changes do not rewrite history. `sales.total_amount` is stored (it could be derived) because the
  brief requires it and every report reads it.
- `category` is a plain text column, as in the brief. A separate `categories` table would be the next step.
