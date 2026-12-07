# Lance Cypher Home dans une fenêtre Windows Terminal plein écran, en 4 panneaux :
# à gauche Base de données (haut) et Setup (bas) ; à droite, plus large, Serveur (haut) et Trafic (bas).
# Lancement : clic droit > Exécuter avec PowerShell, ou « powershell -File launch\start.ps1 ».
$run = "powershell -NoExit -File"
Start-Process wt -ArgumentList ("--maximized new-tab $run `"$PSScriptRoot\database.ps1`" ; " +
    "split-pane -V -s 0.65 $run `"$PSScriptRoot\server.ps1`" ; " +
    "split-pane -H $run `"$PSScriptRoot\traffic.ps1`" ; " +
    "move-focus left ; split-pane -H $run `"$PSScriptRoot\setup.ps1`"")
