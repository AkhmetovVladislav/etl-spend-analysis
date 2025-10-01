# main.py
from config import HOST, PORT, USER, PASSWORD, REMOTE_DIR
from config import FILE_SUPPLIERS, FILE_INV_2023, FILE_INV_2024
from config import OUTDIR, RATES
from config import INDIR

import logging
import os
from sftp_client import SftpClient
from pipeline import (
    load_suppliers,
    load_invoices_2023,
    load_invoices_2024,
    combine_invoices,
    join_suppliers,
    convert_currency,
    add_calendar_fields,
    agg_top10_suppliers,
    agg_top10_accounts,
    agg_monthly_spend,
    fix_sachkonto_names,
    fix_sachkonto_numbers
)

# ------------------------------------------------------------
# Lokaler Adapter, der den benötigten .open_text()-Zugriff
# wie beim echten SFTP-Client bereitstellt (Fallback-Nutzung)
# ------------------------------------------------------------
class LocalSftpAdapter:
    """Einfacher Adapter mit der gleichen Schnittstelle wie SFTP (.open_text), liest lokale Dateien."""
    def open_text(self, path: str, encoding: str = "utf-8"):
        # Öffnet eine lokale Datei als Text-Stream (kompatibel zu pipeline.read_csv_from_sftp)
        return open(path, "r", encoding=encoding, errors="replace")


def ensure_outdir() -> None:
    # Ausgabeverzeichnis anlegen
    OUTDIR.mkdir(parents=True, exist_ok=True)

def run():
    # Logging initialisieren (Level per Environment konfigurierbar)
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(message)s"
    )
    log = logging.getLogger("procurement-pipeline")

    # Sicherstellen, dass Ausgabeverzeichnis existiert
    ensure_outdir()

    # Platzhalter für Ergebnis-DF und Informationszweck (Quelle)
    df_all = None
    used_source = None

    try:
        # ------------------------------------------------------------
        # 1) Primär: SFTP-Verbindung aufbauen und Dateien remote lesen
        # ------------------------------------------------------------
        with SftpClient(HOST, PORT, USER, PASSWORD) as sftp:
            log.info("Verbunden mit %s:%s als %s", HOST, PORT, USER)

            # Remote-Pfade zusammensetzen (optional inkl. REMOTE_DIR)
            sup_path = f"{REMOTE_DIR}/{FILE_SUPPLIERS}" if REMOTE_DIR else FILE_SUPPLIERS
            inv23_path = f"{REMOTE_DIR}/{FILE_INV_2023}" if REMOTE_DIR else FILE_INV_2023
            inv24_path = f"{REMOTE_DIR}/{FILE_INV_2024}" if REMOTE_DIR else FILE_INV_2024

            # Laden der Quelltabellen
            df_sup = load_suppliers(sftp, sup_path)
            df_2023 = load_invoices_2023(sftp, inv23_path)
            df_2024 = load_invoices_2024(sftp, inv24_path)

            # Vereinheitlichen & Anreichern
            df_all = combine_invoices(df_2023, df_2024)
            df_all = join_suppliers(df_all, df_sup)
            # Reparatur von Sachkonto-Namen/-Nummern (1 Nummer = 1 Name)
            df_all = fix_sachkonto_names(df_all)
            df_all = fix_sachkonto_numbers(df_all)

            used_source = "SFTP"

    except Exception as e:
        # ------------------------------------------------------------
        # 2) Fallback: Lokale Dateien aus INDIR lesen, wenn SFTP scheitert
        # ------------------------------------------------------------
        log.warning("SFTP fehlgeschlagen (%s). Fallback aktiv: lokale Dateien aus %s werden verwendet.", e, INDIR)

        adapter = LocalSftpAdapter()

        # Lokale Pfade (Dateien müssen in INDIR liegen)
        sup_path = str(INDIR / FILE_SUPPLIERS)
        inv23_path = str(INDIR / FILE_INV_2023)
        inv24_path = str(INDIR / FILE_INV_2024)

        # Laden über denselben Pipeline-Code (nutzt .open_text des Adapters)
        df_sup = load_suppliers(adapter, sup_path)
        df_2023 = load_invoices_2023(adapter, inv23_path)
        df_2024 = load_invoices_2024(adapter, inv24_path)

        # Vereinheitlichen & Anreichern
        df_all = combine_invoices(df_2023, df_2024)
        df_all = join_suppliers(df_all, df_sup)
        df_all = fix_sachkonto_names(df_all)
        df_all = fix_sachkonto_numbers(df_all)

        used_source = "LOCAL"

    # ------------------------------------------------------------
    # Gemeinsame Schritte nach dem Laden (unabhängig von der Quelle)
    # ------------------------------------------------------------
    # Währungsumrechnung & Kalender-Felder
    df_all = convert_currency(df_all, RATES)
    df_all = add_calendar_fields(df_all)

    # Auswertungen erzeugen
    top_suppliers = agg_top10_suppliers(df_all)
    top_accounts = agg_top10_accounts(df_all)
    monthly_spend = agg_monthly_spend(df_all)

    # Ergebnisse speichern
    top_suppliers.to_csv(OUTDIR / "top10_suppliers.csv", index=False)
    top_accounts.to_csv(OUTDIR / "top10_accounts.csv", index=False)
    monthly_spend.to_csv(OUTDIR / "monthly_spend.csv", index=False)

    log.info("Ergebnisse gespeichert in: %s", OUTDIR.resolve())
    if used_source == "SFTP":
        log.info("Datenquelle: SFTP (Erfolg).")
    elif used_source == "LOCAL":
        log.info("Datenquelle: LOKAL (Fallback verwendet).")
    else:
        log.info("Datenquelle: unbekannt.")


if __name__ == "__main__":
    run()

