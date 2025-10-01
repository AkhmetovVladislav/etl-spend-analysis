# Procurement Data Pipeline

Dieses Projekt implementiert eine **Daten-Pipeline** für Beschaffungsdaten.  
Die Pipeline verbindet sich per **SFTP** mit einem Azure-Data-Lake, lädt mehrere CSV-Dateien (Lieferanten + Rechnungen), vereinheitlicht die Daten und erstellt drei tabellarische Auswertungen.

---

## Funktionen

1. **Laden der CSV-Dateien**:
   - `LFA1.csv` (Lieferanten)
   - `Rechnungen_SAP_2023.csv`
   - `Rechnungen_SAP_2024.csv`

2. **Vorverarbeitung**:
   - Vereinheitlichung der Spalten (2024 -> 2023-Schema)
   - Bereinigung von fehlenden Werten
   - Dublettenentfernung nach Primärschlüsseln
   - Reparatur von Sachkonto-Namen und -Nummern

3. **Anreicherung**:
   - Join mit Lieferantennamen
   - Währungsumrechnung (`Spend` -> `Spend in EUR`, via statischem Mapping aus `config.py`)
   - Kalenderfelder (Jahr, Monat) aus Belegdatum

4. **Auswertungen**:
   - **Top 10 Lieferanten** nach `Spend in EUR`
   - **Top 10 Sachkonten** nach Anzahl Rechnungen
   - **Monatlicher Spend** für 2023–2024

5. **Ergebnisse**:
   - Werden als CSV-Dateien im Ordner `out/` gespeichert:
     - `top10_suppliers.csv`
     - `top10_accounts.csv`
     - `monthly_spend.csv`

---

## Projektstruktur

.
├── main.py             # Einstiegspunkt, orchestriert den Ablauf
├── pipeline.py         # Logik für Laden, Join, Bereinigung und Aggregationen
├── sftp_client.py      # SFTP-Client 
├── config.py           # Konfiguration (lädt .env, Konstanten)
├── .env                # Zugangsdaten (NICHT einchecken, siehe .gitignore)
├── requirements.txt    # Python-Abhängigkeiten
├── .gitignore
└── out/                # Ergebnisdateien (wird automatisch erstellt)

---

## Installation

1. Repository klonen und ins Projekt wechseln.
2. Virtuelles Environment anlegen und Abhängigkeiten installieren:


python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

3. .env anlegen (siehe Beispiel .env.example):
HOST=kiresultdatalake.blob.core.windows.net
PORT=22
USER=kiresultdatalake.kiresulttaskfilesystem.kiresulttask
PASSWORD=********
REMOTE_DIR=.

---

 ## Ausführung
python main.py

Die Pipeline verbindet sich mit dem SFTP, lädt die CSV-Dateien, bereitet sie auf und speichert sie in out/.

Ohne .env/SFTP-Zugang erkennt Pipeline automatisch den Ausfall des SFTP und nutzt lokale CSV-Dateien aus dem Ornder IN/.

---

## Anforderungen:
1. Python 3.9+
2. Internetzugang zum SFTP-Host
3. Bibliotheken siehe requirements.txt

---

## Hinweise
1. .env ist sensibel und nicht ins Repo einchecken (steht in .gitignore).
2. Die Währungsumrechnung ist hier statisch (aus config.py). Für produktive Szenarien sollten historische Wechselkurse nach Belegsdatum abgefragt werden.
3. sftp_client.py nutzt AutoAddPolicy() -> für Produktivbetrieb sollte ein fester Host-Key hinterlegt werden.


