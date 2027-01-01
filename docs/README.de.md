# Synology Manager

**Eine Desktop-Anwendung für den einfachen Zugriff auf NAS-Freigaben unter Linux Mint MATE.**

[English](../README.md) · [Русский](README.ru.md) · Deutsch · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · [简体中文](README.zh-CN.md)

**1.0.0-rc2 — Vorabversion zum Testen.** Lizenz: **GPL-3.0-only**.
Unabhängiges Community-Projekt, weder mit Synology Inc. verbunden noch von ihr unterstützt.

![](/docs/img/de.png)

## Wozu dient die Anwendung?

Dateimanager können Netzwerkordner über `smb://` öffnen. Manche Videoeditoren,
Mediatheken und andere Programme arbeiten jedoch zuverlässiger mit normalen
Dateisystempfaden. Synology Manager bindet eine SMB-Freigabe über das CIFS-Dateisystem
von Linux ein. Anwendungen erhalten einen Pfad wie `/mnt/nas/ARCHIVE`.

Das Programm ist für Computer gedacht, deren NAS-Geräte nur bei Bedarf eingeschaltet
werden. Ein ausgeschaltetes NAS ist kein Fehler. Der Manager wartet auf dessen
SMB-Dienst und kann die Freigabe automatisch verbinden. Nicht alle Geräte müssen bei
der Anmeldung erreichbar sein. Die Anwendung verändert `/etc/fstab` nicht und
schaltet das NAS nicht selbst aus.

## Funktionen und Arbeitsweise

- SMB-Server suchen oder NAS über Hostname/IP-Adresse hinzufügen.
- Freigaben auflisten, Verbindung testen und Passwörter in GNOME Keyring speichern.
- Automatisch verbinden sowie Status, Kapazität, freien Speicher und Belegung anzeigen.
- Erreichbare Geräte zuerst, innerhalb jeder Gruppe alphabetisch; Auswahl bleibt erhalten.
- Caja-Lesezeichen für erreichbare, eingebundene Freigaben verwalten.
- Freigaben sicher trennen und automatisches Wiederverbinden vorübergehend sperren.
- Infobereich, Autostart bei Anmeldung, DSM im Standardbrowser und sieben UI-Sprachen.

Die Oberfläche läuft als normaler Benutzer. Ein separater, root-eigener Helper wird
über Polkit autorisiert und prüft die Ein-/Aushängeanfragen unter `/mnt/nas`.
Passwörter stehen weder in Befehlszeilenargumenten noch in der Geräte-JSON-Datei.
Einbindungen verwenden `nosuid,nodev,noexec`.

Beim Trennen wird zuerst die Automount-Sperre gespeichert. Eine belegte Freigabe
wird **nicht zwangsweise ausgehängt**. Die Sperre übersteht einen Neustart der Anwendung.
Sie endet nach einem erkannten Offline-/Online-Zyklus oder einer erfolgreichen manuellen
Verbindung. Auch ein Netzwerkausfall kann als solcher Zyklus erkannt werden.

## Installation

Zielplattform: **Linux Mint 22.1 MATE / Ubuntu-24.04-Basis**. Benötigt werden Python 3,
GTK 3, PyGObject, Caja, Polkit, CIFS/Samba, Avahi, Ayatana AppIndicator und ein Secret
Service wie GNOME Keyring. `apt` installiert die im DEB angegebenen Abhängigkeiten.
Andere Desktops sind noch nicht validiert. SMB1 wird nicht unterstützt.

Laden Sie `synology-manager_1.0.0~rc2_all.deb` im Bereich **Releases** dieses Repositorys
herunter. Führen Sie im Downloadordner als normaler Desktop-Benutzer aus:

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

**Melden Sie sich vom Desktop ab und wieder an.** Ein neues Terminal allein genügt nicht.
Starten Sie anschließend Synology Manager über das Anwendungsmenü oder mit
`synology-manager`. Fügen Sie nur vertrauenswürdige Benutzer zur Gruppe hinzu:
sie erlaubt NAS-Ein-/Aushängeoperationen. Die Oberfläche **nie mit sudo starten**.

Beim Wechsel von einer manuellen Installation beenden Sie zuerst die alte Anwendung
und führen `synology-manager-setup` ohne sudo aus. Vorhandene Benutzerstarter werden
gesichert, auf die Paketversion umgestellt und die Autostart-Auswahl bleibt erhalten.
Der bisherige Quellcodeordner wird nicht gelöscht.

## Erste Schritte

1. **Hinzufügen** wählen, NAS suchen oder Adresse eingeben und SMB-Zugangsdaten angeben.
2. Freigaben abrufen, eine auswählen und die Verbindung prüfen. Für automatische
   Verbindungen das Passwort im Schlüsselbund speichern. Die Geräteliste ist anfangs leer.
3. Doppelklick öffnet die Freigabe in Caja. Rechtsklick bietet Einstellungen,
   Automount/Passwort, Entfernen, Pfad kopieren und **DSM öffnen**.
4. Vor dem Ausschalten Übertragungen beenden und Programme schließen, die das NAS nutzen.
   **Trennen** wählen und **Bereit zum Ausschalten** abwarten. Auch die Nutzung durch
   andere Computer prüfen und das NAS dann selbst ausschalten.

Ein erreichbares, aber nicht eingebundenes NAS bleibt oben. Größen werden in GiB/TiB
angezeigt. DSM öffnet `http://<NAS-Host>:5000/`; Weiterleitungen übernimmt der Browser.
Eigene DSM-Ports sind noch nicht einstellbar. SMB-Passwörter gehen nicht an den Browser.

Das Schließen des Fensters blendet es aus. **Beenden** im Infobereich beendet die
Anwendung. Dort lassen sich Autostart und **🌐 Language** auswählen. Der Sprachpunkt
bleibt immer gleich; die Sprachen erscheinen in ihrer jeweiligen Eigenbezeichnung.
Nach der Auswahl die Anwendung beenden und neu starten. Beim ersten Start wird eine
unterstützte Systemsprache verwendet, andernfalls Englisch. Alte Protokolle und
externe Diagnosemeldungen behalten ihre ursprüngliche Sprache.

## Aktualisieren und entfernen

Vor einem Update die Anwendung beenden und das neue DEB mit apt installieren.
Einstellungen und Passwörter bleiben erhalten. Vor dem Entfernen gegebenenfalls
Freigaben normal trennen, Autostart deaktivieren und die Anwendung beenden:

```bash
sudo apt remove synology-manager
```

Einstellungen liegen unter `~/.config/synology-manager/`, Protokolle unter
`~/.local/state/synology-manager/`, Passwörter im Schlüsselbund. Auch purge löscht
keine persönlichen Einstellungen oder NAS-Dateien und erzwingt kein Aushängen.
Gruppenmitgliedschaften bleiben erhalten und können separat entzogen werden:

```bash
sudo gpasswd -d "$USER" synology-manager
```

## Grenzen und Rückmeldungen

Diese Version benötigt noch reale MATE-, Paket-, Netzwerk- und Langzeittests.
CIFS-Kerneloperationen können trotz Zeitlimit hängen bleiben; das Beenden der Oberfläche
bricht sie nicht ab. Versionsprüfungen der Lesezeichendatei verringern Konflikte mit
Caja, bieten aber keine gemeinsame Transaktion. Eine gelegentliche `Gdk-CRITICAL`-Warnung
wird noch untersucht. Bei einer beschädigten Sperrdatei startet die Überwachung nicht.

Fehlerberichte bitte mit Version, System und Reproduktionsschritten einreichen.
Passwörter, Benutzernamen, private Adressen und persönliche Pfade vor der Veröffentlichung
entfernen. Weitere technische Informationen auf Englisch:
[Sicherheit](SECURITY.md), [Quellcode-Build](BUILDING.md),
[Versionshinweise](RELEASE_NOTES.md), [Tests](TEST_STATUS.md).
Vollständige Lizenz: [LICENSE](../LICENSE).

## Kontakt

GitHub: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
