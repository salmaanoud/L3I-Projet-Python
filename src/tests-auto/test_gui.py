"""
test_gui.py

Nom : test_gui.py
Role : tests automatiques de l'interface graphique (gui.py) : sélection
       des fichiers et dossiers, métadonnées, génération des playlists et
       gestion des pochettes. Les interactions externes sont simulées avec
       unittest.mock.
Auteur : ANOUD Salma
Version : 1.0 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_gui -v
            (depuis le dossier src/tests-auto)
"""

import unittest
import os
import sys
import tkinter as tk
from io import BytesIO
from unittest.mock import patch, Mock
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.gui import MusicGUI
from library.api_web import ErreurApi


class TestMusicGUI(unittest.TestCase):
    """Role : Regrouper les tests de MusicGUI."""

    def setUp(self):
        """
        Role : Preparer une fenetre masquee pour chaque test.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)
        self.chemin = os.path.abspath("musique_test.mp3")
        self.morceau = Mock(title="Musique test", artist="Artiste test",
                            album="Album test", duration=125)
        tampon = BytesIO()
        Image.new("RGB", (100, 100), "blue").save(tampon, format="PNG")
        self.donnees = tampon.getvalue()

    def tearDown(self):
        """
        Role : Detruire la fenetre apres chaque test.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.fenetre.destroy()

    def selectionner_morceau(self):
        """
        Role : Simuler la selection d'un morceau dans le tableau.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.application.tableau.insert("", "end", iid=self.chemin,
                                        text="musique_test.mp3")
        self.application.tableau.selection_set(self.chemin)

    def test_effacer_metadonnees(self):
        """
        Role : Verifier la reinitialisation des metadonnees.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.application.label_titre.config(text="Titre : Test")
        self.application.label_artiste.config(text="Artiste : Test")
        self.application.label_album.config(text="Album : Test")
        self.application.label_duree.config(text="Duree : 3:00")
        self.application.effacer_metadonnees()
        self.assertEqual(self.application.label_titre.cget("text"), "Titre :")
        self.assertEqual(self.application.label_artiste.cget("text"), "Artiste :")
        self.assertEqual(self.application.label_album.cget("text"), "Album :")
        self.assertEqual(self.application.label_duree.cget("text"), "Duree :")

    def test_choisir_dossier_annule(self):
        """
        Role : Verifier l'annulation du choix d'un dossier.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.gui.filedialog.askdirectory", return_value=""):
            self.application.choisir_dossier()
        self.assertEqual(len(self.application.tableau.get_children()), 0)

    def test_afficher_metadonnees(self):
        """
        Role : Verifier l'affichage des metadonnees.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.extract_metadata", return_value=self.morceau), \
             patch("gui.gui.extraire_pochette", return_value=None):
            self.application.afficher_metadonnees(None)
        self.assertEqual(self.application.label_titre.cget("text"), "Titre : Musique test")
        self.assertEqual(self.application.label_artiste.cget("text"), "Artiste : Artiste test")
        self.assertEqual(self.application.label_album.cget("text"), "Album : Album test")
        self.assertEqual(self.application.label_duree.cget("text"), "Duree : 2:05")

    def test_generer_playlist(self):
        """
        Role : Verifier la generation d'une playlist XSPF.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        dossier = os.path.abspath("test_music")
        sortie = os.path.abspath("playlist_test.xspf")
        self.application.dossier_courant = dossier
        with patch("gui.gui.filedialog.asksaveasfilename", return_value=sortie), \
             patch("gui.gui.generer_playlist_par_defaut", return_value=sortie) as generation, \
             patch("gui.gui.lire_playlist", return_value=[]), \
             patch("gui.gui.valider_playlist", return_value=(True, [])), \
             patch("gui.gui.messagebox.showinfo") as message:
            self.application.generer_playlist()
            generation.assert_called_once_with(dossier, sortie)
            message.assert_called_once()

    def test_choisir_morceau_annule(self):
        """
        Role : Verifier l'annulation du choix d'un morceau.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.gui.filedialog.askopenfilename", return_value=""):
            self.application.choisir_morceau()
        self.assertEqual(len(self.application.tableau.get_children()), 0)

    def test_choisir_morceau_valide(self):
        """
        Role : Verifier l'ajout du morceau choisi au tableau.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.chemin), \
             patch("gui.gui.extract_metadata", return_value=self.morceau), \
             patch("gui.gui.extraire_pochette", return_value=None):
            self.application.choisir_morceau()
        lignes = self.application.tableau.get_children()
        self.assertEqual(len(lignes), 1)
        self.assertEqual(self.application.tableau.item(lignes[0], "text"), "musique_test.mp3")

    def test_afficher_pochette_integree(self):
        """
        Role : Verifier l'affichage de la pochette du morceau.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.extract_metadata", return_value=self.morceau), \
             patch("gui.gui.extraire_pochette", return_value=self.donnees) as extraction:
            self.application.afficher_metadonnees(None)
            extraction.assert_called_once_with(self.chemin)
        self.assertEqual(self.application.donnees_pochette, self.donnees)
        self.assertIsNotNone(self.application.image_pochette)
        self.assertTrue(self.application.bouton_sauvegarder_pochette.instate(["!disabled"]))

    def test_effacer_pochette(self):
        """
        Role : Verifier la reinitialisation de la pochette.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.application.afficher_pochette(self.donnees)
        self.application.effacer_pochette()
        self.assertIsNone(self.application.donnees_pochette)
        self.assertIsNone(self.application.image_pochette)
        self.assertTrue(self.application.bouton_sauvegarder_pochette.instate(["disabled"]))

    def test_rechercher_pochette(self):
        """
        Role : Verifier la recherche et l'affichage sans sauvegarde.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.extract_metadata", return_value=self.morceau), \
             patch("gui.gui.chercher_pochette_web", return_value=self.donnees) as recherche, \
             patch("gui.gui.sauvegarder_pochette") as sauvegarde:
            self.application.rechercher_pochette()
            recherche.assert_called_once_with("Artiste test", "Album test")
            sauvegarde.assert_not_called()
        self.assertEqual(self.application.donnees_pochette, self.donnees)

    def test_pochette_introuvable(self):
        """
        Role : Verifier le cas d'une pochette introuvable.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.extract_metadata", return_value=self.morceau), \
             patch("gui.gui.chercher_pochette_web", return_value=None), \
             patch("gui.gui.messagebox.showinfo") as message:
            self.application.rechercher_pochette()
            message.assert_called_once()
        self.assertIsNone(self.application.donnees_pochette)

    def test_pochette_deja_affichee(self):
        """
        Role : Eviter une recherche si une pochette est affichee.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        self.application.afficher_pochette(self.donnees)
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.chercher_pochette_web") as recherche, \
             patch("gui.gui.messagebox.showinfo") as message:
            self.application.rechercher_pochette()
            recherche.assert_not_called()
            message.assert_called_once()

    def test_erreur_recherche_pochette(self):
        """
        Role : Verifier l'affichage d'une erreur de connexion.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.extract_metadata", return_value=self.morceau), \
             patch("gui.gui.chercher_pochette_web", side_effect=ErreurApi("Service indisponible", 503)), \
             patch("gui.gui.messagebox.showerror") as message:
            self.application.rechercher_pochette()
            message.assert_called_once()
        self.assertIsNone(self.application.donnees_pochette)

    def test_sauvegarde_pochette_acceptee(self):
        """
        Role : Verifier la sauvegarde apres confirmation.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        self.application.afficher_pochette(self.donnees)
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.os.path.exists", return_value=True), \
             patch("gui.gui.messagebox.askyesno", return_value=True) as confirmation, \
             patch("gui.gui.sauvegarder_pochette") as sauvegarde, \
             patch("gui.gui.messagebox.showinfo") as message:
            self.application.enregistrer_pochette()
            confirmation.assert_called_once()
            self.assertIn("Le fichier existant", confirmation.call_args.args[1])
            sauvegarde.assert_called_once_with(self.donnees, os.path.dirname(self.chemin))
            message.assert_called_once()

    def test_sauvegarde_pochette_refusee(self):
        """
        Role : Verifier qu'un refus empeche la sauvegarde.

        Arguments :
            self (TestMusicGUI) : instance de test

        Valeur renvoyee :
            None
        """
        self.selectionner_morceau()
        self.application.afficher_pochette(self.donnees)
        with patch("gui.gui.os.path.isfile", return_value=True), \
             patch("gui.gui.messagebox.askyesno", return_value=False) as confirmation, \
             patch("gui.gui.sauvegarder_pochette") as sauvegarde:
            self.application.enregistrer_pochette()
            confirmation.assert_called_once()
            sauvegarde.assert_not_called()


if __name__ == "__main__":
    unittest.main()