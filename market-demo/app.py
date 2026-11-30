"""Local, single-tenant payment simulator. Start with uvicorn app:app."""
from operations import authorize, populate, register, seed_wind, migrate_labels
import asyncio
import os
import random
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

VENDORS = ["Orchard Farm", "Stone Oven", "Harbour Growers"]
MARKETS = ["River Market", "Garden Market", "Harbour Market"]
WINDOW = 600


def database():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, client_encoding="UTF8")


def seed(db):
    rng = random.Random(42)
    db.execute("TRUNCATE demo_event, demo_alert")
    db.execute("UPDATE demo_clock SET tick=43200, revision=revision+1 WHERE id=1")
    for n in range(96):
        db.execute("INSERT INTO demo_event VALUES (%s,%s,%s,%s,%s,%s)",
                   (uuid4(), 28800 + n*145, rng.choice(VENDORS), rng.choice(MARKETS),
                    "FAILED" if n % 19 == 0 else "PAID", rng.randrange(250, 8900)))


@asynccontextmanager
async def lifespan(app):
    with database() as db:
        db.execute("CREATE TABLE IF NOT EXISTS demo_clock (id int PRIMARY KEY, tick int NOT NULL, revision bigint NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS demo_event (id uuid PRIMARY KEY, tick int NOT NULL, vendor text NOT NULL, market text NOT NULL, status text NOT NULL, cents int NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS demo_alert (id uuid PRIMARY KEY, tick int NOT NULL, vendor text NOT NULL, acknowledged boolean NOT NULL DEFAULT false, active boolean NOT NULL DEFAULT true)")
        initial = db.execute("INSERT INTO demo_clock VALUES (1,43200,0) ON CONFLICT DO NOTHING RETURNING id").fetchone()
        db.execute((Path(__file__).with_name("platform.sql")).read_text(encoding="utf-8"))
        if not db.execute("SELECT 1 FROM demo_market LIMIT 1").fetchone():
            populate(db)
        else:
            migrate_labels(db)
            seed_wind(db)
        if initial:
            seed(db)
    yield


app = FastAPI(title="Niagara Market Monitor", lifespan=lifespan)


class Payment(BaseModel):
    id: UUID
    vendor: str
    market: str
    status: Literal["PAID", "FAILED"]


def failures(db, vendor, tick):
    return db.execute("SELECT count(*) AS n FROM demo_event WHERE vendor=%s AND status='FAILED' AND tick>%s AND tick<=%s", (vendor,tick-WINDOW,tick)).fetchone()["n"]


@app.get("/api/state")
def state():
    with database() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        clock = db.execute("SELECT tick, revision FROM demo_clock WHERE id=1").fetchone()
        events = db.execute("SELECT * FROM demo_event ORDER BY tick DESC,id LIMIT 100").fetchall()
        alerts = db.execute("SELECT * FROM demo_alert ORDER BY tick DESC").fetchall()
        stats = db.execute("SELECT count(*) AS attempts, count(*) FILTER(WHERE status='FAILED') AS failed, coalesce(sum(cents) FILTER(WHERE status='PAID'),0) AS revenue FROM demo_event").fetchone()
        buckets = db.execute("SELECT (tick/900)*900 AS time, count(*) AS attempts, count(*) FILTER(WHERE status='FAILED') AS failed FROM demo_event GROUP BY 1 ORDER BY 1").fetchall()
        return dict(**clock,events=events,alerts=alerts,stats=stats,buckets=buckets,vendors=VENDORS,markets=MARKETS,counts={v:failures(db,v,clock['tick']) for v in VENDORS})


@app.post("/api/events")
def emit(event: Payment):
    if event.vendor not in VENDORS or event.market not in MARKETS:
        raise HTTPException(422, "Invalid vendor or market")
    with database() as db:
        return record(db,event.id,event.vendor,event.market,event.status,2750)


def record(db, identifier, vendor, market, status, cents):
    authorize(db,vendor,market)
    tick = db.execute("SELECT tick FROM demo_clock WHERE id=1 FOR UPDATE").fetchone()["tick"]
    if db.execute("SELECT id FROM demo_event WHERE id=%s", (identifier,)).fetchone():
        return {"duplicate": True}
    tick += 10
    for candidate in VENDORS:
        if failures(db,candidate,tick)<6:
            db.execute("UPDATE demo_alert SET active=false WHERE active AND vendor=%s",(candidate,))
    db.execute("INSERT INTO demo_event VALUES (%s,%s,%s,%s,%s,%s)",(identifier,tick,vendor,market,status,cents))
    if status=="FAILED" and failures(db,vendor,tick)==6:
        db.execute("INSERT INTO demo_alert (id,tick,vendor) VALUES (%s,%s,%s)",(uuid4(),tick,vendor))
    db.execute("UPDATE demo_clock SET tick=%s,revision=revision+1 WHERE id=1",(tick,))
    return {"duplicate":False}


@app.post("/api/advance")
def advance():
    with database() as db:
        db.execute("UPDATE demo_clock SET tick=tick+600,revision=revision+1 WHERE id=1")
        db.execute("UPDATE demo_alert SET active=false WHERE active")
    return {"ok":True}


@app.post("/api/reset")
def reset():
    with database() as db:
        db.execute("SELECT id FROM demo_clock WHERE id=1 FOR UPDATE")
        seed(db)
        populate(db)
    return {"ok":True}


@app.post("/api/alerts/{alert_id}/ack")
def ack(alert_id: UUID):
    with database() as db:
        db.execute("UPDATE demo_clock SET revision=revision+1 WHERE id=1")
        if not db.execute("UPDATE demo_alert SET acknowledged=true WHERE id=%s RETURNING id",(alert_id,)).fetchone():
            raise HTTPException(404)
    return {"ok":True}


@app.websocket("/ws")
async def updates(ws: WebSocket):
    await ws.accept()
    revision = None
    def current():
        with database() as db:
            return db.execute("SELECT revision FROM demo_clock WHERE id=1").fetchone()["revision"]
    try:
        while True:
            value=await asyncio.to_thread(current)
            await ws.send_json({"revision":value,"changed":value!=revision})
            revision=value
            await asyncio.sleep(1)
    except (WebSocketDisconnect, RuntimeError, OSError):
        return


register(app, database, record)

app.mount("/", StaticFiles(directory=Path(__file__).parent/"static", html=True), name="site")
