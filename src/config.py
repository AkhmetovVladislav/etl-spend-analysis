# config.py
import os
from pathlib import Path
from dotenv import load_dotenv

# .env laden
load_dotenv()

# ------------------------------
# SFTP Zugangsdaten
# ------------------------------
HOST = os.getenv("HOST") # Host aus dem URL ablesen
PORT = int(os.getenv("PORT"))
USER = os.getenv("USER") # Username aus dem URL ablesen
PASSWORD = os.getenv("PASSWORD")
REMOTE_DIR = os.getenv("REMOTE_DIR") # Remote-Verzeichnis, in dem die CSV-Dateien liegen

# ------------------------------
# Dateinamen
# zuerst aus Umgebungsvariablen, sonst Standardwerte verwenden
# ------------------------------
FILE_SUPPLIERS = os.getenv("FILE_SUPPLIERS", "LFA1.csv")
FILE_INV_2023  = os.getenv("FILE_INV_2023", "Rechnungen_SAP_2023.csv")
FILE_INV_2024  = os.getenv("FILE_INV_2024", "Rechnungen_SAP_2024.csv")

# ------------------------------
# Output Ordner
# ------------------------------
OUTDIR = Path(os.getenv("OUTDIR", "out"))
INDIR = Path(os.getenv("INDIR", "IN"))

# ------------------------------
# Wechselkurse
# (EINFACHE LÖSUNG mit statischen Werte)
# zuerst aus Umgebungsvariablen, sonst Standardwerte verwenden
# ------------------------------
RATES = {
    "EUR": float(os.getenv("RATE_EUR", "1.0")),
    "USD": float(os.getenv("RATE_USD", "0.92")),
    "GBP": float(os.getenv("RATE_GBP", "1.16")),
}
