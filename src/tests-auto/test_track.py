"""
test_track.py

Nom : test_track.py
Role : tests automatiques de la classe Track (src/library/track.py) :
       valeurs par défaut, champs renseignés et égalité entre deux Track.
Auteur : SIMYA Meriem
Version : 1.0 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_track -v
            (depuis le dossier src/tests-auto)
"""

import unittest

import outils_audio  # noqa: F401  (prépare le chemin de recherche)
from library.track import Track


class TestTrack(unittest.TestCase):

    """Role : Regrouper les tests de Track."""

    def test_valeurs_par_defaut(self):
        """
        Role : vérifier que titre, artiste, album et durée ont une valeur par
        défaut quand on ne donne que le chemin et le format.

        Arguments :
            self (TestTrack) : instance de test

        Valeur renvoyee :
            None
        """
        track = Track(path="a.mp3", format="mp3")
        self.assertEqual(track.title, "")
        self.assertEqual(track.artist, "")
        self.assertEqual(track.album, "")
        self.assertEqual(track.duration, 0.0)

    def test_champs_renseignes(self):
        """
        Role : vérifier que tous les champs donnés à la création sont bien
        conservés.

        Arguments :
            self (TestTrack) : instance de test

        Valeur renvoyee :
            None
        """
        track = Track("a.flac", "flac", "Titre", "Artiste", "Album", 12.5)
        self.assertEqual(track.path, "a.flac")
        self.assertEqual(track.format, "flac")
        self.assertEqual(track.title, "Titre")
        self.assertEqual(track.artist, "Artiste")
        self.assertEqual(track.album, "Album")
        self.assertEqual(track.duration, 12.5)

    def test_egalite(self):
        """
        Role : vérifier que deux Track aux champs identiques sont égaux et que
        deux Track différents ne le sont pas.

        Arguments :
            self (TestTrack) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(Track("a.mp3", "mp3", "T"), Track("a.mp3", "mp3", "T"))
        self.assertNotEqual(Track("a.mp3", "mp3", "T"), Track("a.mp3", "mp3", "U"))


if __name__ == "__main__":
    unittest.main()
