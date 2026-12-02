# Niagara Market Monitor

This repository accompanies the MCAI510 group report *Designing a Scalable Data Platform for a Regional Smart Market Network*. The local demo uses a Python API, PostgreSQL and WebSocket to simulate checkout, inventory changes and payment alerts across three Ontario markets. Kafka and AWS appear in the proposed architecture and are simulated in the demo.

## Run the demo

1. Install Python 3.12 and PostgreSQL. Start the local PostgreSQL service. On Windows, install Git for Windows for its Git Bash terminal.
2. Choose **Code → Download ZIP** on GitHub and extract the folder, or clone the repository. Open the folder containing `run.sh` in Git Bash on Windows or a terminal on macOS or Linux.
3. Run the command below. When prompted, enter the password for the local PostgreSQL account. The default is user `postgres` on port `5432`.

```bash
bash run.sh
```

The launcher installs the Python dependencies and creates the dedicated `niagara_demo` database on the first run. Once the terminal shows **Application startup complete**, open the [dashboard](http://127.0.0.1:8765) or the [interactive API documentation](http://127.0.0.1:8765/docs). Keep the terminal open while testing. Press **Ctrl+C** to stop.

For PowerShell commands, alternative database settings and port configuration, see the [setup guide](market-demo/README.md).

## Try a payment alert

On **Overview**, select **Orchard Farm** and **River Market**. Generate three failed payments, switch to **Garden Market** with the same vendor, and generate three more. The sixth failure within ten simulated minutes creates a high-priority incident. Open **Alerts** to acknowledge it.

Open **SQL queries** to run the eight assignment queries against their original test data. These queries use a separate PostgreSQL schema so the results remain reproducible as you change the simulation.

## Assignment files

- [Group 3 final report (PDF)](MCAI510_THA2_Group03_Report.pdf)
- [Group 3 query appendix (Word)](MCAI510_THA2_Group03_QueryAppendix.docx)
- [PostgreSQL schema, test data and eight queries](Task%202%20Test%20Data%20and%20Queries.sql)
