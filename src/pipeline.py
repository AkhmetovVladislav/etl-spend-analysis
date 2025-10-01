# pipeline.py
import pandas as pd
from io import StringIO
from typing import Dict

def read_csv_from_sftp(sftp, remote_path: str, sep=None, engine="python", **kwargs) -> pd.DataFrame:
    # Einlesen einer CSV vom SFTP als Text
    with sftp.open_text(remote_path) as f:
        text = f.read()
    return pd.read_csv(StringIO(text), sep=sep, engine=engine, **kwargs)

def load_suppliers(sftp, path="LFA1.csv") -> pd.DataFrame:
    # LFA1 lesen, Spalten umbenennen, Duplikate nach PRIMARY Spalte (Lieferant_Nummer) löschen
    df = read_csv_from_sftp(sftp, path, sep=None, engine="python")
    df = df.rename(columns={"Lieferant": "Lieferant_Nummer", "Name": "Lieferantenname"})
    if "Lieferant_Nummer" in df.columns:
        df = df.drop_duplicates(subset=["Lieferant_Nummer"], keep="first")
    return df

def load_invoices_2023(sftp, path: str = "Rechnungen_SAP_2023.csv") -> pd.DataFrame:
    # 2023er-Rechnungen laden (Trennzeichen autodetektiert)
    df = read_csv_from_sftp(
        sftp,
        path,
        sep=None,
        engine="python",
        dtype={"Belegdatum": "string", "Spend": "float"}, # Kritische Spalten als string ablesen für spätere Umformatierung
        keep_default_na=False,
    )

    # Fehlende Werte in kritischen Spalten behandeln
    df["Sachkonto-Nummer"] = df["Sachkonto-Nummer"].replace("", pd.NA).fillna("keine Sachkontonummer")
    df["Sachkonto-Name"] = df["Sachkonto-Name"].replace("", pd.NA).fillna("kein Sachkontoname")
    df["Spend"] = df["Spend"].replace("", pd.NA).fillna(0)

    # Duplikate nach PRIMARY Spalte (Rechnungsnummer) löschen
    if "Rechnungsnummer" in df.columns:
        df = df.drop_duplicates(subset=["Rechnungsnummer"], keep="first")

    # Datumsformat ISO -> datetime
    df["Belegdatum"] = pd.to_datetime(df["Belegdatum"], format="%Y-%m-%d", errors="coerce")
    return df

def load_invoices_2024(sftp, path: str = "Rechnungen_SAP_2024.csv") -> pd.DataFrame:
    # 2024er-Rechnungen laden (Pipe | als Trennzeichen)
    df = read_csv_from_sftp(
        sftp,
        path,
        sep="|",
        engine="python",
        dtype={"BelegDatum": "string", "Rechnungswert": "float"},
        keep_default_na=False,
    )

    # Fehlende Werte in kritischen Spalten behandeln
    df["Sachkonto-Nummer"] = df["Sachkonto-Nummer"].replace("", pd.NA).fillna("keine Sachkontonummer")
    df["Sachkonto-Name"] = df["Sachkonto-Name"].replace("", pd.NA).fillna("kein Sachkontoname")
    df["Rechnungswert"] = df["Rechnungswert"].replace("", pd.NA).fillna(0)

    # Duplikate nach PRIMARY Spalte (Rechnungsnummer) löschen 
    if "Rechnungsnummer_SAP" in df.columns:
        df = df.drop_duplicates(subset=["Rechnungsnummer_SAP"], keep="first")

    # US-Datumsformat -> datetime
    df["BelegDatum"] = pd.to_datetime(df["BelegDatum"], format="%m/%d/%Y", errors="coerce")

    # Spalten auf 2023-Schema mappen (für Concat vorbereieten)
    df = df.rename(columns={
        "Rechnungsnummer_SAP": "Rechnungsnummer",
        "BelegDatum": "Belegdatum",
        "Lieferant_Nr": "Lieferant_Nummer",
        "SachkontoNr": "Sachkonto-Nummer",
        "SachkontoName": "Sachkonto-Name",
        "BuchungskreisNr": "Buchungskreis-Nummer",
        "BuchungskreisName": "Buchungskreis-Name",
        "MaterialNr": "Material-Nummer",
        "MaterialName": "Material-Name",
        "ECLASS_ID": "ECLASS-identifier",
        "ZahlungszielTage": "Zahlungsziel-Tage",
        "Rechnungswert": "Spend",
        "Rechnungswährung": "Währung",
    })
    return df

def combine_invoices(df_2023: pd.DataFrame, df_2024: pd.DataFrame) -> pd.DataFrame:
    # Zusammenführen der beiden Jahres-Tabellen
    return pd.concat([df_2023, df_2024], ignore_index=True)


def join_suppliers(df_invoices_all: pd.DataFrame, df_suppliers: pd.DataFrame) -> pd.DataFrame:
    # Rechnungen mit LFA1 mergen nach "Lieferant_Nummer"
    if "Lieferant_Nummer" not in df_invoices_all.columns:
        return df_invoices_all
    return df_invoices_all.merge(df_suppliers, on="Lieferant_Nummer", how="left")

def fix_sachkonto_names(df):
    # Mapping von Nummer -> "echter" Name (falls vorhanden)
    valid_names = (df.loc[df["Sachkonto-Name"] != "kein Sachkontoname", # filtern nach nicht leeren Sachkontonummern und erstellen Dictionary
                          ["Sachkonto-Nummer", "Sachkonto-Name"]]
                     .drop_duplicates()
                     .set_index("Sachkonto-Nummer")["Sachkonto-Name"])
    
    # Ersetze Platzhalter durch gültigen Namen falls vorhanden
    df["Sachkonto-Name"] = df.apply(
        lambda row: valid_names.get(row["Sachkonto-Nummer"], row["Sachkonto-Name"]),
        axis=1
    )
    return df

def fix_sachkonto_numbers(df):
    # Mapping von Name -> "echte" Nummer (falls vorhanden)
    valid_numbers = (
        df.loc[df["Sachkonto-Nummer"] != "keine Sachkontonummer",   # nur Zeilen mit gültiger Nummer
               ["Sachkonto-Name", "Sachkonto-Nummer"]]
          .drop_duplicates()
          .set_index("Sachkonto-Name")["Sachkonto-Nummer"]
    )

    # Ersetze Platzhalter durch gültige Nummer falls vorhanden
    df["Sachkonto-Nummer"] = df.apply(
        lambda row: valid_numbers.get(row["Sachkonto-Name"], row["Sachkonto-Nummer"]),
        axis=1
    )
    return df

def convert_currency(df: pd.DataFrame, rates: Dict[str, float]) -> pd.DataFrame:
    # Währungsumrechnung
    # Neue Spalte "Spend in EUR" auf Basis eines Mapping-Dicts erzeugen
    out = df.copy()
    if "Spend" in out.columns and "Währung" in out.columns:
        out["Spend in EUR"] = (out["Spend"] * out["Währung"].map(rates)).round(2)
    return out

def add_calendar_fields(df: pd.DataFrame) -> pd.DataFrame:
    # Jahr/Monat aus Belegdatum ableiten (für gruppierte Auswertung)
    out = df.copy()
    if "Belegdatum" in out.columns:
        out["Jahr"] = out["Belegdatum"].dt.year
        out["Monat"] = out["Belegdatum"].dt.month
    return out

# ------------------------------
# Auswertungen (3 Stück)
# ------------------------------
def agg_top10_suppliers(df: pd.DataFrame) -> pd.DataFrame:
    # Top-10 Lieferanten nach "Spend in EUR"
    out = (
        df.groupby(["Lieferant_Nummer", "Lieferantenname"], as_index=False)["Spend in EUR"]
          .sum()
          .nlargest(10, "Spend in EUR")
    )
    return out


def agg_top10_accounts(df: pd.DataFrame) -> pd.DataFrame:
    # Top-10 Sachkonten nach Anzahl der Rechnungen
    out = (
        df.groupby(["Sachkonto-Nummer", "Sachkonto-Name"], as_index=False)["Rechnungsnummer"]
          .count()
          .rename(columns={"Rechnungsnummer": "Anzahl"})
          .nlargest(10, "Anzahl")
    )
    return out


def agg_monthly_spend(df: pd.DataFrame) -> pd.DataFrame:
    # Monatliche Summe "Spend in EUR" (über gesamten Zeitraum im DF)
    out = (
        df.groupby(["Jahr", "Monat"], as_index=False)["Spend in EUR"]
          .sum()
          .round(2)
          .sort_values(["Jahr", "Monat"])
    )
    return out

