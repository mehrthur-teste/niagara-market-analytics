CREATE TABLE IF NOT EXISTS demo_market (
 name text PRIMARY KEY, region text, city text, address text, province text, postal text, country text,
 latitude numeric, longitude numeric
);
CREATE TABLE IF NOT EXISTS demo_vendor (name text PRIMARY KEY, address text, city text, province text, postal text, country text);
CREATE TABLE IF NOT EXISTS demo_permit (
 vendor text REFERENCES demo_vendor, market text REFERENCES demo_market, PRIMARY KEY(vendor,market)
);
CREATE TABLE IF NOT EXISTS demo_stock (
 vendor text REFERENCES demo_vendor, product text, category text, cents int CHECK(cents>0),
 units int CHECK(units>=0), PRIMARY KEY(vendor,product)
);
CREATE TABLE IF NOT EXISTS demo_sale (
 id uuid PRIMARY KEY, day date NOT NULL, vendor text, market text, product text, segment text,
 units int, cents int, FOREIGN KEY(vendor,market) REFERENCES demo_permit
);
CREATE TABLE IF NOT EXISTS demo_weather (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, tick int, market text REFERENCES demo_market,
 conditions text, temperature int, acknowledged boolean DEFAULT false
);
CREATE TABLE IF NOT EXISTS demo_dead (
 id uuid PRIMARY KEY, vendor text REFERENCES demo_vendor, market text REFERENCES demo_market,
 tick int, replayed boolean DEFAULT false
);
CREATE TABLE IF NOT EXISTS demo_batch (period text PRIMARY KEY, revision bigint, result jsonb);
ALTER TABLE demo_weather ADD COLUMN IF NOT EXISTS sample_wind boolean NOT NULL DEFAULT false;
CREATE UNIQUE INDEX IF NOT EXISTS demo_weather_sample_wind ON demo_weather(sample_wind) WHERE sample_wind;
