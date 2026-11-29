"""
Module : Tests automatiques des pochettes

Role :
    Verifier l'extraction, la recherche sur Internet
    et la sauvegarde des pochettes des fichiers
    musicaux MP3 et FLAC.
"""

import os
import sys
import unittest
import tempfile
import urllib.error
from io import BytesIO
from unittest.mock import patch, Mock
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.pochette import (
    extraire_pochette,
    chercher_pochette_web,
    sauvegarder_pochette
)

from library.api_web import ErreurApi


class TestPochette(unittest.TestCase):

    def setUp(self):
        """Role : Creer une image pour les tests."""
        image = Image.new("RGB", (100, 100), "blue")
        tampon = BytesIO()
        image.save(tampon, format="PNG")
        self.donnees = tampon.getvalue()

    def test_extraire_pochette_mp3(self):
        """Role : Verifier l'extraction d'une pochette MP3."""
        pochette = Mock()
        pochette.data = self.donnees

        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.MP3") as mp3:
                mp3.return_value.tags.getall.return_value = [pochette]

                resultat = extraire_pochette("musique.mp3")

        self.assertEqual(resultat, self.donnees)

    def test_mp3_sans_pochette(self):
        """Role : Verifier le cas d'un MP3 sans pochette."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.MP3") as mp3:
                mp3.return_value.tags.getall.return_value = []

                resultat = extraire_pochette("musique.mp3")

        self.assertIsNone(resultat)

    def test_mp3_sans_tags(self):
        """Role : Verifier le cas d'un MP3 sans metadonnees."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.MP3") as mp3:
                mp3.return_value.tags = None

                resultat = extraire_pochette("musique.mp3")

        self.assertIsNone(resultat)

    def test_extraire_pochette_flac(self):
        """Role : Verifier l'extraction d'une pochette FLAC."""
        pochette = Mock()
        pochette.data = self.donnees

        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.FLAC") as flac:
                flac.return_value.pictures = [pochette]

                resultat = extraire_pochette("musique.flac")

        self.assertEqual(resultat, self.donnees)

    def test_flac_sans_pochette(self):
        """Role : Verifier le cas d'un FLAC sans pochette."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with patch("library.pochette.FLAC") as flac:
                flac.return_value.pictures = []

                resultat = extraire_pochette("musique.flac")

        self.assertIsNone(resultat)

    def test_fichier_inexistant(self):
        """Role : Verifier le refus d'un fichier inexistant."""
        with patch("library.pochette.os.path.isfile", return_value=False):
            with self.assertRaises(FileNotFoundError):
                extraire_pochette("inexistant.mp3")

    def test_format_invalide(self):
        """Role : Verifier le refus d'un format non pris en charge."""
        with patch("library.pochette.os.path.isfile", return_value=True):
            with self.assertRaises(ValueError):
                extraire_pochette("document.txt")

    def test_sauvegarder_pochette(self):
        """Role : Verifier la sauvegarde d'une pochette en JPEG."""
        with tempfile.TemporaryDirectory() as dossier:
            chemin = sauvegarder_pochette(self.donnees, dossier)

            self.assertTrue(os.path.isfile(chemin))
            self.assertEqual(os.path.basename(chemin), "cover.jpg")

            with Image.open(chemin) as image:
                self.assertEqual(image.format, "JPEG")
                self.assertEqual(image.size, (100, 100))

    def test_chercher_pochette_web(self):
        """Role : Verifier le telechargement d'une pochette."""
        reponse = {"releases": [{"id": "album-test"}]}

        with patch("library.pochette.lire_json", return_value=reponse):
            with patch("library.pochette.urllib.request.urlopen") as ouvrir:
                ouvrir.return_value.__enter__.return_value.read.return_value = self.donnees

                resultat = chercher_pochette_web("Artiste", "Album")

                requete = ouvrir.call_args.args[0]

                self.assertEqual(
                    requete.full_url,
                    "https://coverartarchive.org/release/album-test/front"
                )

        self.assertEqual(resultat, self.donnees)

    def test_album_introuvable(self):
        """Role : Verifier le cas d'un album introuvable."""
        with patch("library.pochette.lire_json", return_value={"releases": []}):
            with patch("library.pochette.urllib.request.urlopen") as ouvrir:
                resultat = chercher_pochette_web("Artiste", "Album")

                ouvrir.assert_not_called()

        self.assertIsNone(resultat)

    def test_album_sans_pochette(self):
        """Role : Verifier le cas d'un album sans pochette en ligne."""
        reponse = {"releases": [{"id": "album-test"}]}

        erreur = urllib.error.HTTPError(
            "https://coverartarchive.org",
            404,
            "Not Found",
            None,
            None
        )

        with patch("library.pochette.lire_json", return_value=reponse):
            with patch("library.pochette.urllib.request.urlopen", side_effect=erreur):
                resultat = chercher_pochette_web("Artiste", "Album")

        self.assertIsNone(resultat)

    def test_metadonnees_manquantes(self):
        """Role : Verifier le cas de metadonnees manquantes."""
        with patch("library.pochette.lire_json") as lire:
            self.assertIsNone(chercher_pochette_web("", "Album"))
            self.assertIsNone(chercher_pochette_web("Artiste", ""))
            self.assertIsNone(chercher_pochette_web("", ""))

            lire.assert_not_called()

    def test_erreur_musicbrainz(self):
        """Role : Verifier la gestion d'une erreur MusicBrainz."""
        with patch(
            "library.pochette.lire_json",
            side_effect=ErreurApi("Service indisponible", 503)
        ):
            with self.assertRaises(ErreurApi):
                chercher_pochette_web("Artiste", "Album")

    def test_erreur_connexion_pochette(self):
        """Role : Verifier une erreur de connexion a Cover Art Archive."""
        reponse = {"releases": [{"id": "album-test"}]}

        with patch("library.pochette.lire_json", return_value=reponse):
            with patch(
                "library.pochette.urllib.request.urlopen",
                side_effect=urllib.error.URLError("Connexion impossible")
            ):
                with self.assertRaises(ErreurApi):
                    chercher_pochette_web("Artiste", "Album")

    def test_image_web_invalide(self):
        """Role : Verifier le refus d'une image invalide."""
        reponse = {"releases": [{"id": "album-test"}]}

        with patch("library.pochette.lire_json", return_value=reponse):
            with patch("library.pochette.urllib.request.urlopen") as ouvrir:
                ouvrir.return_value.__enter__.return_value.read.return_value = b"image invalide"

                with self.assertRaises(ErreurApi):
                    chercher_pochette_web("Artiste", "Album")


if __name__ == "__main__":
    unittest.main()