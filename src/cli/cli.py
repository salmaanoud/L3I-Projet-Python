"""
cli.py

Nom : cli.py
Role : interface en ligne de commande (CLI) du projet : affichage des
       métadonnées d'un fichier MP3/FLAC, modification de ses tags
       (--title, --artist, --album), analyse récursive d'un dossier et
       génération d'une playlist XSPF, lecture d'un morceau ou d'une
       playlist (-p), pilotée au clavier (p, r, s). Réutilise la bibliothèque
       (metadata.py, explorateur.py, playlist_xspf.py, api_web.py).
Auteur : SIMYA Meriem
Version : 1.3 - 03/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 cli.py -h
            python3 cli.py -f music.mp3
            python3 cli.py -f music.mp3 --title "Nouveau titre" --artist "Artiste"
            python3 cli.py -f music.mp3 --album=      (efface l'album)
            python3 cli.py -f music.mp3 -i
            python3 cli.py -p music.mp3
            python3 cli.py -p playlist.xspf
            python3 cli.py -d ./music/
            python3 cli.py -d ./music/ -o playlist.xspf
            (depuis le dossier src/cli)
"""

import argparse
import os
import sys
import time

# Permet de lancer « python3 cli.py » depuis src/cli : on ajoute src au chemin
# de recherche pour que « import library » fonctionne.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.metadata import extract_metadata, write_metadata  # noqa: E402
from library.explorateur import lister_fichiers_musicaux  # noqa: E402
from library.playlist_xspf import generer_playlist_par_defaut  # noqa: E402
from library.api_web import (  # noqa: E402
    ErreurApi,
    afficher_progression,
    formater_infos,
    obtenir_infos_album,
)


def format_duree(secondes):
    """
    Role : convertit une durée en secondes en texte au format mm:ss.

    Arguments :
        secondes (float) : durée en secondes

    Valeur renvoyee :
        str : la durée arrondie à la seconde, par exemple "03:34"
    """
    total = int(round(secondes))
    return f"{total // 60:02d}:{total % 60:02d}"


def afficher_track(track):
    """
    Role : affiche dans la console les métadonnées d'un morceau (fichier,
    format, titre, artiste, album, durée). Un champ vide est affiché
    "(inconnu)".

    Arguments :
        track (Track) : le morceau à afficher

    Valeur renvoyee :
        None
    """
    print(f"Fichier : {track.path}")
    print(f"Format  : {track.format.upper()}")
    print(f"Titre   : {track.title or '(inconnu)'}")
    print(f"Artiste : {track.artist or '(inconnu)'}")
    print(f"Album   : {track.album or '(inconnu)'}")
    print(f"Durée   : {format_duree(track.duration)}")


def creer_parser():
    """
    Role : construit l'analyseur de la ligne de commande (argparse) avec
    les options -h, -f, -d, -o et -i, ainsi que --title, --artist et --album
    pour modifier les tags d'un fichier. Les options -f (fichier) et -d
    (dossier) sont exclusives l'une de l'autre, comme demandé dans le
    sujet.

    Arguments :
        Aucun.

    Valeur renvoyee :
        argparse.ArgumentParser : l'analyseur prêt à lire les arguments
    """
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Analyse de fichiers audio MP3/FLAC et génération de playlists XSPF.",
        add_help=False,
    )
    parser.add_argument(
        "-h", "--help", action="help",
        help="affiche cette aide et quitte",
    )
    # un seul des deux à la fois : argparse refuse -f et -d ensemble
    entree = parser.add_mutually_exclusive_group()
    entree.add_argument(
        "-f", "--file", metavar="FICHIER",
        help="fichier MP3 ou FLAC dont on affiche les métadonnées",
    )
    entree.add_argument(
        "-d", "--directory", metavar="DOSSIER",
        help="dossier à explorer (récursivement) pour générer une playlist",
    )
    entree.add_argument(
        "-p", "--play", metavar="FICHIER",
        help="joue un fichier MP3/FLAC, ou une playlist .xspf "
             "(touches : p pause, r reprendre, s arrêter)",
    )
    parser.add_argument(
        "-o", "--output", metavar="PLAYLIST.xspf",
        help="fichier XSPF où sauvegarder la playlist (à utiliser avec -d)",
    )
    parser.add_argument(
        "-i", "--infos", action="store_true",
        help="avec -f : affiche aussi les informations complètes de l'album "
             "et les paroles de tous ses morceaux (API web, Internet requis)",
    )
    # modification des tags : seulement avec -f ; pour effacer un tag, écrire
    # --album= (valeur vide), car PowerShell 5.1 supprime l'argument ""
    parser.add_argument(
        "--title", metavar="TITRE",
        help="nouveau titre du morceau (à utiliser avec -f ; --title= efface le tag)",
    )
    parser.add_argument(
        "--artist", metavar="ARTISTE",
        help="nouvel artiste du morceau (à utiliser avec -f ; --artist= efface le tag)",
    )
    parser.add_argument(
        "--album", metavar="ALBUM",
        help="nouvel album du morceau (à utiliser avec -f ; --album= efface le tag)",
    )
    return parser


def afficher_infos_album(track):
    """
    Role : option -i. Cherche sur Internet (API web) les informations
    complètes de l'album d'un morceau, avec les paroles de tous ses
    morceaux, et les affiche. Il faut que l'artiste et l'album soient
    présents dans les tags du fichier.

    Arguments :
        track (Track) : le morceau dont on veut l'album

    Valeur renvoyee :
        int : 0 si l'album a été affiché, 1 en cas d'erreur (tags
            manquants, album introuvable, pas de connexion...)
    """
    if not track.artist or not track.album:
        print("Erreur : l'artiste ou l'album est absent des tags du fichier, "
              "impossible de chercher les informations de l'album.", file=sys.stderr)
        return 1

    print()
    print("Recherche de l'album sur Internet (cela peut prendre un moment)...")
    try:
        infos = obtenir_infos_album(track.artist, track.album, suivi=afficher_progression)
    except ErreurApi as erreur:
        print(f"Erreur : {erreur.message}", file=sys.stderr)
        return 1

    if infos is None:
        print(f"Erreur : album « {track.album} » de {track.artist} introuvable.",
              file=sys.stderr)
        return 1

    print()
    print(formater_infos(infos))
    return 0


def traiter_fichier(chemin, infos=False):
    """
    Role : option -f. Lit les métadonnées d'un fichier MP3 ou FLAC et les
    affiche. Si le fichier n'existe pas ou n'est pas lisible, affiche un
    message d'erreur sur la sortie d'erreur. Avec infos=True (option -i),
    affiche ensuite les informations complètes de l'album.

    Arguments :
        chemin (str) : chemin du fichier à analyser
        infos (bool) : True pour afficher aussi l'album et ses paroles
            (API web), False par défaut

    Valeur renvoyee :
        int : 0 si tout s'est bien passé, 1 en cas d'erreur
    """
    if not os.path.isfile(chemin):
        print(f"Erreur : le fichier « {chemin} » n'existe pas.", file=sys.stderr)
        return 1
    try:
        track = extract_metadata(chemin)
    except ValueError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    afficher_track(track)
    if infos:
        return afficher_infos_album(track)
    return 0


def modifier_tags(chemin, titre, artiste, album):
    """
    Role : options -f avec --title, --artist et/ou --album. Enregistre les
    nouveaux tags dans le fichier MP3 ou FLAC, puis affiche les
    métadonnées relues dans le fichier pour montrer le résultat. Si le
    fichier n'existe pas ou ne peut pas être modifié, affiche un message
    d'erreur sur la sortie d'erreur.

    Arguments :
        chemin (str) : chemin du fichier à modifier
        titre (str ou None) : nouveau titre (None = inchangé, "" = effacé)
        artiste (str ou None) : nouvel artiste (None = inchangé, "" = effacé)
        album (str ou None) : nouvel album (None = inchangé, "" = effacé)

    Valeur renvoyee :
        int : 0 si les tags ont été enregistrés, 1 en cas d'erreur
    """
    if not os.path.isfile(chemin):
        print(f"Erreur : le fichier « {chemin} » n'existe pas.", file=sys.stderr)
        return 1
    try:
        track = write_metadata(chemin, title=titre, artist=artiste, album=album)
    except ValueError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    print(f"Tags enregistrés dans « {chemin} ».")
    afficher_track(track)
    return 0


def traiter_dossier(dossier, sortie):
    """
    Role : option -d. Explore un dossier et tous ses sous-dossiers,
    affiche les métadonnées de chaque MP3/FLAC trouvé, puis génère une
    playlist XSPF si un fichier de sortie est demandé (option -o). Un
    fichier illisible est signalé ("Ignoré") sans arrêter le programme.

    Arguments :
        dossier (str) : chemin du dossier à explorer
        sortie (str ou None) : chemin du fichier .xspf à créer, ou None
            pour ne pas générer de playlist

    Valeur renvoyee :
        int : 0 si tout s'est bien passé, 1 si le dossier n'existe pas
    """
    if not os.path.isdir(dossier):
        print(f"Erreur : le dossier « {dossier} » n'existe pas.", file=sys.stderr)
        return 1

    chemins = lister_fichiers_musicaux(dossier)
    tracks = []
    for chemin in chemins:
        try:
            tracks.append(extract_metadata(chemin))
        except ValueError as erreur:
            print(f"Ignoré : {erreur}", file=sys.stderr)

    for numero, track in enumerate(tracks, start=1):
        print(f"--- Morceau {numero} ---")
        afficher_track(track)

    if sortie:
        generer_playlist_par_defaut(dossier, sortie)
        print(f"Playlist enregistrée dans « {sortie} ».")
    return 0


def lire_touche():
    """
    Role : lit sans bloquer la touche tapée au clavier. Sous Windows, la
    touche est lue directement ; sous Linux et macOS, il faut la valider
    avec Entrée.

    Arguments :
        Aucun.

    Valeur renvoyee :
        str : la touche en minuscule, ou "" si rien n'a été tapé
    """
    if os.name == "nt":
        #Sous Windows avec le module msvcrt : kbhit() dit si une touche est en attente, getwch() la lit directement
        import msvcrt
        return msvcrt.getwch().lower() if msvcrt.kbhit() else ""
    import select
    if select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.readline().strip().lower()[:1]
    return ""


def piloter_lecture(lecteur, continuer, attendre, touche):
    """
    Role : tant que la lecture continue, écoute le clavier : p met en
    pause, r reprend, s arrête la lecture. En pause, on n'interroge pas
    « continuer » (le lecteur indiquerait à tort que la lecture est finie).

    Arguments :
        lecteur (LecteurAudio) : lecteur utilisé (mettre_en_pause,
            reprendre, arreter)
        continuer (fonction) : renvoie True tant qu'il reste à lire
            (lecteur.est_en_lecture pour un morceau,
            lecteur.morceau_suivant pour une playlist)
        attendre (fonction) : fonction d'attente en secondes
        touche (fonction) : renvoie la touche tapée ("" si aucune)

    Valeur renvoyee :
        Aucune
    """
    en_pause = False
    while en_pause or continuer():
        commande = touche()
        if commande == "p" and not en_pause:
            lecteur.mettre_en_pause()
            en_pause = True
            print("Pause (r pour reprendre).")
        elif commande == "r" and en_pause:
            lecteur.reprendre()
            en_pause = False
            print("Lecture reprise.")
        elif commande == "s":
            lecteur.arreter()
            print("Lecture arrêtée.")
            return
        attendre(0.2)
    print("Lecture terminée.")


def lire_en_console(chemin, creer_lecteur=None, attendre=time.sleep,
                    touche=lire_touche):
    """
    Role : option -p. Joue un fichier MP3/FLAC, ou toutes les pistes d'une
    playlist .xspf, en laissant l'utilisateur la piloter au clavier
    (p pause, r reprendre, s arrêter, voir piloter_lecture). Pour un
    morceau, affiche d'abord son titre et son artiste. Si le fichier n'existe pas, n'est pas lisible ou si la
    carte son n'est pas disponible, affiche un message d'erreur sur la
    sortie d'erreur.

    Arguments :
        chemin (str) : chemin du fichier MP3/FLAC ou de la playlist .xspf
        creer_lecteur (fonction ou None) : fonction sans argument qui
            renvoie le lecteur audio (par défaut LecteurAudio, importé
            seulement ici pour que les autres options n'aient pas besoin
            de pygame) ; sert à tester sans son
        attendre (fonction) : fonction d'attente en secondes (par défaut
            time.sleep)
        touche (fonction) : renvoie la touche tapée, "" si aucune (par
            défaut lire_touche, le clavier) ; sert à tester sans clavier

    Valeur renvoyee :
        int : 0 si la lecture s'est terminée ou a été arrêtée avec s,
            1 en cas d'erreur
    """
    if not os.path.isfile(chemin):
        print(f"Erreur : le fichier « {chemin} » n'existe pas.", file=sys.stderr)
        return 1

    playlist = os.path.splitext(chemin)[1].lower() == ".xspf"
    track = None
    if not playlist:
        try:
            track = extract_metadata(chemin)
        except ValueError as erreur:
            print(f"Erreur : {erreur}", file=sys.stderr)
            return 1

    if creer_lecteur is None:
        from library.lecteur_audio import LecteurAudio
        creer_lecteur = LecteurAudio

    try:
        lecteur = creer_lecteur()
    except (OSError, RuntimeError) as erreur:
        print(f"Erreur : lecture audio impossible ({erreur}).", file=sys.stderr)
        return 1

    try:
        if playlist:
            print(f"Lecture de la playlist « {chemin} » (p pause, r reprendre, s arrêter)...")
            lecteur.lire_playlist(chemin)
            piloter_lecture(lecteur, lecteur.morceau_suivant, attendre, touche)
        else:
            titre = track.title or os.path.basename(chemin)
            artiste = track.artist or "artiste inconnu"
            print(f"Lecture : {titre} - {artiste} ({format_duree(track.duration)}) "
                  "(p pause, r reprendre, s arrêter)...")
            lecteur.lire_morceau(chemin)
            piloter_lecture(lecteur, lecteur.est_en_lecture, attendre, touche)
    except KeyboardInterrupt:
        print("\nLecture interrompue.")
    except (OSError, ValueError, RuntimeError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    finally:
        lecteur.fermer()
    return 0


def main(argv=None):
    """
    Role : point d'entrée du mode console. Lit la ligne de commande, vérifie
    les combinaisons d'options, puis lance le traitement d'un fichier (-f),
    la modification de ses tags (-f avec --title, --artist ou --album), la
    lecture d'un morceau ou d'une playlist (-p) ou le traitement d'un
    dossier (-d). Sans paramètre, affiche une erreur
    qui propose l'aide (-h).

    Arguments :
        argv (list[str] ou None) : arguments de la ligne de commande
            (par défaut ceux de sys.argv ; une liste permet de tester la
            fonction sans passer par le terminal)

    Valeur renvoyee :
        int : code de sortie du programme (0 si tout s'est bien passé)
    """
    parser = creer_parser()
    args = parser.parse_args(argv)

    if args.file is None and args.directory is None and args.play is None:
        parser.error("aucun paramètre : indiquez -f FICHIER, -d DOSSIER ou "
                     "-p FICHIER. Tapez -h (ou --help) pour obtenir de l'aide.")
    if args.output and args.directory is None:
        parser.error("l'option -o s'utilise avec -d (génération d'une playlist).")
    if args.infos and args.file is None:
        parser.error("l'option -i s'utilise avec -f (informations de l'album d'un fichier).")

    tags = (args.title, args.artist, args.album)
    modification = any(tag is not None for tag in tags)
    if modification and args.file is None:
        parser.error("les options --title, --artist et --album s'utilisent "
                     "avec -f (modification des tags d'un fichier).")
    if modification and args.infos:
        parser.error("l'option -i ne se combine pas avec --title, --artist "
                     "ni --album : modifiez d'abord les tags, puis relancez avec -i.")

    if args.play is not None:
        return lire_en_console(args.play)
    if args.file is not None:
        if modification:
            return modifier_tags(args.file, *tags)
        return traiter_fichier(args.file, args.infos)
    return traiter_dossier(args.directory, args.output)


if __name__ == "__main__":
    sys.exit(main())
