"""
metadata.py

Nom : metadata.py
Role : lecture et modification des métadonnées d'un fichier audio MP3
       (tags ID3) ou FLAC (tags Vorbis comment), avec la bibliothèque
       mutagen. extract_metadata renvoie le résultat de la lecture sous
       la forme d'un objet Track (cf track.py), et write_metadata
       enregistre de nouveaux tags (titre, artiste, album) dans le fichier.
Auteur : SIMYA Meriem
Version : 1.1 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : module de bibliothèque, importé par cli.py, gui.py et
            playlist_xspf.py (il ne se lance pas seul)
"""

import os

import mutagen

from .track import Track

# extensions de fichiers audio acceptées (les seules du sujet)
EXTENSIONS_SUPPORTEES = (".mp3", ".flac")


def extract_metadata(path):
    """
    Role : lit les métadonnées (titre, artiste, album, durée) d'un
    fichier MP3 ou FLAC et les renvoie dans un Track. Un tag absent
    donne une chaîne vide, et un fichier sans aucun tag est accepté.

    Arguments :
        path (str) : chemin du fichier MP3 ou FLAC à lire

    Valeur renvoyee :
        Track : le morceau, avec son chemin, son format ("mp3" ou
            "flac"), son titre, son artiste, son album et sa durée en
            secondes

    Exceptions levees :
        ValueError : si l'extension n'est pas .mp3 ou .flac, ou si le
            fichier est illisible ou corrompu
    """
    ext = os.path.splitext(path)[1].lower()
    if ext not in EXTENSIONS_SUPPORTEES:
        raise ValueError(f"Format non supporté : {ext}")

    # mutagen lève une erreur sur un fichier corrompu : on la convertit
    # en ValueError pour que le CLI et la GUI n'aient qu'un seul type
    # d'erreur à gérer
    try:
        audio = mutagen.File(path, easy=True)
    except mutagen.MutagenError as erreur:
        raise ValueError(f"Fichier audio illisible ou corrompu : {path}") from erreur
    # mutagen renvoie None quand il ne reconnaît pas le format du fichier
    if audio is None:
        raise ValueError(f"Fichier audio illisible : {path}")

    def premier(cle):
        """
        Role : renvoie la première valeur d'un tag (mutagen stocke chaque
        tag dans une liste), ou "" si le tag n'existe pas.

        Arguments :
            cle (str) : nom du tag ("title", "artist" ou "album")

        Valeur renvoyee :
            str : la valeur du tag, ou "" s'il est absent
        """
        valeurs = audio.tags.get(cle, []) if audio.tags else []
        return valeurs[0] if valeurs else ""

    return Track(
        path=path,
        format=ext[1:],
        title=premier("title"),
        artist=premier("artist"),
        album=premier("album"),
        duration=audio.info.length,
    )


def write_metadata(path, title=None, artist=None, album=None):
    """
    Role : enregistre de nouveaux tags (titre, artiste, album) dans un
    fichier MP3 (ID3) ou FLAC (Vorbis comment). Seuls les champs donnés
    sont modifiés : un champ à None est laissé tel quel, et un champ
    égal à "" (ou fait uniquement d'espaces) efface le tag. Les autres
    tags du fichier (année, pochette, etc.) et le flux audio ne sont pas
    touchés.

    Arguments :
        path (str) : chemin du fichier MP3 ou FLAC à modifier
        title (str ou None) : nouveau titre, ou None pour ne pas le changer
        artist (str ou None) : nouvel artiste, ou None pour ne pas le changer
        album (str ou None) : nouvel album, ou None pour ne pas le changer

    Valeur renvoyee :
        Track : le morceau relu dans le fichier après l'enregistrement
            (ce qui permet de vérifier que les tags ont bien été écrits)

    Exceptions levees :
        ValueError : si l'extension n'est pas .mp3 ou .flac, si le fichier
            est illisible ou corrompu, ou si l'écriture est impossible
            (fichier en lecture seule, utilisé par un autre programme...)
    """
    ext = os.path.splitext(path)[1].lower()
    if ext not in EXTENSIONS_SUPPORTEES:
        raise ValueError(f"Format non supporté : {ext}")

    # les tags à modifier : on retire ceux qui sont à None (non modifiés)
    modifications = {"title": title, "artist": artist, "album": album}
    modifications = {cle: valeur.strip() for cle, valeur in modifications.items()
                     if valeur is not None}
    if not modifications:
        return extract_metadata(path)

    try:
        audio = mutagen.File(path, easy=True)
    except (mutagen.MutagenError, OSError) as erreur:
        raise ValueError(f"Fichier audio illisible ou corrompu : {path}") from erreur
    if audio is None:
        raise ValueError(f"Fichier audio illisible : {path}")

    try:
        # un fichier sans aucun tag n'a pas encore de bloc de tags à remplir
        if audio.tags is None:
            audio.add_tags()
        for cle, valeur in modifications.items():
            if valeur:
                audio[cle] = valeur
            elif cle in audio:
                del audio[cle]
        audio.save()
    except (mutagen.MutagenError, OSError) as erreur:
        raise ValueError(f"Impossible d'enregistrer les tags : {path}") from erreur

    return extract_metadata(path)
