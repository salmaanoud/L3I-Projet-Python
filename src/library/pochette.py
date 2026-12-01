"""
pochette.py

Nom : pochette.py
Role : extraction des pochettes intégrées aux fichiers musicaux MP3 et FLAC,
       recherche des pochettes sur Internet et sauvegarde au format JPEG.
Auteur : ANOUD Salma
Version : 1.0 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : module de bibliothèque, importé par gui.py (il ne se lance pas
            seul)
"""

import os
import urllib.request
import urllib.error
from io import BytesIO
from mutagen.mp3 import MP3
from mutagen.flac import FLAC
from PIL import Image

from .api_web import (
    construire_url_recherche_album,
    lire_json,
    choisir_edition,
    ErreurApi,
    AGENT_UTILISATEUR,
    DELAI_MAX
)


URL_POCHETTES = "https://coverartarchive.org/release"


def extraire_pochette(chemin):
    """
    Role :
        Recuperer la pochette integree a un fichier musical.

    Arguments :
        chemin (str) : chemin du fichier musical

    Valeur renvoyee :
        bytes : donnees de l'image
        None : si aucune pochette n'est presente
    """
    if not os.path.isfile(chemin):
        raise FileNotFoundError("Fichier musical introuvable.")

    extension = os.path.splitext(chemin)[1].lower()

    if extension == ".mp3":
        audio = MP3(chemin)

        if audio.tags is not None:
            pochettes = audio.tags.getall("APIC")

            if pochettes:
                return pochettes[0].data

    elif extension == ".flac":
        audio = FLAC(chemin)

        if audio.pictures:
            return audio.pictures[0].data

    else:
        raise ValueError("Format musical non pris en charge.")

    return None


def chercher_pochette_web(artiste, album):
    """
    Role :
        Rechercher la pochette d'un album sur Internet
        avec MusicBrainz et Cover Art Archive.

    Arguments :
        artiste (str) : nom de l'artiste
        album (str) : titre de l'album

    Valeur renvoyee :
        bytes : donnees de l'image trouvee
        None : si aucune pochette n'est disponible

        Leve ErreurApi en cas de probleme de connexion
        ou de reponse invalide du serveur.
    """
    if not artiste or not album:
        return None

    # Recherche de l'album avec les fonctions de api_web
    url = construire_url_recherche_album(artiste, album)
    resultat = lire_json(url)
    edition = choisir_edition(resultat)

    if edition is None or not edition.get("id"):
        return None

    # Recuperation de l'identifiant MusicBrainz
    identifiant = edition["id"]

    # Construction de l'adresse de la pochette
    url_pochette = f"{URL_POCHETTES}/{identifiant}/front"

    requete = urllib.request.Request(
        url_pochette,
        headers={"User-Agent": AGENT_UTILISATEUR}
    )

    # Telechargement de l'image
    try:
        with urllib.request.urlopen(
            requete, timeout=DELAI_MAX
        ) as reponse:
            donnees = reponse.read()

    except urllib.error.HTTPError as erreur:
        erreur.close()

        if erreur.code == 404:
            return None

        raise ErreurApi(
            "Erreur lors de la recherche de la pochette.",
            erreur.code
        )

    except (urllib.error.URLError, OSError):
        raise ErreurApi(
            "Connexion impossible a Cover Art Archive."
        )

    # Verification des donnees de l'image
    try:
        with Image.open(BytesIO(donnees)) as image:
            image.verify()

    except (OSError, ValueError):
        raise ErreurApi("L'image recue est invalide.")

    return donnees


def sauvegarder_pochette(donnees, dossier):
    """
    Role :
        Enregistrer une pochette dans un dossier au format JPEG.

    Arguments :
        donnees (bytes) : donnees de l'image
        dossier (str) : dossier de destination

    Valeur renvoyee :
        str : chemin de la pochette enregistree
    """
    chemin = os.path.join(dossier, "cover.jpg")

    with Image.open(BytesIO(donnees)) as image:
        image.convert("RGB").save(chemin, "JPEG")

    return chemin