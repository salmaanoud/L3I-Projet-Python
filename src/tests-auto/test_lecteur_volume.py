"""
test_lecteur_volume.py

Nom : test_lecteur_volume.py
Role : tests automatiques du réglage du volume de LecteurAudio
       (src/library/lecteur_audio.py : regler_volume et volume). Le module
       pygame est simulé avec unittest.mock : aucun son n'est joué.
Auteur : SIMYA Meriem
Version : 1.0 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_lecteur_volume -v
            (depuis le dossier src/tests-auto)
"""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from library.lecteur_audio import LecteurAudio


class TestVolumeLecteur(unittest.TestCase):
    """
    Role : regroupe les tests de regler_volume et de volume.

    Attributs d'instance :
        patcher (mock._patch) : remplace pygame dans lecteur_audio
        pygame (MagicMock) : le faux pygame
        lecteur (LecteurAudio) : le lecteur testé

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : remplace pygame par un faux module et crée le lecteur.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        self.patcher = patch("library.lecteur_audio.pygame")
        self.pygame = self.patcher.start()
        self.lecteur = LecteurAudio()

    def tearDown(self):
        """
        Role : remet le vrai module pygame.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        self.patcher.stop()

    def test_regler_volume_transmet_la_valeur(self):
        """
        Role : une valeur valide est transmise telle quelle à pygame et
        renvoyée.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        appliquee = self.lecteur.regler_volume(0.4)
        self.pygame.mixer.music.set_volume.assert_called_once_with(0.4)
        self.assertEqual(appliquee, 0.4)

    def test_volume_maximum_et_silence(self):
        """
        Role : les deux bornes 0.0 et 1.0 sont acceptées.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(self.lecteur.regler_volume(0.0), 0.0)
        self.assertEqual(self.lecteur.regler_volume(1.0), 1.0)

    def test_valeur_trop_grande_ramenee_a_un(self):
        """
        Role : un volume supérieur à 1.0 est ramené à 1.0.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(self.lecteur.regler_volume(3), 1.0)
        self.pygame.mixer.music.set_volume.assert_called_once_with(1.0)

    def test_valeur_negative_ramenee_a_zero(self):
        """
        Role : un volume négatif est ramené à 0.0.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(self.lecteur.regler_volume(-0.5), 0.0)
        self.pygame.mixer.music.set_volume.assert_called_once_with(0.0)

    def test_volume_lit_la_valeur_de_pygame(self):
        """
        Role : volume() renvoie le volume actuel de pygame.

        Arguments :
            self (TestVolumeLecteur) : instance de test

        Valeur renvoyee :
            None
        """
        self.pygame.mixer.music.get_volume.return_value = 0.7
        self.assertEqual(self.lecteur.volume(), 0.7)


if __name__ == "__main__":
    unittest.main()
