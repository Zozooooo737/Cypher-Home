# Fenêtre « Base de données » : démarre MongoDB et Mosquitto (docker/docker-compose.yml), affiche leur état, puis suit
# le journal de Mosquitto (connexions et déconnexions des clients MQTT), heures converties en heure locale.
. "$PSScriptRoot\banner.ps1"
Show-CypherBanner "Base de données"

docker info *> $null
if ($LASTEXITCODE -ne 0) { Stop-Cypher "docker" "docker desktop" }
Write-CypherValue "docker" "docker desktop" "en marche"

docker compose -f "$PSScriptRoot\..\docker\docker-compose.yml" up -d *> $null
if ($LASTEXITCODE -ne 0) { Stop-Cypher "docker" "démarrage des services" }
foreach ($service in docker compose -f "$PSScriptRoot\..\docker\docker-compose.yml" ps --format "{{.Service}} {{.State}}") {
    $name, $state = $service -split " "
    if ($state -eq "running") { Write-CypherValue "docker" $name "en marche" } else { Write-CypherValue "docker" $name $state "Red" }
}

# Journal de Mosquitto : « 1765000000: New client connected ... » -> « [mosquitto] 14:05:03  New client connected ... ».
Write-Host ""
Write-Host "  Journal de Mosquitto" -ForegroundColor DarkGray
docker logs -f --tail 0 cypherhome-mosquitto-1 2>&1 | ForEach-Object {
    $line = "$_"
    if ($line -match "^(\d+): (.*)$") {
        $time = [DateTimeOffset]::FromUnixTimeSeconds([long]$Matches[1]).ToLocalTime().ToString("HH:mm:ss")
        $line = "$time  $($Matches[2])"
    }
    Write-Host "  [mosquitto] $line"
}
