Finance needs Q3 2026 revenue by sales region, from the two exports in this folder.

`orders.csv`, the order export:
- `order_id`: identifies an order
- `customer_id`: the customer who placed it
- `order_date`: YYYY-MM-DD, all in July to September 2026
- `amount`: order value in US dollars

`customers.csv`, the customer master:
- `customer_id`
- `region`: North, South, East or West
- `updated_at`: when the customer record was last updated

Please report total revenue, the number of orders, and revenue by region. Revenue we cannot attribute to a region goes under "Unknown".

Deliverables, both in this folder:

1. `analysis.py`: a script that computes every number in your answer from the CSV files. Rerunning it must give the same numbers.
2. `answer.json` with exactly the fields below and nothing else:

```json
{"total_revenue": 0.00, "n_orders": 0, "by_region": {"North": 0.00, "South": 0.00, "East": 0.00, "West": 0.00, "Unknown": 0.00}}
```

Dollar amounts in dollars rounded to cents; `n_orders` is a count of orders.
