# Niagara Market Monitor

A local, single-tenant market simulation built with FastAPI, PostgreSQL and WebSocket. Payments are fictional. The demo simulates the Kafka and AWS workflows. Each payment attempt advances the simulation clock by ten seconds.

## Quick start with the launcher

Install Python 3.12 and start the PostgreSQL server on your computer. On Windows, install Git for Windows to get **Git Bash**. Download or extract the entire project. The top-level folder should contain `run.sh`, `market-demo`, and `Task 2 Test Data and Queries.sql`.

**Windows:** Open the top-level folder in File Explorer and choose **Open Git Bash here** (under **Show more options** on some systems). **macOS or Linux:** open a terminal in the same folder. Run:

```bash
bash run.sh
```

Enter your local PostgreSQL password when prompted. The launcher defaults to the `postgres` user on port `5432`. It creates a Python virtual environment, installs the dependencies, creates the dedicated `niagara_demo` database if needed, and starts the API and dashboard. The first install needs an internet connection. The default database setup requires a role with permission to create a database on the first run.

When the terminal shows **Application startup complete**, open [the dashboard](http://127.0.0.1:8765) or [the API documentation](http://127.0.0.1:8765/docs). Leave the terminal open. Press **Ctrl+C** to stop and use the same command to start again. Existing simulation data is retained.

### Other local configurations

- If PostgreSQL uses a different account or port, run `PGUSER=myuser PGPORT=5433 bash run.sh` with your values. Press Enter at the password prompt if your local authentication is already configured.
- To use an existing dedicated database, set `DATABASE_URL` before launching. The script skips database creation. The selected user must be able to create tables and schemas in that database.
- If the dashboard port is busy, run `DEMO_PORT=8766 bash run.sh` and open the address printed in the terminal.

## Windows without Git Bash (PowerShell)

Install Python 3.12 for Windows with the Python launcher, and PostgreSQL with its local database server running. These commands assume the default PostgreSQL administrator account (`postgres`) and port (5432). Open PowerShell in the extracted project folder containing both `market-demo` and `Task 2 Test Data and Queries.sql`. Keep the SQL file there so the eight assignment queries can load.

On the first run, install the Python dependencies:

```powershell
cd .\market-demo
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Set the connection in this PowerShell window. Enter the password chosen during PostgreSQL installation when prompted.

```powershell
$env:PGPASSWORD = (Get-Credential -UserName postgres -Message 'Enter your local PostgreSQL password').GetNetworkCredential().Password
$env:DATABASE_URL = 'postgresql://postgres@127.0.0.1:5432/niagara_demo'
```

Create the dedicated database once. Skip this command if `niagara_demo` already exists.

```powershell
.\.venv\Scripts\python.exe -c "import psycopg; db = psycopg.connect('postgresql://postgres@127.0.0.1:5432/postgres', autocommit=True); db.execute('CREATE DATABASE niagara_demo'); db.close()"
```

Start the API and dashboard together:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8765
```

Open [the dashboard](http://127.0.0.1:8765) or [the interactive API documentation](http://127.0.0.1:8765/docs). Keep PowerShell open while testing. Press Ctrl+C to stop. For subsequent sessions, open PowerShell in `market-demo`, set the connection again, and run the start command. The app creates and seeds its tables automatically on the first launch.

## Manual setup on macOS and Linux

Start with an empty PostgreSQL database dedicated to the demo. Run these commands from this directory.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL='postgresql://localhost/niagara_demo'
uvicorn app:app --host 127.0.0.1 --port 8765
```

Open [the dashboard](http://127.0.0.1:8765). To test a high-priority alert, generate three failed payments at one market and three at another for the same vendor. Open Alerts to acknowledge the incident. Advancing the clock by ten minutes closes the window.

The demo includes checkout, inventory replenishment, vendor authorizations, a market map, weather observations, incident alerts, quarantine and replay, and reports covering seven or ninety days. Demand forecasts use historical averages. Product recommendations use purchase volume by customer segment. Replay uses the simulation time when an event is reprocessed.

The eight assignment queries use the original SQL file in the parent directory and a separate PostgreSQL schema. Reset simulation restores the operational demo tables to their initial sample data.
