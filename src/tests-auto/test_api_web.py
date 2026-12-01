"""
test_api_web.py

Nom : test_api_web.py
Role : tests automatiques de la recuperation d'informations d'album et de
       paroles par API Web (src/library/api_web.py). Aucun test n'utilise
       Internet : les reponses des serveurs sont simulees par une fausse
       fonction de lecture, au meme format que les vraies reponses de
       MusicBrainz et de lyrics.ovh.
Auteur : LAIFAOUI Ines
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_api_web -v
            (depuis le dossier src/tests-auto)
"""

import json
import os
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

# ajout du dossier src au chemin de recherche, pour trouver le package library
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library import api_web
from library.api_web import ErreurApi
from library.playlist_xspf import chemin_vers_uri

# reponse de recherche MusicBrainz (une edition, un seul artiste)
RECHERCHE = {
    "releases": [
        {
            "id": "abc-123",
            "title": "Album Test",
            "date": "2000-07-10",
            "artist-credit": [{"name": "Groupe Test", "joinphrase": ""}],
        }
    ]
}

# detail de l'edition : 2 disques, 3 pistes, une sans duree
DETAIL = {
    "title": "Album Test",
    "date": "2000-07-10",
    "artist-credit": [{"name": "Groupe Test", "joinphrase": ""}],
    "media": [
        {"tracks": [
            {"title": "Premier", "length": 215000},
            {"title": "Deuxieme", "length": 61500},
        ]},
        {"tracks": [
            {"title": "Troisieme", "length": None},
        ]},
    ],
}


class FauxServeur:
    """
    Role : remplace la fonction lire_json dans les tests. Elle repond
    avec des reponses preparees a l'avance et garde la liste des URL
    demandees, pour verifier ce que le code a vraiment interroge.

    Attributs d'instance :
        reponses (dict) : associe un debut d'URL a la reponse a renvoyer
            (un dict JSON) ou a l'erreur a lever (une ErreurApi)
        urls (list[str]) : les URL demandees, dans l'ordre

    Prototypes des methodes :
        __init__(self, reponses)
        __call__(self, url)
    """

    def __init__(self, reponses):
        """
        Role : prepare le faux serveur.

        Arguments :
            self (FauxServeur) : le faux serveur en creation
            reponses (dict) : debut d'URL -> reponse (dict) ou ErreurApi

        Valeur renvoyee :
            None
        """
        self.reponses = reponses
        self.urls = []

    def __call__(self, url):
        """
        Role : simule une requete : memorise l'URL puis renvoie (ou leve)
        la reponse prevue pour elle.

        Arguments :
            self (FauxServeur) : le faux serveur
            url (str) : l'URL demandee

        Valeur renvoyee :
            dict : la reponse JSON simulee. Leve ErreurApi si une erreur
                a ete prevue pour cette URL ou s'il n'y a aucune reponse.
        """
        self.urls.append(url)
        for debut, reponse in self.reponses.items():
            if url.startswith(debut):
                if isinstance(reponse, ErreurApi):
                    raise reponse
                return reponse
        raise ErreurApi("aucune reponse prevue pour " + url)


def faux_serveur_complet(paroles):
    """
    Role : construit un faux serveur qui connait l'album de test et les
    paroles donnees.

    Arguments :
        paroles (dict) : titre du morceau -> reponse de lyrics.ovh
            (dict) ou ErreurApi

    Valeur renvoyee :
        FauxServeur : le faux serveur pret a l'emploi
    """
    reponses = {
        api_web.URL_MUSICBRAINZ + "/release/?": RECHERCHE,
        api_web.URL_MUSICBRAINZ + "/release/abc-123": DETAIL,
    }
    for titre, reponse in paroles.items():
        reponses[api_web.construire_url_paroles("Groupe Test", titre)] = reponse
    return FauxServeur(reponses)


class TestConstructionUrl(unittest.TestCase):
    """
    Role : verifie les fonctions qui construisent les URL des API.

    Attributs d'instance :
        aucun

    Prototypes des methodes :
        test_*(self) : un test par comportement verifie
    """

    def test_recherche_album_encodee(self):
        """
        Role : les espaces et les accents sont encodes dans l'URL de
        recherche, et le format JSON est demande.

        Arguments :
            self (TestConstructionUrl) : instance de test

        Valeur renvoyee :
            None
        """
        url = api_web.construire_url_recherche_album("Les Etoiles", "Ete 99")
        self.assertTrue(url.startswith(api_web.URL_MUSICBRAINZ + "/release/?query="))
        self.assertNotIn(" ", url)
        self.assertIn("fmt=json", url)

    def test_recherche_album_guillemets_proteges(self):
        """
        Role : un guillemet dans le titre ne casse pas la requete (il est
        precede d'un antislash).

        Arguments :
            self (TestConstructionUrl) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(api_web.echapper_requete('Dis "oui"'), 'Dis \\"oui\\"')
        self.assertEqual(api_web.echapper_requete("a\\b"), "a\\\\b")

    def test_url_pistes(self):
        """
        Role : l'URL du detail d'une edition contient son identifiant et
        demande les enregistrements (les pistes).

        Arguments :
            self (TestConstructionUrl) : instance de test

        Valeur renvoyee :
            None
        """
        url = api_web.construire_url_pistes("abc-123")
        self.assertEqual(url, api_web.URL_MUSICBRAINZ + "/release/abc-123?inc=recordings&fmt=json")

    def test_url_paroles_avec_slash_et_accent(self):
        """
        Role : un "/" ou un accent dans un titre est encode et ne change
        pas la structure de l'adresse.

        Arguments :
            self (TestConstructionUrl) : instance de test

        Valeur renvoyee :
            None
        """
        url = api_web.construire_url_paroles("AC/DC", "Été")
        self.assertEqual(url, api_web.URL_PAROLES + "/AC%2FDC/%C3%89t%C3%A9")


class TestExtraction(unittest.TestCase):
    """
    Role : verifie la lecture des reponses JSON de MusicBrainz.

    Attributs d'instance :
        aucun

    Prototypes des methodes :
        test_*(self) : un test par comportement verifie
    """

    def test_nom_artiste_plusieurs_artistes(self):
        """
        Role : plusieurs artistes sont mis bout a bout avec leur texte de
        liaison.

        Arguments :
            self (TestExtraction) : instance de test

        Valeur renvoyee :
            None
        """
        release = {"artist-credit": [
            {"name": "Alice", "joinphrase": " & "},
            {"name": "Bob", "joinphrase": ""},
        ]}
        self.assertEqual(api_web.nom_artiste(release), "Alice & Bob")

    def test_nom_artiste_absent(self):
        """
        Role : sans "artist-credit", le nom est une chaine vide.

        Arguments :
            self (TestExtraction) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(api_web.nom_artiste({}), "")

    def test_choisir_edition(self):
        """
        Role : la premiere edition est choisie ; sans resultat, None.

        Arguments :
            self (TestExtraction) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(api_web.choisir_edition(RECHERCHE)["id"], "abc-123")
        self.assertIsNone(api_web.choisir_edition({"releases": []}))
        self.assertIsNone(api_web.choisir_edition({}))

    def test_extraire_pistes_numerotation_et_durees(self):
        """
        Role : les pistes de plusieurs disques sont numerotees a la suite,
        les durees sont converties en secondes, et une duree absente
        donne None.

        Arguments :
            self (TestExtraction) : instance de test

        Valeur renvoyee :
            None
        """
        pistes = api_web.extraire_pistes(DETAIL)
        self.assertEqual([p["numero"] for p in pistes], [1, 2, 3])
        self.assertEqual([p["titre"] for p in pistes], ["Premier", "Deuxieme", "Troisieme"])
        self.assertEqual(pistes[0]["duree"], 215.0)
        self.assertEqual(pistes[1]["duree"], 61.5)
        self.assertIsNone(pistes[2]["duree"])
        self.assertTrue(all(p["paroles"] is None for p in pistes))

    def test_extraire_pistes_sans_media(self):
        """
        Role : une edition sans pistes donne une liste vide.

        Arguments :
            self (TestExtraction) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(api_web.extraire_pistes({}), [])


class TestChercherAlbum(unittest.TestCase):
    """
    Role : verifie chercher_album avec un faux serveur.

    Attributs d'instance :
        aucun

    Prototypes des methodes :
        test_*(self) : un test par comportement verifie
    """

    def test_album_trouve(self):
        """
        Role : l'album est trouve, avec son titre, son artiste, sa date et
        ses pistes ; deux requetes sont faites (recherche puis detail).

        Arguments :
            self (TestChercherAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = faux_serveur_complet({})
        infos = api_web.chercher_album("Groupe Test", "Album Test", serveur, pause=False)
        self.assertEqual(infos["titre"], "Album Test")
        self.assertEqual(infos["artiste"], "Groupe Test")
        self.assertEqual(infos["date"], "2000-07-10")
        self.assertEqual(len(infos["pistes"]), 3)
        self.assertEqual(len(serveur.urls), 2)

    def test_album_introuvable(self):
        """
        Role : une recherche sans resultat donne None, sans seconde
        requete.

        Arguments :
            self (TestChercherAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = FauxServeur({api_web.URL_MUSICBRAINZ: {"releases": []}})
        self.assertIsNone(api_web.chercher_album("X", "Y", serveur, pause=False))
        self.assertEqual(len(serveur.urls), 1)

    def test_erreur_reseau_propagee(self):
        """
        Role : si le serveur est injoignable, l'ErreurApi remonte a
        l'appelant (qui affichera un message).

        Arguments :
            self (TestChercherAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = FauxServeur({api_web.URL_MUSICBRAINZ: ErreurApi("connexion impossible")})
        with self.assertRaises(ErreurApi):
            api_web.chercher_album("X", "Y", serveur, pause=False)


class TestChercherParoles(unittest.TestCase):
    """
    Role : verifie chercher_paroles avec un faux serveur.

    Attributs d'instance :
        aucun

    Prototypes des methodes :
        test_*(self) : un test par comportement verifie
    """

    def test_paroles_trouvees(self):
        """
        Role : les paroles sont renvoyees sans espaces autour.

        Arguments :
            self (TestChercherParoles) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = FauxServeur({api_web.URL_PAROLES: {"lyrics": "  ligne 1\nligne 2\n"}})
        self.assertEqual(api_web.chercher_paroles("A", "B", serveur), "ligne 1\nligne 2")

    def test_erreur_404_donne_none(self):
        """
        Role : "introuvable" (404) n'est pas une erreur : renvoie None.

        Arguments :
            self (TestChercherParoles) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = FauxServeur({api_web.URL_PAROLES: ErreurApi("erreur 404", 404)})
        self.assertIsNone(api_web.chercher_paroles("A", "B", serveur))

    def test_autre_erreur_propagee(self):
        """
        Role : une panne du serveur (503) ou du reseau n'est pas cachee.

        Arguments :
            self (TestChercherParoles) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = FauxServeur({api_web.URL_PAROLES: ErreurApi("erreur 503", 503)})
        with self.assertRaises(ErreurApi):
            api_web.chercher_paroles("A", "B", serveur)

    def test_lignes_de_metadonnees_retirees(self):
        """
        Role :
            les lignes [mm:ss...] sont retirees, le reste est conserve.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        reponse = {"lyrics": "[00:00.00-1] Composed by : Tool\n\nLigne 1\nLigne 2"}
        paroles = api_web.chercher_paroles("Tool", "Lateralus", lambda url: reponse)
        self.assertEqual(paroles, "Ligne 1\nLigne 2")

    def test_que_des_metadonnees_donne_none(self):
        """
        Role :
            si seules des metadonnees sont renvoyees, il n'y a pas de
            paroles.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        reponse = {"lyrics": "[00:00.00-1] Composed by : Tool\n[00:00.00-1] Lyrics by : Tool"}
        self.assertIsNone(api_web.chercher_paroles("Tool", "Faaip de Oiad", lambda url: reponse))

    def test_paroles_vides_ou_absentes(self):
        """
        Role : des paroles vides, blanches ou une reponse sans la cle
        "lyrics" donnent None.

        Arguments :
            self (TestChercherParoles) : instance de test

        Valeur renvoyee :
            None
        """
        for reponse in ({"lyrics": ""}, {"lyrics": "  \n"}, {"error": "No lyrics found"}):
            serveur = FauxServeur({api_web.URL_PAROLES: reponse})
            self.assertIsNone(api_web.chercher_paroles("A", "B", serveur))


class TestObtenirInfosAlbum(unittest.TestCase):
    """
    Role : verifie obtenir_infos_album, qui assemble l'album et les
    paroles de toutes ses pistes.

    Attributs d'instance :
        aucun

    Prototypes des methodes :
        test_*(self) : un test par comportement verifie
    """

    def test_toutes_les_paroles(self):
        """
        Role : chaque piste recoit ses paroles, sans avertissement.

        Arguments :
            self (TestObtenirInfosAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = faux_serveur_complet({
            "Premier": {"lyrics": "paroles 1"},
            "Deuxieme": {"lyrics": "paroles 2"},
            "Troisieme": {"lyrics": "paroles 3"},
        })
        infos = api_web.obtenir_infos_album("Groupe Test", "Album Test", serveur, pause=False)
        self.assertEqual([p["paroles"] for p in infos["pistes"]],
                         ["paroles 1", "paroles 2", "paroles 3"])
        self.assertEqual(infos["avertissements"], [])

    def test_paroles_manquantes_sans_avertissement(self):
        """
        Role : un morceau sans paroles (404) reste dans la liste, sans
        paroles et sans avertissement.

        Arguments :
            self (TestObtenirInfosAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = faux_serveur_complet({
            "Premier": {"lyrics": "paroles 1"},
            "Deuxieme": ErreurApi("erreur 404", 404),
            "Troisieme": {"lyrics": "paroles 3"},
        })
        infos = api_web.obtenir_infos_album("Groupe Test", "Album Test", serveur, pause=False)
        self.assertIsNone(infos["pistes"][1]["paroles"])
        self.assertEqual(infos["pistes"][2]["paroles"], "paroles 3")
        self.assertEqual(infos["avertissements"], [])

    def test_panne_sur_un_morceau_garde_les_autres(self):
        """
        Role : une panne reseau sur un morceau ajoute un avertissement
        mais les autres morceaux gardent leurs paroles.

        Arguments :
            self (TestObtenirInfosAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = faux_serveur_complet({
            "Premier": {"lyrics": "paroles 1"},
            "Deuxieme": ErreurApi("connexion impossible"),
            "Troisieme": {"lyrics": "paroles 3"},
        })
        infos = api_web.obtenir_infos_album("Groupe Test", "Album Test", serveur, pause=False)
        self.assertEqual(infos["pistes"][0]["paroles"], "paroles 1")
        self.assertIsNone(infos["pistes"][1]["paroles"])
        self.assertEqual(infos["pistes"][2]["paroles"], "paroles 3")
        self.assertEqual(len(infos["avertissements"]), 1)
        self.assertIn("Deuxieme", infos["avertissements"][0])

    def test_suivi_appele_pour_chaque_piste(self):
        """
        Role : la fonction de suivi recoit (numero, total, titre) pour
        chaque piste, dans l'ordre.

        Arguments :
            self (TestObtenirInfosAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        appels = []

        def noter(numero, total, titre):
            """
            Role : memorise un appel de suivi.

            Arguments :
                numero (int) : numero de la piste
                total (int) : nombre de pistes
                titre (str) : titre de la piste

            Valeur renvoyee :
                None
            """
            appels.append((numero, total, titre))

        serveur = faux_serveur_complet({})
        api_web.obtenir_infos_album("Groupe Test", "Album Test", serveur, pause=False, suivi=noter)
        self.assertEqual(appels, [(1, 3, "Premier"), (2, 3, "Deuxieme"), (3, 3, "Troisieme")])

    def test_album_introuvable(self):
        """
        Role : un album introuvable donne None.

        Arguments :
            self (TestObtenirInfosAlbum) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = FauxServeur({api_web.URL_MUSICBRAINZ: {"releases": []}})
        self.assertIsNone(api_web.obtenir_infos_album("X", "Y", serveur, pause=False))


class TestAffichage(unittest.TestCase):
    """
    Role : verifie la mise en forme du texte affiche.

    Attributs d'instance :
        aucun

    Prototypes des methodes :
        test_*(self) : un test par comportement verifie
    """

    def test_format_duree(self):
        """
        Role : les durees sont affichees en mm:ss, et "--:--" si inconnue.

        Arguments :
            self (TestAffichage) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(api_web.format_duree(215.0), "03:35")
        self.assertEqual(api_web.format_duree(61.5), "01:02")
        self.assertEqual(api_web.format_duree(None), "--:--")

    def test_formater_infos_avec_et_sans_paroles(self):
        """
        Role : le texte contient l'album, l'artiste, les pistes et, au
        choix, leurs paroles ou "(paroles non disponibles)".

        Arguments :
            self (TestAffichage) : instance de test

        Valeur renvoyee :
            None
        """
        serveur = faux_serveur_complet({
            "Premier": {"lyrics": "mes paroles"},
            "Deuxieme": ErreurApi("erreur 404", 404),
            "Troisieme": ErreurApi("connexion impossible"),
        })
        infos = api_web.obtenir_infos_album("Groupe Test", "Album Test", serveur, pause=False)

        texte = api_web.formater_infos(infos)
        self.assertIn("Album   : Album Test", texte)
        self.assertIn("Artiste : Groupe Test", texte)
        self.assertIn("01. Premier (03:35)", texte)
        self.assertIn("mes paroles", texte)
        self.assertIn("(paroles non disponibles)", texte)
        self.assertIn("Attention : ", texte)

        sans = api_web.formater_infos(infos, avec_paroles=False)
        self.assertNotIn("mes paroles", sans)
        self.assertNotIn("(paroles non disponibles)", sans)


class TestLireJson(unittest.TestCase):
    """
    Role : verifie lire_json sans Internet : des adresses file:// (fichiers
    du disque) et un port ferme de la machine locale permettent de
    reproduire les cas de succes et d'erreur.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        url_fichier(self, contenu)
        test_*(self) : un test par comportement verifie
    """

    def setUp(self):
        """
        Role : cree le dossier temporaire du test.

        Arguments :
            self (TestLireJson) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name

    def tearDown(self):
        """
        Role : supprime le dossier temporaire.

        Arguments :
            self (TestLireJson) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp.cleanup()

    def url_fichier(self, contenu):
        """
        Role : ecrit un fichier texte dans le dossier temporaire et
        renvoie son adresse file://.

        Arguments :
            self (TestLireJson) : instance de test
            contenu (str) : texte a ecrire dans le fichier

        Valeur renvoyee :
            str : l'adresse file:///... du fichier (valable sous Linux et
                sous Windows, grace a chemin_vers_uri)
        """
        chemin = os.path.join(self.dossier, "reponse.json")
        with open(chemin, "w", encoding="UTF-8") as fichier:
            fichier.write(contenu)
        return chemin_vers_uri(chemin)

    def test_json_valide(self):
        """
        Role : un JSON valide est decode en dictionnaire (accents compris).

        Arguments :
            self (TestLireJson) : instance de test

        Valeur renvoyee :
            None
        """
        url = self.url_fichier(json.dumps({"lyrics": "été"}, ensure_ascii=False))
        self.assertEqual(api_web.lire_json(url), {"lyrics": "été"})

    def test_nouvel_essai_apres_503(self):
        """
        Role :
            un 503 isole est retente, la 2e reponse (valide) est renvoyee.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        erreur_503 = urllib.error.HTTPError("https://exemple.org", 503, "indisponible", None, None)
        bonne_reponse = mock.MagicMock()
        bonne_reponse.__enter__.return_value.read.return_value = b'{"ok": 1}'
        with mock.patch("library.api_web.urllib.request.urlopen",
                        side_effect=[erreur_503, bonne_reponse]), \
                mock.patch("library.api_web.time.sleep"):
            self.assertEqual(api_web.lire_json("https://exemple.org"), {"ok": 1})

    def test_503_persistant_leve_erreur_apres_les_essais(self):
        """
        Role :
            si le serveur reste en 503, l'erreur est levee apres
            NOMBRE_ESSAIS essais.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        erreur_503 = urllib.error.HTTPError("https://exemple.org", 503, "indisponible", None, None)
        with mock.patch("library.api_web.urllib.request.urlopen",
                        side_effect=erreur_503) as faux_urlopen, \
                mock.patch("library.api_web.time.sleep"):
            with self.assertRaises(ErreurApi) as contexte:
                api_web.lire_json("https://exemple.org")
        self.assertEqual(contexte.exception.code, 503)
        self.assertEqual(faux_urlopen.call_count, api_web.NOMBRE_ESSAIS)

    def test_json_invalide(self):
        """
        Role : une reponse qui n'est pas du JSON leve une ErreurApi.

        Arguments :
            self (TestLireJson) : instance de test

        Valeur renvoyee :
            None
        """
        with self.assertRaises(ErreurApi) as contexte:
            api_web.lire_json(self.url_fichier("<html>pas du json</html>"))
        # on verifie la raison : le fichier est lu, mais ce n'est pas du JSON
        self.assertIn("JSON", contexte.exception.message)

    def test_serveur_injoignable(self):
        """
        Role : un serveur qui ne repond pas (port ferme) leve une
        ErreurApi, sans code HTTP.

        Arguments :
            self (TestLireJson) : instance de test

        Valeur renvoyee :
            None
        """
        with self.assertRaises(ErreurApi) as contexte:
            api_web.lire_json("http://127.0.0.1:1/")
        self.assertIsNone(contexte.exception.code)


if __name__ == "__main__":
    unittest.main()
