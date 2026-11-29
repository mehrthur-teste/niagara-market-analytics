-- Synthetic fixture for an empty PostgreSQL database. 
BEGIN;

CREATE TABLE Market (
    market_id INTEGER PRIMARY KEY, market_name TEXT, region TEXT, city TEXT
);
CREATE TABLE Vendor (
    vendor_id INTEGER PRIMARY KEY, vendor_name TEXT, vendor_type TEXT, region TEXT
);
CREATE TABLE ProductCategory (
    product_category_id INTEGER PRIMARY KEY, product_category_name TEXT
);
CREATE TABLE Product (
    product_id INTEGER PRIMARY KEY, product_name TEXT,
    product_category_id INTEGER REFERENCES ProductCategory
);
CREATE TABLE Customer (
    customer_id INTEGER PRIMARY KEY, customer_segment TEXT, region TEXT
);
CREATE TABLE CustomerPurchases (
    purchase_id INTEGER PRIMARY KEY, market_date DATE,
    market_id INTEGER REFERENCES Market, vendor_id INTEGER REFERENCES Vendor,
    customer_id INTEGER REFERENCES Customer, product_id INTEGER REFERENCES Product,
    quantity INTEGER, unit_price DECIMAL(10,2), payment_status TEXT
);
CREATE TABLE VendorInventory (
    inventory_id INTEGER PRIMARY KEY, market_date DATE, vendor_id INTEGER REFERENCES Vendor,
    product_id INTEGER REFERENCES Product, quantity_available INTEGER
);
CREATE TABLE PaymentEvents (
    event_id INTEGER PRIMARY KEY, event_time TIMESTAMP, market_id INTEGER REFERENCES Market,
    vendor_id INTEGER REFERENCES Vendor, terminal_id INTEGER, payment_status TEXT,
    amount DECIMAL(10,2), failure_reason TEXT
);
CREATE TABLE WeatherEvents (
    event_id INTEGER PRIMARY KEY, event_time TIMESTAMP, market_id INTEGER REFERENCES Market,
    temperature DECIMAL(5,2), precipitation DECIMAL(5,2), wind_speed DECIMAL(5,2),
    alert_type TEXT
);
CREATE TABLE OperationalAlerts (
    alert_id INTEGER PRIMARY KEY, event_time TIMESTAMP, market_id INTEGER REFERENCES Market,
    alert_type TEXT, severity TEXT, status TEXT
);

INSERT INTO Market (market_id, market_name, region, city) VALUES
    (1, 'River Market', 'Niagara', 'Niagara Falls'),
    (2, 'Garden Market', 'Niagara', 'St. Catharines'),
    (3, 'Harbour Market', 'Hamilton', 'Hamilton');

INSERT INTO Vendor (vendor_id, vendor_name, vendor_type, region) VALUES
    (1, 'Orchard Farm', 'Grower', 'Niagara'),
    (2, 'Stone Oven', 'Bakery', 'Niagara'),
    (3, 'Harbour Growers', 'Grower', 'Hamilton'),
    (4, 'Maple Stall', 'Producer', 'Hamilton');

INSERT INTO ProductCategory (product_category_id, product_category_name) VALUES
    (1, 'Produce'), (2, 'Bakery');

INSERT INTO Product (product_id, product_name, product_category_id) VALUES
    (1, 'Apples', 1), (2, 'Bread', 2), (3, 'Carrots', 1);

INSERT INTO Customer (customer_id, customer_segment, region) VALUES
    (1, 'Household', 'Niagara'), (2, 'Restaurant', 'Hamilton');

INSERT INTO CustomerPurchases
    (purchase_id, market_date, market_id, vendor_id, customer_id,
     product_id, quantity, unit_price, payment_status)
VALUES
    (1, '2026-10-10', 1, 1, 1, 1, 10, 3.00, 'PAID'),
    (2, '2026-10-10', 1, 2, 1, 2,  2, 5.00, 'PAID'),
    (3, '2026-10-11', 2, 1, 2, 1, 10, 3.00, 'PAID'),
    (4, '2026-10-11', 3, 3, 2, 3, 15, 2.00, 'PAID'),
    (5, '2026-10-11', 3, 4, 1, 1,  2, 3.00, 'PAID'),
    (6, '2026-10-11', 2, 2, 2, 2, 20, 5.00, 'FAILED'),
    (7, '2026-10-12', 1, 1, 1, 1,  1, 3.00, 'PAID');

INSERT INTO VendorInventory
    (inventory_id, market_date, vendor_id, product_id, quantity_available)
VALUES
    (1, '2026-10-10', 1, 1, 2),
    (2, '2026-10-10', 1, 3, 1),
    (3, '2026-10-10', 2, 2, 5),
    (4, '2026-10-11', 3, 3, 1);

INSERT INTO PaymentEvents
    (event_id, event_time, market_id, vendor_id, terminal_id,
     payment_status, amount, failure_reason)
VALUES
    (1, '2026-10-10 09:00:00', 1, 1, 11, 'FAILED', 30.00, 'Offline'),
    (2, '2026-10-10 09:02:00', 1, 1, 11, 'FAILED', 30.00, 'Offline'),
    (3, '2026-10-10 09:04:00', 1, 1, 11, 'FAILED', 30.00, 'Offline'),
    (4, '2026-10-10 09:06:00', 1, 1, 11, 'PAID',   30.00, NULL),
    (5, '2026-10-10 09:09:00', 2, 2, 22, 'PAID',   10.00, NULL),
    (6, '2026-10-10 09:11:00', 3, 3, 33, 'FAILED', 30.00, 'Declined'),
    (7, '2026-10-11 09:12:00', 2, 2, 22, 'FAILED',  5.00, 'Offline'),
    (8, '2026-10-11 09:14:00', 2, 1, 11, 'PAID',   30.00, NULL),
    (9, '2026-10-12 00:00:00', 1, 1, 11, 'FAILED',  3.00, 'Offline');

INSERT INTO WeatherEvents
    (event_id, event_time, market_id, temperature, precipitation, wind_speed, alert_type)
VALUES
    (1, '2026-10-10 08:00:00', 1, 12, 8, 45, 'HIGH_WIND'),
    (2, '2026-10-10 09:00:00', 1, 12, 9, 50, 'HEAVY_RAIN'),
    (3, '2026-10-10 08:00:00', 2, 13, 0, 10, NULL),
    (4, '2026-10-10 08:00:00', 3, 11, 4, 32, 'HIGH_WIND'),
    (5, '2026-10-11 09:00:00', 2, 14, 0, 10, 'HIGH_WIND');

INSERT INTO OperationalAlerts (alert_id, event_time, market_id, alert_type, severity, status)
VALUES (1, '2026-10-10 08:05:00', 1, 'WEATHER', 'HIGH', 'OPEN');

COMMIT;

-- A. Total sales by vendor
/*
Purpose: Show paid sales by vendor for the selected date range.
Tables and joins: Join CustomerPurchases to Vendor by vendor_id.
Filters: Keep PAID rows from October 10 inclusive to October 12 exclusive.
Aggregation: Sum quantity times unit_price by vendor ID and name.
Result: One revenue total for each vendor with qualifying sales.
*/
SELECT v.vendor_id, v.vendor_name, SUM(p.quantity * p.unit_price) AS total_sales
FROM CustomerPurchases AS p
JOIN Vendor AS v ON v.vendor_id = p.vendor_id
WHERE p.payment_status = 'PAID'
  AND p.market_date >= DATE '2026-10-10' AND p.market_date < DATE '2026-10-12'
GROUP BY v.vendor_id, v.vendor_name
ORDER BY total_sales DESC, v.vendor_id;

-- B. Top 10 categories by revenue
/*
Purpose: Find the product categories with the highest paid revenue.
Tables and joins: Join CustomerPurchases to Product by product_id and
    Product to ProductCategory by product_category_id.
Filters: Keep PAID purchases.
Aggregation: Sum quantity times unit_price by category ID and name.
Result: Return up to 10 categories in descending revenue order, breaking ties by ID.
*/
SELECT c.product_category_id, c.product_category_name,
       SUM(p.quantity * p.unit_price) AS revenue
FROM CustomerPurchases AS p
JOIN Product AS pr ON pr.product_id = p.product_id
JOIN ProductCategory AS c ON c.product_category_id = pr.product_category_id
WHERE p.payment_status = 'PAID'
GROUP BY c.product_category_id, c.product_category_name
ORDER BY revenue DESC, c.product_category_id
LIMIT 10;

-- C. Vendors with low inventory
/*
Purpose: List vendors with any product below the chosen stock threshold.
Tables and joins: Match VendorInventory to Vendor by vendor_id using EXISTS.
Filters: Match the selected date and require quantity_available < threshold.
Aggregation: None. EXISTS returns each qualifying vendor only once.
Result: Each returned vendor has at least one matching low-stock row.
*/
SELECT v.vendor_id, v.vendor_name
FROM Vendor AS v
WHERE EXISTS (
    SELECT 1
    FROM VendorInventory AS i
    WHERE i.vendor_id = v.vendor_id AND i.market_date = DATE '2026-10-10'
      AND i.quantity_available < 5
)
ORDER BY v.vendor_id;

-- D. Total sales by market region and date
/*
Purpose: Report daily paid sales by the region where each purchase occurred.
Tables and joins: Join CustomerPurchases to Market by market_id.
Filters: Keep PAID purchases.
Aggregation: Sum quantity times unit_price by market region and market date.
Result: One revenue total per observed region and date.
*/
SELECT m.region, p.market_date, SUM(p.quantity * p.unit_price) AS total_sales
FROM CustomerPurchases AS p
JOIN Market AS m ON m.market_id = p.market_id
WHERE p.payment_status = 'PAID'
GROUP BY m.region, p.market_date
ORDER BY p.market_date, m.region;

-- E. Payment failure rate by vendor
/*
Purpose: Calculate each vendor's share of failed payment attempts.
Tables and joins: Join PaymentEvents to Vendor by vendor_id.
Filters: Keep attempts from October 10 inclusive to October 12 exclusive.
Aggregation: Count failed events and divide by all attempts for the vendor.
Result: One percentage per vendor with attempts, including zero-failure vendors.
*/
SELECT v.vendor_id, v.vendor_name, COUNT(*) AS attempts,
       SUM(CASE WHEN e.payment_status = 'FAILED' THEN 1 ELSE 0 END) AS failures,
       100.0 * SUM(CASE WHEN e.payment_status = 'FAILED' THEN 1 ELSE 0 END)
           / COUNT(*) AS failure_rate_pct
FROM PaymentEvents AS e
JOIN Vendor AS v ON v.vendor_id = e.vendor_id
WHERE e.event_time >= TIMESTAMP '2026-10-10 00:00:00'
  AND e.event_time < TIMESTAMP '2026-10-12 00:00:00'
GROUP BY v.vendor_id, v.vendor_name
ORDER BY v.vendor_id;

-- F. Purchasing totals by segment and category
/*
Purpose: Compare paid purchasing totals across segments and categories.
Tables and joins: Join CustomerPurchases to Customer by customer_id, to
    Product by product_id and then to ProductCategory by product_category_id.
Filters: Keep PAID purchases.
Aggregation: Sum units and revenue by customer segment and category ID/name.
Result: One row per observed segment and category with both totals.
*/
SELECT cu.customer_segment, c.product_category_id, c.product_category_name,
       SUM(p.quantity) AS total_units, SUM(p.quantity * p.unit_price) AS total_spend
FROM CustomerPurchases AS p
JOIN Customer AS cu ON cu.customer_id = p.customer_id
JOIN Product AS pr ON pr.product_id = p.product_id
JOIN ProductCategory AS c ON c.product_category_id = pr.product_category_id
WHERE p.payment_status = 'PAID'
GROUP BY cu.customer_segment, c.product_category_id, c.product_category_name
ORDER BY cu.customer_segment, c.product_category_id;

-- G. Weather alerts on above-average failure days
/*
Purpose: Find market dates with a weather alert and unusually many failures.
Tables and joins: Join daily payment counts to Market by market_id. Use
    EXISTS to match WeatherEvents by market_id and calendar day. The fixture
    uses a shared reporting time zone.
Filters: Require a nonblank alert_type and a count strictly above the
    same day's network mean across markets with observed payment activity.
Aggregation: Count failures per market-day, including zero, then average by day.
Result: List each qualifying market-day once, even with repeated weather alerts.
*/
WITH market_day AS (
    SELECT market_id, CAST(event_time AS DATE) AS activity_day,
           SUM(CASE WHEN payment_status = 'FAILED' THEN 1 ELSE 0 END) AS failures
    FROM PaymentEvents
    GROUP BY market_id, CAST(event_time AS DATE)
),
daily_baseline AS (
    SELECT activity_day, AVG(failures) AS average_failures
    FROM market_day
    GROUP BY activity_day
)
SELECT m.market_id, m.market_name, d.activity_day, d.failures, b.average_failures
FROM market_day AS d
JOIN daily_baseline AS b ON b.activity_day = d.activity_day
JOIN Market AS m ON m.market_id = d.market_id
WHERE d.failures > b.average_failures
  AND EXISTS (
      SELECT 1
      FROM WeatherEvents AS w
      WHERE w.market_id = d.market_id AND CAST(w.event_time AS DATE) = d.activity_day
        AND NULLIF(TRIM(w.alert_type), '') IS NOT NULL
  )
ORDER BY d.activity_day, m.market_id;

-- H. Vendors above their own region's average sales
/*
Purpose: Compare each vendor's paid sales with the average in its home region.
Tables and joins: LEFT JOIN Vendor to CustomerPurchases by vendor_id.
Filters: Apply PAID in the join so vendors with no paid sales contribute zero.
Aggregation: Sum revenue by vendor, then use a regional average over vendor totals.
Result: Return vendors strictly above their regional average.
*/
WITH vendor_sales AS (
    SELECT v.vendor_id, v.vendor_name, v.region,
           COALESCE(SUM(p.quantity * p.unit_price), 0) AS total_sales
    FROM Vendor AS v
    LEFT JOIN CustomerPurchases AS p
      ON p.vendor_id = v.vendor_id AND p.payment_status = 'PAID'
    GROUP BY v.vendor_id, v.vendor_name, v.region
),
regional_comparison AS (
    SELECT vendor_id, vendor_name, region, total_sales,
           AVG(total_sales) OVER (PARTITION BY region) AS regional_average
    FROM vendor_sales
)
SELECT vendor_id, vendor_name, region, total_sales, regional_average
FROM regional_comparison
WHERE total_sales > regional_average
ORDER BY region, total_sales DESC, vendor_id;
