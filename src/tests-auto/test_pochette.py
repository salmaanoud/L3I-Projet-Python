"""
Module : Tests automatiques des pochettes

Rôle :
    Vérifier l'extraction et la sauvegarde des pochettes
    des fichiers musicaux MP3 et FLAC.
"""

import os
import sys
import unittest
import tempfile
from io import BytesIO
from unittest.mock import patch, Mock
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.pochette import extraire_pochette, sauvegarder_pochette


class TestPochette(unittest.TestCase):

    def setUp(self):
        """Rôle : Créer une image pour les tests."""
        image = Image.new("RGB", (100, 100), "blue")
        tampon = BytesIO()
        image.save(tampon, format="PNG")
        self.donnees = tampon.getvalue()

    def test_extraire_pochette_mp3(self):
        """Rôle : Vérifier l'extraction d'une pochette MP3."""
        pochette = Mock()
        pochette.data = self.donnees

        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.MP3") as mp3:
                mp3.return_value.tags.getall.return_value = [pochette]

                resultat = extraire_pochette("musique.mp3")

        self.assertEqual(resultat, self.donnees)

    def test_mp3_sans_pochette(self):
        """Rôle : Vérifier le cas d'un MP3 sans pochette."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.MP3") as mp3:
                mp3.return_value.tags.getall.return_value = []

                resultat = extraire_pochette("musique.mp3")

        self.assertIsNone(resultat)

    def test_mp3_sans_tags(self):
        """Rôle : Vérifier le cas d'un MP3 sans métadonnées."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.MP3") as mp3:
                mp3.return_value.tags = None

                resultat = extraire_pochette("musique.mp3")

        self.assertIsNone(resultat)

    def test_extraire_pochette_flac(self):
        """Rôle : Vérifier l'extraction d'une pochette FLAC."""
        pochette = Mock()
        pochette.data = self.donnees

        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.FLAC") as flac:
                flac.return_value.pictures = [pochette]

                resultat = extraire_pochette("musique.flac")

        self.assertEqual(resultat, self.donnees)

    def test_flac_sans_pochette(self):
        """Rôle : Vérifier le cas d'un FLAC sans pochette."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.FLAC") as flac:
                flac.return_value.pictures = []

                resultat = extraire_pochette("musique.flac")

        self.assertIsNone(resultat)

    def test_fichier_inexistant(self):
        """Rôle : Vérifier le refus d'un fichier inexistant."""
        with patch("library.pochette.os.path.isfile", return_value=False):
            with self.assertRaises(FileNotFoundError):
                extraire_pochette("inexistant.mp3")

    def test_format_invalide(self):
        """Rôle : Vérifier le refus d'un format non pris en charge."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with self.assertRaises(ValueError):
                extraire_pochette("document.txt")

    def test_sauvegarder_pochette(self):
        """Rôle : Vérifier la sauvegarde d'une pochette en JPEG."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin = sauvegarder_pochette(self.donnees, dossier)

            self.assertTrue(os.path.isfile(chemin))
            self.assertEqual(os.path.basename(chemin), "cover.jpg")

            with Image.open(chemin) as image:
                self.assertEqual(image.format, "JPEG")
                self.assertEqual(image.size, (100, 100))


if __name__ == "__main__":
    unittest.main()
