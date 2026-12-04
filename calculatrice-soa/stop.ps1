$ErrorActionPreference = 'Stop'
$RecordPath = Join-Path $PSScriptRoot '.run\processes.json'
if (-not (Test-Path -LiteralPath $RecordPath)) { Write-Output 'Aucune instance enregistrée.'; exit }
$Record = Get-Content -Raw -LiteralPath $RecordPath | ConvertFrom-Json
if ($Record.root -ne $PSScriptRoot) { throw 'Le fichier des processus appartient à un autre projet.' }
foreach ($ProcessId in @($Record.soap,$Record.rest)) {
    $Running = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId"
    if (-not $Running) { continue }
    if (-not $Running.CommandLine.Contains($PSScriptRoot)) { throw "Le PID $ProcessId appartient maintenant à une autre commande ; arrêt annulé." }
    $Children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$ProcessId"
    foreach ($Child in $Children) { Stop-Process -Id $Child.ProcessId -ErrorAction SilentlyContinue }
    Stop-Process -Id $ProcessId -ErrorAction SilentlyContinue
}
Write-Output 'Services Calceo arrêtés.'
