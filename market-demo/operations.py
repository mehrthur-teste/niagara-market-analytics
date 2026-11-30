"""Operational and analytical workflows for the local market simulator."""
from pathlib import Path
import re
import json
from datetime import date, timedelta
from uuid import UUID, uuid4
from typing import Literal

from fastapi import HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field, field_validator

DAY = date(2026, 10, 12)
SEGMENTS = ["Households", "Restaurants"]
MARKET_ROWS = [
    ("River Market", "Niagara", "Niagara Falls", "10 River Lane", "Ontario", "L2E 1A1", "CA", 43.09, -79.08),
    ("Garden Market", "Niagara", "St. Catharines", "25 Garden Lane", "Ontario", "L2R 1A1", "CA", 43.16, -79.25),
    ("Harbour Market", "Hamilton", "Hamilton", "8 Harbour Lane", "Ontario", "L8L 1A1", "CA", 43.27, -79.86),
]
STOCK = [
    ("Orchard Farm", "Apples", "Fruit", 350, 18),
    ("Orchard Farm", "Pears", "Fruit", 425, 3),
    ("Stone Oven", "Whole wheat bread", "Bakery", 550, 12),
    ("Harbour Growers", "Carrots", "Vegetables", 250, 8),
]


# Older demo sessions and clients use Portuguese sample values.
LEGACY_LABELS = {'Cenouras': 'Carrots',
 'Chuva intensa': 'Heavy rain',
 'Famílias': 'Households',
 'Fruta': 'Fruit',
 'Legumes': 'Vegetables',
 'Maçãs': 'Apples',
 'Padaria': 'Bakery',
 'Peras': 'Pears',
 'Pão integral': 'Whole wheat bread',
 'Restaurantes': 'Restaurants',
 'Vento forte': 'High wind'}


def english_label(value):
    return LEGACY_LABELS.get(value, value) if isinstance(value, str) else value


def migrate_labels(db):
    from psycopg import sql

    for table, columns in (("demo_stock", ("product", "category")),
                           ("demo_sale", ("product", "segment")),
                           ("demo_weather", ("conditions",))):
        for column in columns:
            statement = sql.SQL("UPDATE {} SET {} = labels.new FROM unnest(%s::text[], %s::text[]) AS labels(old,new) WHERE {} = labels.old").format(
                sql.Identifier(table), sql.Identifier(column), sql.Identifier(column))
            db.execute(statement, (list(LEGACY_LABELS), list(LEGACY_LABELS.values())))
    for row in db.execute("SELECT period,result FROM demo_batch FOR UPDATE").fetchall():
        result = row["result"]
        changed = False
        for rows in result.values():
            if isinstance(rows, list):
                for item in rows:
                    for key in ("product", "category", "segment"):
                        if item.get(key) in LEGACY_LABELS:
                            item[key] = english_label(item[key])
                            changed = True
        if changed:
            db.execute("UPDATE demo_batch SET result=%s WHERE period=%s", (Jsonb(result),row["period"]))


def populate(db):
    db.execute("TRUNCATE demo_sale, demo_stock, demo_weather, demo_dead, demo_batch, demo_permit, demo_market, demo_vendor")
    with db.cursor() as cur:
        cur.executemany("INSERT INTO demo_market VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", MARKET_ROWS)
        vendors = list(dict.fromkeys(row[0] for row in STOCK))
        for i, vendor in enumerate(vendors):
            market = MARKET_ROWS[i]
            cur.execute("INSERT INTO demo_vendor VALUES (%s,%s,%s,%s,%s,'CA')",
                        (vendor, f"{i+1} Farm Lane", market[2], market[4], market[5]))
            for location in MARKET_ROWS[i:i+2]:
                cur.execute("INSERT INTO demo_permit VALUES (%s,%s)", (vendor, location[0]))
        cur.executemany("INSERT INTO demo_stock VALUES (%s,%s,%s,%s,%s)", STOCK)
        for i in range(98):
            vendor, product, _, price, _ = STOCK[i % len(STOCK)]
            permitted = db.execute("SELECT market FROM demo_permit WHERE vendor=%s ORDER BY market",(vendor,)).fetchall()
            market = permitted[(i//4) % len(permitted)]["market"]
            cur.execute("INSERT INTO demo_sale VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                        (uuid4(), DAY-timedelta(days=i+1), vendor, market, product, SEGMENTS[i%2], 1+i%5, price))


    seed_wind(db)


def seed_wind(db):
    inserted = db.execute("""
        INSERT INTO demo_weather(tick, market, conditions, temperature, sample_wind)
        SELECT tick, 'River Market', 'High wind', 14, true FROM demo_clock WHERE id=1
        ON CONFLICT DO NOTHING RETURNING id
    """).fetchone()
    if inserted:
        db.execute("UPDATE demo_clock SET revision=revision+1 WHERE id=1")


class Location(BaseModel):
    vendor: str
    market: str


class Checkout(Location):
    id: UUID
    product: str
    segment: Literal["Households", "Restaurants"]
    units: int = Field(ge=1, le=999)
    _normalize_labels = field_validator("product", "segment", mode="before")(english_label)


class Supply(BaseModel):
    vendor: str
    product: str
    units: int = Field(ge=1, le=999)
    _normalize_labels = field_validator("product", mode="before")(english_label)


class Weather(BaseModel):
    market: str
    conditions: Literal["Normal", "High wind", "Heavy rain"]
    temperature: int = Field(ge=-65, le=65)
    _normalize_labels = field_validator("conditions", mode="before")(english_label)


def authorize(db, vendor, market):
    if not db.execute("SELECT 1 FROM demo_permit WHERE vendor=%s AND market=%s",(vendor,market)).fetchone():
        raise HTTPException(422, "This vendor is not authorized at this market.")


def register(app, database, record):
    sql = (Path(__file__).resolve().parents[1] / "Task 2 Test Data and Queries.sql").read_text(encoding="utf-8")
    fixture, reports = sql.split("COMMIT;", 1)
    statements = [section.split("*/", 1)[1].strip() for section in re.split(r"(?m)^-- [A-H]\. .*?$", reports)[1:]]

    @app.get("/api/queries/{number}")
    def query(number:int):
        if not 1 <= number <= len(statements):
            raise HTTPException(404)
        with database() as db:
            db.execute("SELECT pg_advisory_xact_lock(876501)")
            db.execute("CREATE SCHEMA IF NOT EXISTS demo_assignment")
            db.execute("SET LOCAL search_path=demo_assignment")
            if not db.execute("SELECT to_regclass('market') AS existing").fetchone()["existing"]:
                db.execute(fixture.split("BEGIN;",1)[1])
            statement = statements[number-1]
            return {"sql":statement, "rows":db.execute(statement).fetchall()}

    def lock(db):
        return db.execute("SELECT tick,revision FROM demo_clock WHERE id=1 FOR UPDATE").fetchone()

    def touch(db):
        db.execute("UPDATE demo_clock SET revision=revision+1 WHERE id=1")

    @app.get("/api/operations")
    def operations():
        with database() as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            return {name: db.execute(query).fetchall() for name,query in {
                "markets":"SELECT * FROM demo_market ORDER BY name",
                "vendors":"SELECT * FROM demo_vendor ORDER BY name",
                "permits":"SELECT * FROM demo_permit ORDER BY vendor,market",
                "stock":"SELECT * FROM demo_stock ORDER BY vendor,product",
                "sales":"SELECT * FROM demo_sale ORDER BY day DESC,id LIMIT 20",
                "weather":"SELECT * FROM demo_weather ORDER BY id DESC",
                "dead":"SELECT * FROM demo_dead ORDER BY tick DESC,id",
                "batch":"SELECT * FROM demo_batch ORDER BY period",
            }.items()}

    @app.post("/api/permit")
    def permit(body: Location):
        with database() as db:
            lock(db)
            if not db.execute("SELECT 1 FROM demo_market,demo_vendor WHERE demo_market.name=%s AND demo_vendor.name=%s",(body.market,body.vendor)).fetchone():
                raise HTTPException(422,"Unknown market or vendor.")
            db.execute("INSERT INTO demo_permit VALUES (%s,%s) ON CONFLICT DO NOTHING",(body.vendor,body.market))
            touch(db)

    @app.post("/api/supply")
    def supply(body: Supply):
        with database() as db:
            lock(db)
            if not db.execute("UPDATE demo_stock SET units=units+%s WHERE vendor=%s AND product=%s RETURNING product",(body.units,body.vendor,body.product)).fetchone():
                raise HTTPException(422,"Unknown product.")
            touch(db)

    @app.post("/api/checkout")
    def checkout(body: Checkout):
        with database() as db:
            clock=lock(db)
            if db.execute("SELECT 1 FROM demo_sale WHERE id=%s",(body.id,)).fetchone():
                return {"duplicate":True}
            authorize(db,body.vendor,body.market)
            stock=db.execute("UPDATE demo_stock SET units=units-%s WHERE vendor=%s AND product=%s AND units>=%s RETURNING cents",
                             (body.units,body.vendor,body.product,body.units)).fetchone()
            if not stock:
                raise HTTPException(409,"Insufficient stock for this sale.")
            if record(db,body.id,body.vendor,body.market,"PAID",stock["cents"]*body.units)["duplicate"]:
                raise HTTPException(409,"Another payment already uses this ID.")
            day=DAY+timedelta(days=(clock["tick"]+10)//86400)
            db.execute("INSERT INTO demo_sale VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                       (body.id,day,body.vendor,body.market,body.product,body.segment,body.units,stock["cents"]))

    @app.post("/api/weather")
    def weather(body: Weather):
        with database() as db:
            clock=lock(db)
            if not db.execute("SELECT 1 FROM demo_market WHERE name=%s",(body.market,)).fetchone():
                raise HTTPException(422,"Unknown market.")
            db.execute("INSERT INTO demo_weather(tick,market,conditions,temperature) VALUES (%s,%s,%s,%s)",
                       (clock["tick"],body.market,body.conditions,body.temperature))
            touch(db)

    @app.post("/api/weather/{identifier}/ack")
    def weather_ack(identifier:int):
        with database() as db:
            lock(db)
            if not db.execute("UPDATE demo_weather SET acknowledged=true WHERE id=%s AND conditions<>'Normal' RETURNING id",(identifier,)).fetchone():
                raise HTTPException(404)
            touch(db)

    @app.post("/api/quarantine")
    def quarantine(body: Location):
        with database() as db:
            clock=lock(db)
            authorize(db,body.vendor,body.market)
            db.execute("INSERT INTO demo_dead VALUES (%s,%s,%s,%s,false)",(uuid4(),body.vendor,body.market,clock["tick"]))
            touch(db)

    @app.post("/api/quarantine/{identifier}/replay")
    def replay(identifier:UUID):
        with database() as db:
            lock(db)
            row=db.execute("SELECT * FROM demo_dead WHERE id=%s",(identifier,)).fetchone()
            if not row:
                raise HTTPException(404)
            if not row["replayed"]:
                record(db,identifier,row["vendor"],row["market"],"FAILED",2750)
                db.execute("UPDATE demo_dead SET replayed=true WHERE id=%s",(identifier,))

    @app.post("/api/batch/{period}")
    def batch(period:Literal["weekly","seasonal"]):
        with database() as db:
            clock=lock(db)
            end=DAY+timedelta(days=clock["tick"]//86400)
            start=end-timedelta(days=6 if period=="weekly" else 89)
            db.execute("""CREATE TEMP TABLE slice ON COMMIT DROP AS
                SELECT s.*,p.category,m.region FROM demo_sale s JOIN demo_stock p USING(vendor,product)
                JOIN demo_market m ON m.name=s.market WHERE s.day BETWEEN %s AND %s""",(start,end))
            queries={
                "region":"SELECT region, sum(units*cents) AS revenue FROM slice GROUP BY region ORDER BY revenue DESC",
                "category":"SELECT category,sum(units) AS units,sum(units*cents) AS revenue FROM slice GROUP BY category ORDER BY revenue DESC",
                "segment":"SELECT segment,category,sum(units*cents) AS revenue FROM slice GROUP BY segment,category ORDER BY segment, revenue DESC",
                "vendors":"SELECT vendor,sum(units*cents) AS revenue FROM slice GROUP BY vendor ORDER BY revenue DESC",
                "forecast":"SELECT market,product,round(sum(units)*7.0/%s,1)::float AS next_week FROM slice GROUP BY market,product ORDER BY market,product",
                "recommendations":"SELECT DISTINCT ON(segment) segment,product,sum(units) AS units FROM slice GROUP BY segment,product ORDER BY segment,units DESC,product",
            }
            result={"start":str(start),"end":str(end)}
            for name,query in queries.items():
                result[name]=db.execute(query,((end-start).days+1,) if name=="forecast" else None).fetchall()
            db.execute("INSERT INTO demo_batch VALUES (%s,%s,%s) ON CONFLICT(period) DO UPDATE SET revision=excluded.revision,result=excluded.result",
                       (period,clock["revision"],Jsonb(result,dumps=lambda value: json.dumps(value,ensure_ascii=False))))
            touch(db)
