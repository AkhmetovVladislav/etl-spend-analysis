# -*- coding: utf-8 -*-
# sftp_client.py
import paramiko
import io
from typing import Optional, List

class SftpClient:
    """SFTP-Client(verbinden, auflisten, Datei öffnen)"""

    def __init__(self, host: str, port: int, username: str, password: str, timeout: Optional[float] = 15.0):
        # Basis-Parameter
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout

        # Interne Handles
        self._ssh: Optional[paramiko.SSHClient] = None
        self._sftp: Optional[paramiko.SFTPClient] = None

    def connect(self) -> None:
        # Aufbau der SSH/SFTP-Verbindung
        self._ssh = paramiko.SSHClient() # SSH Client erstellen
        self._ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())  # nur für Tests
        self._ssh.connect(  #
            hostname=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
            allow_agent=False,
            look_for_keys=False,
            timeout=self.timeout,
        )
        self._sftp = self._ssh.open_sftp() # zum SSH Client verbinden

    def open_text(self, path: str, encoding: str = "utf-8") -> io.TextIOWrapper:
        # Öffnet eine Remote-Datei als Text-Stream (geeignet für pd.read_csv)
        if not self._sftp:
            raise RuntimeError("SFTP nicht verbunden") # Wenn kein SFTP vorhanden -> Fehlermeldung
        bin_file = self._sftp.open(path, "r") # öffnet die Datei als Binärdatei
        return io.TextIOWrapper(bin_file, encoding=encoding, errors="replace") # Binär Datei in String-Datei umwandelm (für pandas)

    def list_csv(self, remote_dir: str = ".") -> List[str]:
        # Listet alle .csv-Dateien in einem Remote-Verzeichnis auf
        if not self._sftp:
            raise RuntimeError("SFTP nicht verbunden.")
        return [f for f in self._sftp.listdir(remote_dir) if f.lower().endswith(".csv")]

    def close(self) -> None:
        # Verbindung schließen
        try:
            if self._sftp:
                self._sftp.close()
        finally: # Die Verbindunf wird auf jeden Fall geschlossen
            self._sftp = None
            if self._ssh:
                self._ssh.close()
                self._ssh = None

    def __enter__(self):
        # Kontext-Manager Einstieg
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb):
        # Kontext-Manager Ausstieg
        self.close()

