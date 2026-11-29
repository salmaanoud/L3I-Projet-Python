"""
Module : Tests automatiques du lecteur audio

Rôle :
    Vérifier la lecture des fichiers MP3 et FLAC,
    la gestion des playlists et l'arrêt de la lecture.
"""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.lecteur_audio import LecteurAudio


class TestLecteurAudio(unittest.TestCase):

    def setUp(self):
        """Rôle : Initialiser le lecteur avec un mixer simulé."""
        self.patch_mixer = patch("library.lecteur_audio.pygame.mixer")
        self.mixer = self.patch_mixer.start()
        self.addCleanup(self.patch_mixer.stop)
        self.lecteur = LecteurAudio()

    def test_lire_mp3(self):
        """Rôle : Vérifier la lecture d'un fichier MP3."""
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            self.lecteur.lire_morceau("musique.mp3")

        self.mixer.music.load.assert_called_once_with("musique.mp3")
        self.mixer.music.play.assert_called_once()

    def test_lire_flac(self):
        """Rôle : Vérifier la lecture d'un fichier FLAC."""
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            self.lecteur.lire_morceau("musique.flac")

        self.mixer.music.load.assert_called_once_with("musique.flac")
        self.mixer.music.play.assert_called_once()

    def test_fichier_inexistant(self):
        """Rôle : Vérifier le refus d'un fichier inexistant."""
        with patch("library.lecteur_audio.os.path.isfile", return_value=False):
            with self.assertRaises(FileNotFoundError):
                self.lecteur.lire_morceau("inexistant.mp3")

        self.mixer.music.play.assert_not_called()

    def test_format_invalide(self):
        """Rôle : Vérifier le refus d'un format non pris en charge."""
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            with self.assertRaises(ValueError):
                self.lecteur.lire_morceau("document.txt")

        self.mixer.music.play.assert_not_called()

    def test_charger_playlist(self):
        """Rôle : Vérifier la récupération des morceaux d'une playlist."""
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
        """Rôle : Vérifier le démarrage de la lecture d'une playlist."""
        with patch.object(self.lecteur, "charger_playlist",
                          return_value=["musique1.mp3", "musique2.flac"]):
            with patch("library.lecteur_audio.os.path.isfile",
                       return_value=True):
                self.lecteur.lire_playlist("playlist.xspf")

        self.mixer.music.load.assert_called_once_with("musique1.mp3")
        self.mixer.music.play.assert_called_once()
        self.assertEqual(self.lecteur.morceaux, ["musique2.flac"])

    def test_morceau_suivant(self):
        """Rôle : Vérifier l'enchaînement automatique des morceaux."""
        self.lecteur.morceaux = ["musique2.flac"]
        self.mixer.music.get_busy.return_value = False

        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            resultat = self.lecteur.morceau_suivant()

        self.assertTrue(resultat)
        self.mixer.music.load.assert_called_once_with("musique2.flac")
        self.mixer.music.play.assert_called_once()
        self.assertEqual(self.lecteur.morceaux, [])

    def test_fin_playlist(self):
        """Rôle : Vérifier la fin de lecture d'une playlist."""
        self.mixer.music.get_busy.return_value = False
        self.lecteur.morceaux = []

        self.assertFalse(self.lecteur.morceau_suivant())

    def test_arreter(self):
        """Rôle : Vérifier l'arrêt de la lecture."""
        self.lecteur.morceaux = ["musique2.mp3"]

        self.lecteur.arreter()

        self.mixer.music.stop.assert_called_once()
        self.assertEqual(self.lecteur.morceaux, [])

    def test_est_en_lecture(self):
        """Rôle : Vérifier l'état de la lecture."""
        self.mixer.music.get_busy.return_value = True

        self.assertTrue(self.lecteur.est_en_lecture())

    def test_fermer(self):
        """Rôle : Vérifier la fermeture du lecteur audio."""
        self.lecteur.fermer()

        self.mixer.music.stop.assert_called_once()
        self.mixer.quit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
