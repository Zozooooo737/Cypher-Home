# Fenêtre « Setup » : lance la mise en service (server/setup_account.py affiche sa propre bannière ; refus si le
# serveur est en marche). Pour relancer : flèche du haut puis Entrée.
$Host.UI.RawUI.WindowTitle = "Cypher Home · Setup"
Set-Location "$PSScriptRoot\.."
& .\server\.venv\Scripts\python.exe server\setup_account.py
