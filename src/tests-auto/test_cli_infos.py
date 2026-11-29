"""
test_cli_infos.py

Nom : test_cli_infos.py
Role : tests automatiques de l'option -i du mode console (src/cli/cli.py),
       qui affiche les informations complètes de l'album et les paroles
       via une API Web. L'appel à l'API est remplacé par une fausse
       fonction : aucun test n'utilise Internet.
Auteur : LAIFAOUI Ines
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_cli_infos -v
            (depuis le dossier src/tests-auto)
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest

# ajout des dossiers src et src/cli au chemin de recherche
DOSSIER_SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, DOSSIER_SRC)
sys.path.insert(0, os.path.join(DOSSIER_SRC, "cli"))

import outils_audio
import cli
from library.api_web import ErreurApi

INFOS_ALBUM = {
    "titre": "Album Test",
    "artiste": "Groupe Test",
    "date": "2000-07-10",
    "pistes": [
        {"numero": 1, "titre": "Premier", "duree": 215.0, "paroles": "mes paroles"},
    ],
    "avertissements": [],
}


def lancer(*arguments):
    """
    Role : execute cli.main avec ces arguments et recupere ce qu'il
    affiche.

    Arguments :
        *arguments (str) : les arguments de la ligne de commande

    Valeur renvoyee :
        tuple : (code de sortie (int), texte de stdout (str), texte de
            stderr (str))
    """
    sortie, erreur = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreur):
        try:
            code = cli.main(list(arguments))
        except SystemExit as quitter:
            code = quitter.code
    return code, sortie.getvalue(), erreur.getvalue()


class TestOptionInfos(unittest.TestCase):
    """
    Role : regroupe les tests de l'option -i. Chaque test travaille dans
    un dossier temporaire, et la vraie fonction de recherche d'album est
    remise en place a la fin.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier
        vraie_fonction (fonction) : la vraie obtenir_infos_album, sauvee
            pour etre restauree apres le test

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        remplacer_api(self, resultat)
        test_*(self) : un test par comportement verifie
    """

    def setUp(self):
        """
        Role : cree le dossier temporaire et sauvegarde la vraie fonction
        de recherche d'album.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name
        self.vraie_fonction = cli.obtenir_infos_album

    def tearDown(self):
        """
        Role : remet la vraie fonction de recherche d'album et supprime
        le dossier temporaire.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        cli.obtenir_infos_album = self.vraie_fonction
        self._tmp.cleanup()

    def remplacer_api(self, resultat):
        """
        Role : remplace la recherche d'album par une fausse fonction qui
        renvoie le resultat donne (ou leve l'erreur donnee).

        Arguments :
            self (TestOptionInfos) : instance de test
            resultat (dict, None ou ErreurApi) : ce que la fausse
                fonction doit renvoyer, ou lever si c'est une ErreurApi

        Valeur renvoyee :
            None
        """
        def fausse_recherche(artiste, album, suivi=None):
            """
            Role : fausse recherche d'album, sans Internet.

            Arguments :
                artiste (str) : artiste demande (ignore)
                album (str) : album demande (ignore)
                suivi (fonction ou None) : suivi de progression (ignore)

            Valeur renvoyee :
                dict ou None : le resultat prepare ; leve ErreurApi si
                    c'est ce qui a ete prevu
            """
            if isinstance(resultat, ErreurApi):
                raise resultat
            return resultat

        cli.obtenir_infos_album = fausse_recherche

    def test_infos_sans_fichier_refuse(self):
        """
        Role : -i sans -f est refuse avec un message d'erreur.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, erreur = lancer("-d", self.dossier, "-i")
        self.assertNotEqual(code, 0)
        self.assertIn("-i", erreur)

    def test_infos_album_affiche(self):
        """
        Role : avec -f et -i, les metadonnees du fichier puis l'album et
        ses paroles sont affiches, code de sortie 0.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"),
                                        "Premier", "Groupe Test", "Album Test")
        self.remplacer_api(INFOS_ALBUM)
        code, sortie, _ = lancer("-f", chemin, "-i")
        self.assertEqual(code, 0)
        self.assertIn("Titre   : Premier", sortie)
        self.assertIn("Album   : Album Test", sortie)
        self.assertIn("mes paroles", sortie)

    def test_sans_i_pas_d_appel_api(self):
        """
        Role : sans -i, l'API n'est jamais appelee (le mode -f reste
        utilisable hors connexion).

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"),
                                        "Premier", "Groupe Test", "Album Test")
        self.remplacer_api(ErreurApi("ne devrait pas etre appelee"))
        code, sortie, _ = lancer("-f", chemin)
        self.assertEqual(code, 0)
        self.assertNotIn("Recherche de l'album", sortie)

    def test_tags_absents(self):
        """
        Role : un fichier sans artiste ni album donne un message d'erreur
        clair, sans appeler l'API.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"))
        self.remplacer_api(ErreurApi("ne devrait pas etre appelee"))
        code, _, erreur = lancer("-f", chemin, "-i")
        self.assertEqual(code, 1)
        self.assertIn("absent des tags", erreur)

    def test_album_introuvable(self):
        """
        Role : un album introuvable donne un message d'erreur et le code 1.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"),
                                        "Premier", "Groupe Test", "Album Test")
        self.remplacer_api(None)
        code, _, erreur = lancer("-f", chemin, "-i")
        self.assertEqual(code, 1)
        self.assertIn("introuvable", erreur)

    def test_pas_de_connexion(self):
        """
        Role : une erreur reseau donne un message d'erreur propre (sans
        traceback) et le code 1.

        Arguments :
            self (TestOptionInfos) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"),
                                        "Premier", "Groupe Test", "Album Test")
        self.remplacer_api(ErreurApi("connexion impossible"))
        code, _, erreur = lancer("-f", chemin, "-i")
        self.assertEqual(code, 1)
        self.assertIn("connexion impossible", erreur)
        self.assertNotIn("Traceback", erreur)


if __name__ == "__main__":
    unittest.main()
