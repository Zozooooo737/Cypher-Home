# Fenêtre « Serveur » : attend MongoDB et Mosquitto, affiche les adresses du dashboard (réseau local et Tailscale
# Funnel, état lu sans rien modifier), puis lance server/main.py (requêtes HTTP, lignes [mqtt], [mail]...).
. "$PSScriptRoot\banner.ps1"
Show-CypherBanner "Serveur"

if (-not (Wait-CypherPort 27018)) { Stop-Cypher "serveur" "mongodb" }
Write-CypherValue "serveur" "mongodb" "joignable"
if (-not (Wait-CypherPort 1883)) { Stop-Cypher "serveur" "mosquitto" }
Write-CypherValue "serveur" "mosquitto" "joignable"

# Adresse du PC sur le réseau de la route par défaut (partage de connexion de l'iPhone).
$route = Get-NetRoute -DestinationPrefix 0.0.0.0/0 | Sort-Object RouteMetric | Select-Object -First 1
$ip = (Get-NetIPAddress -InterfaceIndex $route.ifIndex -AddressFamily IPv4).IPAddress
Write-CypherValue "serveur" "dashboard local" "http://${ip}:8000" "Cyan"
$funnel = (tailscale funnel status 2>$null | Select-String "^(https://\S+) \(Funnel on\)").Matches
if ($funnel) { Write-CypherValue "tailscale" "funnel" $funnel[0].Groups[1].Value "Cyan" }
else { Write-CypherValue "tailscale" "funnel" "inactif" "Yellow" }

Stop-CypherPrevious "serveur" "main.py"
Write-Host ""
Set-Location "$PSScriptRoot\..\server"
& .\.venv\Scripts\python.exe main.py
