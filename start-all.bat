@echo off
setlocal
set "SOA_DIR=%~dp0"
set "PYTHON=%SOA_DIR%.venv\Scripts\python.exe"
set "SOAP_JAR=%SOA_DIR%soap-service\target\soap-service-1.0-SNAPSHOT.jar"

if not exist "%PYTHON%" (
    echo Python virtual environment not found at "%PYTHON%".
    echo Create it with: py -m venv .venv
    echo Then install REST requirements with: .venv\Scripts\python.exe -m pip install -r rest-service\requirements.txt
    pause
    exit /b 1
)

echo Starting HouseIQ REST service on port 8000...
start "HouseIQ REST" "%PYTHON%" -m uvicorn main:app --app-dir "%SOA_DIR%rest-service" --host 0.0.0.0 --port 8000 --reload

timeout /t 5 /nobreak >nul

if exist "%SOAP_JAR%" (
    echo Starting HouseIQ SOAP service on port 7000...
    start "HouseIQ SOAP" java -jar "%SOAP_JAR%"
) else (
    echo SOAP JAR not found: "%SOAP_JAR%"
    echo Build it with: cd soap-service ^&^& mvn clean package
)

if exist "%SOA_DIR%smarthome\docker-compose.yml" (
    echo Starting SmartHome API and PostgreSQL with Docker...
    pushd "%SOA_DIR%smarthome"
    docker compose up --build -d
    if errorlevel 1 (
        echo Docker startup failed. Check Docker Desktop and ports 5432, 5433, and 8001.
    ) else (
        echo SmartHome API should be available at http://localhost:8001/docs
    )
    popd
)

echo Starting web server on port 5500...
start "HouseIQ Web" "%PYTHON%" -m http.server 5500 --directory "%SOA_DIR%web"

timeout /t 5 /nobreak >nul
start "" "http://localhost:5500/"
start "" "http://localhost:8000/docs"
start "" "http://localhost:8001/docs"
start "" "http://localhost:7000/HousePriceService?wsdl"

echo.
echo Web app:       http://localhost:5500/
echo HouseIQ page:  http://localhost:5500/houseiq.html
echo REST docs:     http://localhost:8000/docs
echo SmartHome API: http://localhost:8001/docs
echo SOAP WSDL:     http://localhost:7000/HousePriceService?wsdl
echo.
echo Close the service windows to stop REST, SOAP, and the web server.
echo Stop SmartHome containers later with: cd smarthome ^&^& docker compose down
pause
