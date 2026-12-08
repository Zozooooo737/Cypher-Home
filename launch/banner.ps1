# Fonctions communes des fenêtres de lancement, chargées par « . "$PSScriptRoot\banner.ps1" ».
# Même cadre et mêmes couleurs que server/setup_account.py ; lignes alignées comme les tests du firmware (colonne 33).

# Titre de la fenêtre et cadre « CYPHER HOME · <rôle> ».
function Show-CypherBanner($Role) {
    $Host.UI.RawUI.WindowTitle = "Cypher Home · $Role"
    $text = "CYPHER HOME  ·  $Role"
    $left = [math]::Floor((40 - $text.Length) / 2)
    Write-Host ""
    Write-Host ("  ╔" + "═" * 40 + "╗") -ForegroundColor Cyan
    Write-Host ("  ║" + " " * $left + $text + " " * (40 - $left - $text.Length) + "║") -ForegroundColor Cyan
    Write-Host ("  ╚" + "═" * 40 + "╝") -ForegroundColor Cyan
    Write-Host ""
}

# « [étiquette] libellé ..... valeur », valeur en couleur.
function Write-CypherValue($Tag, $Label, $Value, $Color = "Green") {
    $prefix = "[$Tag] $Label "
    Write-Host ("  " + $prefix + "." * (32 - $prefix.Length) + " ") -NoNewline
    Write-Host $Value -ForegroundColor $Color
}

# Échec : « [étiquette] libellé ..... KO » en rouge, fin du script (la fenêtre reste ouverte).
function Stop-Cypher($Tag, $Label) {
    Write-CypherValue $Tag $Label "KO" "Red"
    exit 1
}

# Arrête les anciennes instances d'un script Python de server/ restées ouvertes (fenêtre fermée sans Ctrl+C).
function Stop-CypherPrevious($Tag, $Script) {
    $old = Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.CommandLine -like "*server\.venv\Scripts\python.exe*$Script*" }
    if ($old) {
        $old | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Write-CypherValue $Tag "ancienne instance" "arretee" "Yellow"
    }
}

# Attend qu'un port de ce PC réponde, 60 s au plus ; True s'il répond.
function Wait-CypherPort($Port) {
    for ($i = 0; $i -lt 60; $i++) {
        $tcp = New-Object Net.Sockets.TcpClient
        try { $tcp.Connect("127.0.0.1", $Port); return $true } catch { Start-Sleep 1 } finally { $tcp.Close() }
    }
    return $false
}
