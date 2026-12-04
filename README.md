# HomiQ

HomiQ is a real estate marketplace with an AI price estimate. The project includes a web frontend, a SmartHome marketplace API, a Python REST prediction service, and a Java SOAP service.

## Services

| Service | Port | Purpose |
| --- | ---: | --- |
| HomiQ web frontend | 5500 | Property marketplace UI |
| REST prediction API | 8000 | FastAPI service serving price predictions |
| SOAP service | 7000 | JAX-WS service that can call the REST API |
| Marketplace API | 8001 | Accounts, listings, enquiries, and price advisor |
| PostgreSQL primary / replica | 5432 / 5433 | Marketplace database |

The main frontend at `web/index.html` connects to the Marketplace API on port 8001. The additional `web/houseiq.html` page connects directly to the REST API on port 8000.

## Run on Windows

### Requirements

- Docker Desktop, running
- Python 3.10 or newer
- Java 17 or newer
- Maven, only if you need to rebuild the SOAP JAR

### First-time setup

From PowerShell at the repository root, create the Python environment and install the REST service dependencies if `.venv` does not already exist:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\rest-service\requirements.txt
```

If `smarthome\.env` does not exist, create it from the example:

```powershell
Copy-Item .\smarthome\.env.example .\smarthome\.env
```

The SOAP JAR is at `soap-service\target\soap-service-1.0-SNAPSHOT.jar`. If it is missing, build it:

```powershell
Set-Location .\soap-service
mvn clean package
Set-Location ..
```

### Start everything

Make sure Docker Desktop is running, then from the repository root:

```powershell
.\start-all.bat
```

The launcher starts REST, SOAP, the Docker-based Marketplace API and database, and the static web server. It opens the main pages in your browser.

### Open the app and API pages

- HomiQ marketplace: <http://localhost:5500/>
- Direct REST prediction page: <http://localhost:5500/houseiq.html>
- REST API documentation: <http://localhost:8000/docs>
- Marketplace API documentation: <http://localhost:8001/docs>
- SOAP WSDL: <http://localhost:7000/HousePriceService?wsdl>

The Marketplace API may take a little time to become ready on its first Docker build. Refresh the page after its container is running.

## Start the frontend separately

If the backend services are already running, serve the `web` folder from the repository root:

```powershell
.\.venv\Scripts\python.exe -m http.server 5500 --directory .\web
```

Then open <http://localhost:5500/>.

## Stop the services

Close the REST, SOAP, and web server windows. To stop the Marketplace API and PostgreSQL containers, run:

```powershell
Set-Location .\smarthome
docker compose down
Set-Location ..
```

## Machine learning scripts

The repository also contains standalone model experiments:

```powershell
.\.venv\Scripts\python.exe .\DecisionTreeRegressor.py
.\.venv\Scripts\python.exe .\RandomForestRegressor.py
.\.venv\Scripts\python.exe .\xgboostregressor.py
```

The XGBoost script additionally requires the `xgboost` Python package.
