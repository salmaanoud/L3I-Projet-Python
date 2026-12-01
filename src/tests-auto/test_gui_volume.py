"""
test_gui_volume.py

Nom : test_gui_volume.py
Role : tests automatiques du curseur « Volume » de l'interface graphique
       (src/gui/gui.py : changer_volume et initialiser_lecteur). Le lecteur
       audio est simulé avec unittest.mock : aucun son n'est joué.
Auteur : SIMYA Meriem
Version : 1.0 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_gui_volume -v
            (depuis le dossier src/tests-auto ; nécessite un affichage)
"""

import os
import sys
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from gui.gui import MusicGUI


class TestVolumeGui(unittest.TestCase):
    """
    Role : regroupe les tests du curseur « Volume » de MusicGUI.

    Attributs d'instance :
        fenetre (tk.Tk) : fenêtre principale, masquée
        application (MusicGUI) : l'interface testée

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : crée la fenêtre masquée et l'interface.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)

    def tearDown(self):
        """
        Role : détruit la fenêtre.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.fenetre.destroy()

    def test_volume_maximum_au_depart(self):
        """
        Role : au démarrage, le curseur est à 100 % et le volume à 1.0.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(round(float(self.application.curseur_volume.get())), 100)
        self.assertEqual(self.application.volume, 1.0)
        self.assertEqual(self.application.label_volume.cget("text"), "100 %")

    def test_changer_volume_sans_lecteur(self):
        """
        Role : sans lecteur, le volume est mémorisé et affiché, sans erreur.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertIsNone(self.application.lecteur)
        self.application.changer_volume("50.0")
        self.assertEqual(self.application.volume, 0.5)
        self.assertEqual(self.application.label_volume.cget("text"), "50 %")

    def test_changer_volume_avec_lecteur(self):
        """
        Role : avec un lecteur, le nouveau volume lui est transmis.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.application.lecteur = MagicMock()
        self.application.changer_volume(30)
        self.application.lecteur.regler_volume.assert_called_once_with(0.3)

    def test_curseur_modifie_le_volume(self):
        """
        Role : déplacer le curseur appelle bien changer_volume.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.application.curseur_volume.set(20)
        self.assertEqual(self.application.volume, 0.2)
        self.assertEqual(self.application.label_volume.cget("text"), "20 %")

    def test_volume_applique_a_la_creation_du_lecteur(self):
        """
        Role : un volume réglé avant la première lecture est appliqué dès
        que le lecteur est créé.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        faux_lecteur = MagicMock()
        self.application.changer_volume(40)
        with patch("gui.gui.LecteurAudio", return_value=faux_lecteur):
            self.application.initialiser_lecteur()
        faux_lecteur.regler_volume.assert_called_once_with(0.4)

    def test_volume_par_defaut_non_applique_a_la_creation(self):
        """
        Role : au volume maximum (réglage par défaut), le lecteur créé n'est
        pas modifié.

        Arguments :
            self (TestVolumeGui) : instance de test

        Valeur renvoyee :
            None
        """
        faux_lecteur = MagicMock()
        with patch("gui.gui.LecteurAudio", return_value=faux_lecteur):
            self.application.initialiser_lecteur()
        faux_lecteur.regler_volume.assert_not_called()


if __name__ == "__main__":
    unittest.main()
