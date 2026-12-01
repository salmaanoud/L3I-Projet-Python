"""
test_lecteur_audio.py

Nom : test_lecteur_audio.py
Role : tests automatiques du lecteur audio (src/library/lecteur_audio.py) :
       lecture des fichiers MP3 et FLAC, gestion des playlists et arrêt de la
       lecture, avec un mixer pygame simulé.
Auteur : ANOUD Salma
Version : 1.0 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_lecteur_audio -v
            (depuis le dossier src/tests-auto)
"""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.lecteur_audio import LecteurAudio


# noinspection unresolved-references
class TestLecteurAudio(unittest.TestCase):

    """Role : Regrouper les tests de LecteurAudio."""

    def setUp(self):
        """
        Role : Initialiser le lecteur avec un mixer simule.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        self.patch_mixer = patch("library.lecteur_audio.pygame.mixer")
        self.mixer = self.patch_mixer.start()
        self.addCleanup(self.patch_mixer.stop)
        self.lecteur = LecteurAudio()

    def test_lire_mp3(self):
        """
        Role : Verifier la lecture d'un fichier MP3.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            self.lecteur.lire_morceau("musique.mp3")

        self.mixer.music.load.assert_called_once_with("musique.mp3")
        self.mixer.music.play.assert_called_once()

    def test_lire_flac(self):
        """
        Role : Verifier la lecture d'un fichier FLAC.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            self.lecteur.lire_morceau("musique.flac")

        self.mixer.music.load.assert_called_once_with("musique.flac")
        self.mixer.music.play.assert_called_once()

    def test_fichier_inexistant(self):
        """
        Role : Verifier le refus d'un fichier inexistant.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("library.lecteur_audio.os.path.isfile", return_value=False):
            with self.assertRaises(FileNotFoundError):
                self.lecteur.lire_morceau("inexistant.mp3")

        self.mixer.music.play.assert_not_called()

    def test_format_invalide(self):
        """
        Role : Verifier le refus d'un format non pris en charge.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            with self.assertRaises(ValueError):
                self.lecteur.lire_morceau("document.txt")

        self.mixer.music.play.assert_not_called()

    def test_charger_playlist(self):
        """
        Role : Verifier la recuperation des morceaux d'une playlist.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        pistes = [
            {"location": "musique1.mp3"},
            {"location": "musique2.flac"}
        ]

        with patch("library.lecteur_audio.valider_playlist",
                   return_value=(True, [])):
            with patch("library.lecteur_audio.lire_playlist",
                       return_value=pistes):
                morceaux = self.lecteur.charger_playlist("playlist.xspf")

        self.assertEqual(morceaux, ["musique1.mp3", "musique2.flac"])

    def test_lire_playlist(self):
        """
        Role : Verifier le demarrage de la lecture d'une playlist.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        with patch.object(self.lecteur, "charger_playlist",
                          return_value=["musique1.mp3", "musique2.flac"]):
            with patch("library.lecteur_audio.os.path.isfile",
                       return_value=True):
                self.lecteur.lire_playlist("playlist.xspf")

        self.mixer.music.load.assert_called_once_with("musique1.mp3")
        self.mixer.music.play.assert_called_once()
        self.assertEqual(self.lecteur.morceaux, ["musique2.flac"])

    def test_morceau_suivant(self):
        """
        Role : Verifier l'enchainement automatique des morceaux.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        self.lecteur.morceaux = ["musique2.flac"]
        self.mixer.music.get_busy.return_value = False

        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            resultat = self.lecteur.morceau_suivant()

        self.assertTrue(resultat)
        self.mixer.music.load.assert_called_once_with("musique2.flac")
        self.mixer.music.play.assert_called_once()
        self.assertEqual(self.lecteur.morceaux, [])

    def test_fin_playlist(self):
        """
        Role : Verifier la fin de lecture d'une playlist.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        self.mixer.music.get_busy.return_value = False
        self.lecteur.morceaux = []

        self.assertFalse(self.lecteur.morceau_suivant())

    def test_arreter(self):
        """
        Role : Verifier l'arret de la lecture.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        self.lecteur.morceaux = ["musique2.mp3"]

        self.lecteur.arreter()

        self.mixer.music.stop.assert_called_once()
        self.assertEqual(self.lecteur.morceaux, [])

    def test_est_en_lecture(self):
        """
        Role : Verifier l'etat de la lecture.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        self.mixer.music.get_busy.return_value = True

        self.assertTrue(self.lecteur.est_en_lecture())

    def test_fermer(self):
        """
        Role : Verifier la fermeture du lecteur audio.

        Arguments :
            self (TestLecteurAudio) : instance de test

        Valeur renvoyee :
            None
        """
        self.lecteur.fermer()

        self.mixer.music.stop.assert_called_once()
        self.mixer.quit.assert_called_once()


if __name__ == "__main__":
    unittest.main()