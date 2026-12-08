# Fenêtre « Trafic » : messages MQTT échangés entre la carte et le serveur, en direct (server/traffic.py).
. "$PSScriptRoot\banner.ps1"
Show-CypherBanner "Trafic"
Stop-CypherPrevious "trafic" "traffic.py"
Set-Location "$PSScriptRoot\..\server"
& .\.venv\Scripts\python.exe traffic.py
