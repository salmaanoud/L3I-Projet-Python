#!/usr/bin/python3
# -*- coding: UTF-8 -*-
"""
api_web.py

Nom : api_web.py
Role : recuperation des informations completes d'un album (titre, artiste,
       date, liste des pistes) et des paroles de chacun de ses morceaux
       via des API Web. Les informations d'album viennent de MusicBrainz
       (https://musicbrainz.org/doc/MusicBrainz_API) et les paroles de
       lyrics.ovh (https://github.com/NTag/lyrics.ovh). Aucune cle d'API
       n'est necessaire. Les requetes HTTP sont faites avec urllib et les
       reponses JSON lues avec json (bibliotheque standard). Les fonctions
       qui font une requete prennent en argument la fonction de lecture
       ("lecteur") : par defaut lire_json, mais les tests la remplacent
       par une fausse fonction pour ne pas avoir besoin d'Internet.
Auteur : LAIFAOUI Ines
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 api_web.py <artiste> <album>
            (depuis le dossier src/library ; necessite une connexion
            Internet)
"""

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

URL_MUSICBRAINZ = "https://musicbrainz.org/ws/2"
URL_PAROLES = "https://api.lyrics.ovh/v1"

# MusicBrainz demande qu'on s'identifie dans chaque requete
AGENT_UTILISATEUR = "L3I-Projet-Python/1.0 (projet universitaire L3 Informatique)"

# temps maximum d'attente d'une reponse, en secondes
DELAI_MAX = 10

# MusicBrainz limite a environ une requete par seconde
PAUSE_ENTRE_REQUETES = 1.1
NOMBRE_ESSAIS = 3
PAUSE_NOUVEL_ESSAI = 3


class ErreurApi(Exception):
    """
    Role : erreur levee quand une requete vers une API Web echoue
    (pas de connexion, serveur indisponible, reponse illisible...).

    Attributs d'instance :
        message (str) : explication de l'erreur, en francais
        code (int ou None) : code HTTP renvoye par le serveur (404 pour
            "introuvable", 503 pour "indisponible"...), ou None si
            l'erreur n'est pas une reponse du serveur

    Prototypes des methodes :
        __init__(self, message, code=None)
    """

    def __init__(self, message, code=None):
        """
        Role : cree l'erreur avec son message et son code HTTP eventuel.

        Arguments :
            self (ErreurApi) : l'erreur en cours de creation
            message (str) : explication de l'erreur
            code (int ou None) : code HTTP du serveur, s'il y en a un

        Valeur renvoyee :
            None
        """
        super().__init__(message)
        self.message = message
        self.code = code


def lire_json(url):
    """
    Role : envoie une requete HTTP GET vers une URL et renvoie la reponse
    JSON decodee. Toutes les erreurs possibles sont transformees en
    ErreurApi, pour que le reste du programme n'ait qu'un seul type
    d'erreur a gerer.

    Arguments :
        url (str) : adresse complete a interroger (https://...)

    Valeur renvoyee :
        dict : le contenu JSON de la reponse (un objet JSON devient un
            dict)
    """
    requete = urllib.request.Request(url, headers={"User-Agent": AGENT_UTILISATEUR})
    for essai in range(1, NOMBRE_ESSAIS + 1):
        try:
            with urllib.request.urlopen(requete, timeout=DELAI_MAX) as reponse:
                corps = reponse.read().decode("utf-8")
            break
        except urllib.error.HTTPError as erreur:
            if erreur.code == 503 and essai < NOMBRE_ESSAIS:
                time.sleep(PAUSE_NOUVEL_ESSAI)
                continue
            serveur = urllib.parse.urlparse(url).netloc
            message = f"le serveur {serveur} a repondu avec l'erreur {erreur.code}"
            if erreur.code == 503:
                message += " (service indisponible ou trop de requetes, reessayez dans un instant)"
            raise ErreurApi(message, erreur.code)
        except urllib.error.URLError:
            raise ErreurApi("connexion impossible (verifiez votre acces a Internet)")
        except OSError:
            raise ErreurApi("le serveur n'a pas repondu a temps")

    try:
        return json.loads(corps)
    except ValueError:
        raise ErreurApi("la reponse du serveur n'est pas du JSON valide")


def echapper_requete(texte):
    """
    Role : protege les caracteres \\ et " d'un texte pour l'inserer entre
    guillemets dans une requete de recherche MusicBrainz (syntaxe Lucene).

    Arguments :
        texte (str) : nom d'artiste ou d'album

    Valeur renvoyee :
        str : le texte avec \\ et " precedes d'un antislash
    """
    texte = texte.replace("\\", "\\\\")
    texte = texte.replace('"', '\\"')
    return texte


def construire_url_recherche_album(artiste, album):
    """
    Role : construit l'URL de recherche MusicBrainz d'un album a partir
    du nom de l'artiste et du titre de l'album.

    Arguments :
        artiste (str) : nom de l'artiste
        album (str) : titre de l'album

    Valeur renvoyee :
        str : l'URL de recherche, avec les caracteres speciaux encodes
            (espaces, accents...)
    """
    requete = f'release:"{echapper_requete(album)}" AND artist:"{echapper_requete(artiste)}"'
    parametres = urllib.parse.urlencode({"query": requete, "fmt": "json", "limit": 5})
    return f"{URL_MUSICBRAINZ}/release/?{parametres}"


def construire_url_pistes(identifiant):
    """
    Role : construit l'URL qui donne le detail d'une edition d'album
    MusicBrainz, avec la liste de ses pistes.

    Arguments :
        identifiant (str) : identifiant MusicBrainz (MBID) de l'edition

    Valeur renvoyee :
        str : l'URL du detail de l'edition, au format JSON
    """
    identifiant = urllib.parse.quote(identifiant, safe="")
    return f"{URL_MUSICBRAINZ}/release/{identifiant}?inc=recordings&fmt=json"


def construire_url_paroles(artiste, titre):
    """
    Role : construit l'URL de lyrics.ovh pour les paroles d'un morceau.

    Arguments :
        artiste (str) : nom de l'artiste
        titre (str) : titre du morceau

    Valeur renvoyee :
        str : l'URL, avec l'artiste et le titre encodes (un "/" dans un
            titre, par exemple, ne casse pas l'adresse)
    """
    artiste = urllib.parse.quote(artiste, safe="")
    titre = urllib.parse.quote(titre, safe="")
    return f"{URL_PAROLES}/{artiste}/{titre}"


def nom_artiste(release):
    """
    Role : reconstitue le nom de l'artiste d'une edition d'album a partir
    de la cle "artist-credit" de MusicBrainz (une liste, car il peut y
    avoir plusieurs artistes).

    Arguments :
        release (dict) : une edition d'album, telle que renvoyee par
            MusicBrainz

    Valeur renvoyee :
        str : les noms des artistes mis bout a bout, ou "" si absents
    """
    noms = []
    for credit in release.get("artist-credit", []):
        noms.append(credit.get("name", ""))
        noms.append(credit.get("joinphrase", ""))
    return "".join(noms).strip()


def choisir_edition(reponse):
    """
    Role : dans la reponse d'une recherche MusicBrainz, choisit la
    premiere edition d'album (MusicBrainz classe les resultats par
    pertinence).

    Arguments :
        reponse (dict) : reponse JSON de la recherche, avec une cle
            "releases" (liste d'editions)

    Valeur renvoyee :
        dict ou None : la premiere edition, ou None si la recherche n'a
            rien trouve
    """
    editions = reponse.get("releases", [])
    if not editions:
        return None
    return editions[0]


def extraire_pistes(edition):
    """
    Role : extrait la liste des pistes d'une edition d'album MusicBrainz
    (cle "media", un element par disque, qui contient une liste de
    "tracks").

    Arguments :
        edition (dict) : le detail d'une edition, obtenu avec
            construire_url_pistes

    Valeur renvoyee :
        list[dict] : une piste par element, avec les cles "numero" (int,
            a partir de 1 sur l'ensemble des disques), "titre" (str),
            "duree" (float, en secondes, ou None si inconnue) et
            "paroles" (None, a remplir ensuite)
    """
    pistes = []
    for disque in edition.get("media", []):
        for piste in disque.get("tracks", []):
            duree_ms = piste.get("length")
            pistes.append({
                "numero": len(pistes) + 1,
                "titre": piste.get("title", ""),
                "duree": duree_ms / 1000 if duree_ms else None,
                "paroles": None,
            })
    return pistes


def chercher_album(artiste, album, lecteur=lire_json, pause=True):
    """
    Role : recherche un album sur MusicBrainz et renvoie ses informations
    (titre, artiste, date, pistes). Deux requetes sont faites : la
    recherche, puis le detail de l'edition trouvee.

    Arguments :
        artiste (str) : nom de l'artiste
        album (str) : titre de l'album
        lecteur (fonction) : fonction qui prend une URL et renvoie la
            reponse JSON (par defaut lire_json)
        pause (bool) : True pour attendre entre les deux requetes
            (limite de MusicBrainz), False dans les tests

    Valeur renvoyee :
        dict ou None : {"titre", "artiste", "date", "pistes"} (les pistes
            sont decrites dans extraire_pistes), ou None si l'album n'est
            pas trouve. Leve ErreurApi si une requete echoue.
    """
    resultat = lecteur(construire_url_recherche_album(artiste, album))
    edition = choisir_edition(resultat)
    if edition is None or not edition.get("id"):
        return None

    if pause:
        time.sleep(PAUSE_ENTRE_REQUETES)
    detail = lecteur(construire_url_pistes(edition["id"]))

    return {
        "titre": detail.get("title", edition.get("title", "")),
        "artiste": nom_artiste(detail) or nom_artiste(edition),
        "date": detail.get("date", edition.get("date", "")),
        "pistes": extraire_pistes(detail),
    }


def nettoyer_paroles(texte):
    """
    Role : retire des paroles les lignes de metadonnees au format LRC
    (par exemple "[00:00.00-1] Composed by : ...") que lyrics.ovh renvoie
    parfois a la place des vraies paroles.

    Arguments :
        texte (str) : paroles brutes renvoyees par le serveur

    Valeur renvoyee :
        str : les paroles sans les lignes de metadonnees, sans espaces
            inutiles au debut et a la fin (chaine vide s'il ne reste rien)
    """
    lignes = [ligne for ligne in texte.splitlines()
              if not re.match(r"\s*\[\d+:\d+", ligne)]
    return "\n".join(lignes).strip()


def chercher_paroles(artiste, titre, lecteur=lire_json):
    """
    Role : cherche les paroles d'un morceau sur lyrics.ovh.

    Arguments :
        artiste (str) : nom de l'artiste
        titre (str) : titre du morceau
        lecteur (fonction) : fonction qui prend une URL et renvoie la
            reponse JSON (par defaut lire_json)

    Valeur renvoyee :
        str ou None : les paroles, ou None si le serveur n'en a pas pour
            ce morceau (reponse 404 ou paroles vides). Leve ErreurApi
            pour tout autre probleme (pas d'Internet, serveur en panne...).
    """
    try:
        reponse = lecteur(construire_url_paroles(artiste, titre))
    except ErreurApi as erreur:
        if erreur.code == 404:
            return None
        raise

    paroles = nettoyer_paroles(reponse.get("lyrics", "") or "")
    if not paroles:
        return None
    return paroles


def obtenir_infos_album(artiste, album, lecteur=lire_json, pause=True, suivi=None):
    """
    Role : renvoie les informations completes d'un album : celles de
    MusicBrainz (titre, artiste, date, pistes), avec les paroles de
    chaque morceau ajoutees. Si les paroles d'un morceau ne peuvent pas
    etre lues, le morceau est garde sans paroles et un avertissement est
    ajoute.

    Arguments :
        artiste (str) : nom de l'artiste
        album (str) : titre de l'album
        lecteur (fonction) : fonction qui prend une URL et renvoie la
            reponse JSON (par defaut lire_json)
        pause (bool) : True pour attendre entre les requetes MusicBrainz
        suivi (fonction ou None) : appelee avant les paroles de chaque
            piste avec (numero, total, titre), pour afficher une
            progression (None pour ne rien faire)

    Valeur renvoyee :
        dict ou None : {"titre", "artiste", "date", "pistes",
            "avertissements"} ("avertissements" est une liste de textes),
            ou None si l'album n'est pas trouve. Leve ErreurApi si la
            recherche de l'album echoue.
    """
    infos = chercher_album(artiste, album, lecteur, pause)
    if infos is None:
        return None

    infos["avertissements"] = []
    total = len(infos["pistes"])
    for piste in infos["pistes"]:
        if suivi is not None:
            suivi(piste["numero"], total, piste["titre"])
        try:
            piste["paroles"] = chercher_paroles(infos["artiste"] or artiste,
                                                piste["titre"], lecteur)
        except ErreurApi as erreur:
            infos["avertissements"].append(
                f"paroles de « {piste['titre']} » non lues : {erreur.message}")
    return infos


def format_duree(secondes):
    """
    Role : convertit une duree en secondes en texte mm:ss.

    Arguments :
        secondes (float ou None) : duree en secondes

    Valeur renvoyee :
        str : la duree arrondie a la seconde (ex : "03:34"), ou "--:--"
            si elle est inconnue
    """
    if secondes is None:
        return "--:--"
    total = int(round(secondes))
    return f"{total // 60:02d}:{total % 60:02d}"


def formater_infos(infos, avec_paroles=True):
    """
    Role : met en forme en texte les informations d'un album, pour les
    afficher dans la console ou dans l'interface graphique.

    Arguments :
        infos (dict) : resultat de obtenir_infos_album (non None)
        avec_paroles (bool) : True pour inclure les paroles sous chaque
            piste

    Valeur renvoyee :
        str : le texte, sur plusieurs lignes
    """
    lignes = [
        f"Album   : {infos['titre'] or '(inconnu)'}",
        f"Artiste : {infos['artiste'] or '(inconnu)'}",
        f"Date    : {infos['date'] or '(inconnue)'}",
        f"Pistes  : {len(infos['pistes'])}",
    ]
    for piste in infos["pistes"]:
        lignes.append("")
        lignes.append(f"{piste['numero']:02d}. {piste['titre']} ({format_duree(piste['duree'])})")
        if avec_paroles:
            if piste["paroles"]:
                lignes.append(piste["paroles"])
            else:
                lignes.append("(paroles non disponibles)")
    for avertissement in infos.get("avertissements", []):
        lignes.append("")
        lignes.append(f"Attention : {avertissement}")
    return "\n".join(lignes)


def afficher_progression(numero, total, titre):
    """
    Role : affiche dans la console la progression de la recherche des
    paroles (sur la sortie d'erreur, pour ne pas se melanger au resultat).
    Peut etre passee en argument "suivi" de obtenir_infos_album.

    Arguments :
        numero (int) : numero de la piste en cours (a partir de 1)
        total (int) : nombre total de pistes de l'album
        titre (str) : titre de la piste en cours

    Valeur renvoyee :
        None
    """
    print(f"paroles {numero}/{total} : {titre}", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage : python3 api_web.py <artiste> <album>")
        sys.exit(1)

    artiste_cible, album_cible = sys.argv[1], sys.argv[2]
    try:
        resultat_album = obtenir_infos_album(artiste_cible, album_cible,
                                             suivi=afficher_progression)
    except ErreurApi as erreur_api:
        print(f"Erreur : {erreur_api.message}", file=sys.stderr)
        sys.exit(1)

    if resultat_album is None:
        print("Album introuvable.")
        sys.exit(1)
    print(formater_infos(resultat_album))
