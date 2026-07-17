# PayTrack — Smart Expense Tracker & Mock Ordering Platform

A final-year project: a personal expense tracker for a salaried employee that
combines **automatic expense logging from a built-in mock shopping platform**
(simulating "online" purchases) with **manual entry for offline/cash
purchases**, rolled up into monthly and yearly dashboards.

---

## 1. Why a mock store instead of real Amazon/Flipkart?

Amazon and Flipkart do not expose public APIs for reading a personal
shopper's order history, and scraping their live site violates their Terms
of Service and is unreliable for a live demo. Instead, this project ships
its **own mini marketplace** with a seeded product catalog. Each real-world
item (e.g. "India Gate Basmati Rice 5kg") is listed multiple times under
different platform tags (Amazon / Flipkart / BigBasket / Myntra) at
different prices — this lets the app genuinely detect and flag the cheapest
option, which is the "smart ordering" feature, without depending on any
external service.

When you check out, every cart item is automatically inserted into the
expense ledger tagged `online`. Offline/cash purchases are added through a
manual form and tagged `offline`. Both feed the same dashboard, so totals,
budgets, and charts always reflect everything together.

## 2. Features

- **Editable salary profile** — no salary is hardcoded. Change it any time
  in Settings and every dashboard number (remaining balance, % spent,
  yearly projections) recalculates automatically.
- **Mock store** — browse by category, see the same product across
  platforms, automatic "BEST PRICE" badge on the cheapest listing.
- **Cart → Checkout → Auto-logged expense** — no manual re-entry for online
  purchases.
- **Manual offline expense entry** — for cash/in-store purchases.
- **Smart price-comparison alert** — in the cart, if a cheaper version of an
  item exists elsewhere in the catalog, you get a flagged suggestion before
  you commit.
- **Per-category monthly budgets** — editable limits with progress bars that
  turn amber near the limit and coral (red) when over.
- **Salary Wheel** — a donut chart showing salary split into remaining /
  spent-online / spent-offline.
- **Monthly dashboard + Yearly analytics** — bar charts across all 12
  months and category-wise yearly totals.
- **CSV export** — full ledger export for record-keeping.

## 3. Tech stack

- **Backend:** Python 3 + Flask
- **Database:** SQLite (file-based, zero setup)
- **Frontend:** Server-rendered Jinja2 templates, custom CSS (no framework),
  Chart.js for all charts
- **Fonts:** Sora (headings) + Inter (body) via Google Fonts

## 4. Setup instructions

### Step 1 — Install Python dependencies
Make sure you have Python 3.9+ installed, then from the project folder run:

```bash
pip install -r requirements.txt
```

### Step 2 — Run the app

```bash
python app.py
```

You'll see output like:
```
 * Running on http://127.0.0.1:5000
```

### Step 3 — Open it in your browser

Visit **http://127.0.0.1:5000**

The database (`instance/expenses.db`) is created automatically on first run,
pre-seeded with:
- A default profile (salary ₹30,000, editable immediately in Settings)
- Default monthly budgets per category
- 20 product groups across 8 categories, each listed under 2–4 platforms

### Resetting the data
If you want to start fresh (e.g. before a demo), just delete the database
file and restart the app:

```bash
rm instance/expenses.db
python app.py
```

It will be re-seeded automatically.

## 5. Project structure

```
expense-tracker/
├── app.py                  # All Flask routes, DB setup, business logic
├── requirements.txt
├── instance/
│   └── expenses.db         # SQLite DB (auto-created)
├── static/
│   └── css/style.css       # Full design system
└── templates/
    ├── base.html            # Sidebar layout shared by all pages
    ├── dashboard.html       # Home — stats, budget bars, salary wheel
    ├── store.html           # Mock marketplace
    ├── cart.html            # Cart + cheaper-alternative alerts
    ├── order_success.html
    ├── expenses.html        # Full ledger with filters
    ├── add_expense.html     # Manual offline entry form
    ├── analytics.html       # Yearly charts
    └── settings.html        # Editable salary + budgets
```

## 6. Suggested viva demo sequence

1. **Open Settings first** — show the salary is not hardcoded; change it
   live (e.g. ₹30,000 → ₹40,000) and jump to the Dashboard to show every
   number (remaining balance, % spent) instantly recalculates.
2. **Go to Store** — pick a category (e.g. Groceries), point out the same
   product listed under 2–3 platforms with different prices and the
   automatic "BEST PRICE" badge on the cheapest one.
3. **Add a more expensive option to cart on purpose** — go to Cart and show
   the amber "Found cheaper" suggestion calling out the better deal. This is
   your "smart ordering" feature.
4. **Checkout** — show the success screen, then go to the Expense Ledger and
   point out the item appeared automatically, tagged `online`, with no
   manual entry.
5. **Add an offline expense manually** (e.g. "Tea from local stall", ₹20,
   Cash) — show it appears in the same ledger tagged `offline`.
6. **Back to Dashboard** — show the Salary Wheel and budget bars updating
   with the combined online + offline totals.
7. **Analytics page** — switch between years (only the current year will
   have data unless you backdate some entries), show the monthly bar chart
   and category breakdown.
8. **Export CSV** — show the downloadable ledger as a record-keeping feature.

## 7. Notes on extending this project

- To make demo data richer for analytics, you can manually add a few
  offline expenses with past dates (e.g. earlier months of the same year)
  through the "Add Offline Expense" form — the `expense_date` field accepts
  any date.
- The product catalog (`seed_products` function in `app.py`) is easy to
  extend — add more `(group, name, category, [(platform, price, emoji)...],
  description)` tuples to grow the store.
- Categories and budget defaults are defined at the top of `app.py` in the
  `CATEGORIES` list and the `seed_budgets` defaults — both can be edited
  without touching the database schema.
