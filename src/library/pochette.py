"""
Module : Gestion des pochettes d'albums

Rôle :
    Extraire les pochettes intégrées aux fichiers musicaux
    MP3 et FLAC et permettre leur sauvegarde au format JPEG.
"""

import os
from io import BytesIO
from mutagen.mp3 import MP3
from mutagen.flac import FLAC
from PIL import Image


def extraire_pochette(chemin):
    """
    Rôle :
        Récupérer la pochette intégrée à un fichier musical.

    Arguments :
        chemin (str) : chemin du fichier musical

    Valeur renvoyée :
        bytes : données de l'image
        None : si aucune pochette n'est présente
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


def sauvegarder_pochette(donnees, dossier):
    """
    Rôle :
        Enregistrer une pochette dans un dossier au format JPEG.

    Arguments :
        donnees (bytes) : données de l'image
        dossier (str) : dossier de destination

    Valeur renvoyée :
        str : chemin de la pochette enregistrée
    """
    chemin = os.path.join(dossier, "cover.jpg")

    with Image.open(BytesIO(donnees)) as image:
        image.convert("RGB").save(chemin, "JPEG")

    return chemin
