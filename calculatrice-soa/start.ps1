param([switch]$Rebuild)
$ErrorActionPreference = 'Stop'
$ProjectRoot = $PSScriptRoot
$PythonPath = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $PythonPath)) {
    $PythonPath = Join-Path (Split-Path $ProjectRoot -Parent) '.tools-venv\Scripts\python.exe'
}
if (-not (Test-Path -LiteralPath $PythonPath)) { $PythonPath = (Get-Command python -ErrorAction Stop).Source }
$Compiler = Get-Command javac -ErrorAction SilentlyContinue
if ($env:JAVA_HOME -and (Test-Path -LiteralPath (Join-Path $env:JAVA_HOME 'bin\java.exe'))) {
    $JavaPath = Join-Path $env:JAVA_HOME 'bin\java.exe'
} elseif ($Compiler) {
    $JavaPath = Join-Path (Split-Path $Compiler.Source) 'java.exe'
} else { throw 'Installez JDK 17 et configurez JAVA_HOME.' }
$Jar = Join-Path $ProjectRoot 'soap-service\target\calculatrice-soap.jar'
if ($Rebuild -or -not (Test-Path -LiteralPath $Jar)) {
    & $PythonPath -X utf8 (Join-Path $ProjectRoot 'scripts\build_java.py')
    if ($LASTEXITCODE -ne 0) { throw 'La compilation a échoué.' }
}
foreach ($Port in @(8100,7100)) {
    $Probe = [System.Net.Sockets.TcpClient]::new()
    try { $Probe.Connect('127.0.0.1',$Port); throw "Le port $Port est déjà utilisé. Arrêtez l’instance existante avant de relancer." }
    catch [System.Net.Sockets.SocketException] { }
    finally { $Probe.Dispose() }
}
$RunDir = Join-Path $ProjectRoot '.run'
New-Item -ItemType Directory -Force -Path $RunDir | Out-Null
$RestProcess = $null
$SoapProcess = $null
function Wait-Http([string]$Url) {
    for ($Attempt=0; $Attempt -lt 80; $Attempt++) {
        try { $null = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 1; return } catch { Start-Sleep -Milliseconds 250 }
    }
    throw "Service indisponible : $Url. Consultez .run/*.log."
}
try {
    $RestArgs = @('-X','utf8','-m','uvicorn','main:app','--app-dir',('"'+(Join-Path $ProjectRoot 'rest-service')+'"'),'--host','127.0.0.1','--port','8100')
    $RestProcess = Start-Process -FilePath $PythonPath -ArgumentList $RestArgs -WorkingDirectory $ProjectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $RunDir 'rest.log') -RedirectStandardError (Join-Path $RunDir 'rest-error.log')
    Wait-Http 'http://127.0.0.1:8100/health'
    $SoapProcess = Start-Process -FilePath $JavaPath -ArgumentList @('-Dfile.encoding=UTF-8','-jar',('"'+$Jar+'"')) -WorkingDirectory $ProjectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $RunDir 'soap.log') -RedirectStandardError (Join-Path $RunDir 'soap-error.log')
    Wait-Http 'http://127.0.0.1:8100/registry/CalculatorService'
    Wait-Http 'http://127.0.0.1:7100/CalculatorService?wsdl'
    @{root=$ProjectRoot;rest=$RestProcess.Id;soap=$SoapProcess.Id} | ConvertTo-Json | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $RunDir 'processes.json')
    Write-Output 'Calceo est prêt : http://127.0.0.1:8100/'
    Write-Output 'Présentation narrée : http://127.0.0.1:8100/presentation.html'
    Write-Output 'Arrêter : .\stop.ps1'
} catch {
    foreach ($Process in @($SoapProcess,$RestProcess)) { if ($Process -and -not $Process.HasExited) { Stop-Process -Id $Process.Id -ErrorAction SilentlyContinue } }
    throw
}
