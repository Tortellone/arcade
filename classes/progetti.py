"""Elenco, scelta e creazione dei progetti: ogni sottocartella di progetti/ e' un videogame."""

import os
import re
import shutil

from . import config

# Ricorda l'ultimo progetto aperto nell'editor: e' quello che run.bat avvia senza un nome
_LAST_FILE = ".ultimo"
_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)", re.IGNORECASE)  # nomi vietati da Windows


def list_projects():
    """Nomi delle cartelle con un settings.md, in ordine alfabetico."""
    try:
        names = os.listdir(config.PROJECTS_FOLDER)
    except FileNotFoundError:
        return []
    return sorted(
        (n for n in names if not n.startswith(".")
         and os.path.isfile(os.path.join(config.PROJECTS_FOLDER, n, "settings.md"))),
        key=str.lower,
    )


def last_project():
    """Ultimo progetto aperto nell'editor; se non c'e' piu', il primo dell'elenco o None."""
    names = list_projects()
    try:
        with open(os.path.join(config.PROJECTS_FOLDER, _LAST_FILE), encoding="utf-8") as f:
            name = f.read().strip()
    except (OSError, ValueError):
        name = ""
    return name if name in names else next(iter(names), None)


def remember(name):
    try:
        with open(os.path.join(config.PROJECTS_FOLDER, _LAST_FILE), "w", encoding="utf-8") as f:
            f.write(name + "\n")
    except OSError:
        pass  # e' solo una comodita'


def check_name(name):
    """Solleva ValueError se il nome non va bene per un nuovo progetto."""
    if not name:
        raise ValueError("Scrivi il nome del progetto")
    if len(name) > 40:
        raise ValueError("Il nome può avere al massimo 40 caratteri")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]*", name):
        raise ValueError("Usa solo lettere senza accenti, numeri, spazi, - e _")
    if _RESERVED.fullmatch(name):
        raise ValueError("Windows non permette questo nome")
    if os.path.exists(os.path.join(config.PROJECTS_FOLDER, name)):
        raise ValueError("Esiste già una cartella con questo nome")


def create_project(name, source):
    """Crea un progetto copiando `source`, senza i backup e i livelli eliminati.

    La copia prende il suo nome solo quando e' completa.
    """
    check_name(name)
    temporary = os.path.join(config.PROJECTS_FOLDER, f".nuovo-{name}")
    shutil.rmtree(temporary, ignore_errors=True)  # resto di una copia interrotta
    try:
        shutil.copytree(
            os.path.join(config.PROJECTS_FOLDER, source), temporary,
            ignore=shutil.ignore_patterns("backup", "eliminati", "*.tmp"),
        )
        os.rename(temporary, os.path.join(config.PROJECTS_FOLDER, name))
    except OSError:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
