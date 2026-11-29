"""
test_editeur_tags.py

Nom : test_editeur_tags.py
Role : tests automatiques de la fenêtre de modification des tags
       (src/gui/editeur_tags.py) et du bouton « Modifier les tags » de
       l'interface graphique. Les boîtes de dialogue sont simulées avec
       unittest.mock.
Auteur : SIMYA Meriem
Version : 1.1 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_editeur_tags -v
            (depuis le dossier src/tests-auto ; nécessite un affichage)
"""

import os
import sys
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

import outils_audio

# Ajout du dossier src au chemin de recherche
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from gui.editeur_tags import EditeurTags
from gui.gui import MusicGUI
from library.metadata import extract_metadata


class TestEditeurTags(unittest.TestCase):
    """
    Role : regroupe les tests de la fenêtre EditeurTags.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        chemin (str) : chemin d'un MP3 de test
        fenetre (tk.Tk) : fenêtre principale masquée

    Prototypes des methodes :
        setUp(self)
        saisir(self, editeur, cle, valeur)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : cree un MP3 de test dans un dossier temporaire et une fenêtre Tk masquée ;
        leur nettoyage est enregistré avec addCleanup.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.chemin = outils_audio.creer_mp3(
            os.path.join(self._tmp.name, "a.mp3"), "Titre", "Artiste", "Album")
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.addCleanup(self.fenetre.destroy)

    def saisir(self, editeur, cle, valeur):
        """
        Role : remplace le contenu d'un champ de la fenêtre.

        Arguments :
            self (TestEditeurTags) : instance de test
            editeur (EditeurTags) : la fenêtre testée
            cle (str) : "title", "artist" ou "album"
            valeur (str) : texte à saisir

        Valeur renvoyee :
            None
        """
        editeur.champs[cle].delete(0, "end")
        editeur.champs[cle].insert(0, valeur)

    def test_champs_preremplis(self):
        """
        Role : verifie que les champs affichent les tags actuels du fichier.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        editeur = EditeurTags(self.fenetre, self.chemin)
        self.assertEqual(editeur.champs["title"].get(), "Titre")
        self.assertEqual(editeur.champs["artist"].get(), "Artiste")
        self.assertEqual(editeur.champs["album"].get(), "Album")
        editeur.destroy()

    def test_enregistrer_ecrit_dans_le_fichier(self):
        """
        Role : verifie que enregistrer écrit les tags modifiés, appelle la fonction de retour
        et ferme la fenêtre.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        recu = []
        editeur = EditeurTags(self.fenetre, self.chemin, recu.append)
        self.saisir(editeur, "title", "  Nouveau titre ")
        self.saisir(editeur, "album", "Nouvel album")
        editeur.enregistrer()
        track = extract_metadata(self.chemin)
        self.assertEqual(track.title, "Nouveau titre")
        self.assertEqual(track.artist, "Artiste")
        self.assertEqual(track.album, "Nouvel album")
        self.assertEqual(len(recu), 1)
        self.assertEqual(recu[0].title, "Nouveau titre")
        self.assertFalse(editeur.winfo_exists())

    def test_champ_vide_efface_le_tag(self):
        """
        Role : verifie qu'un champ laissé vide efface le tag.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        editeur = EditeurTags(self.fenetre, self.chemin)
        self.saisir(editeur, "artist", "")
        editeur.enregistrer()
        track = extract_metadata(self.chemin)
        self.assertEqual(track.artist, "")
        self.assertEqual(track.title, "Titre")

    def test_sans_modification_le_fichier_n_est_pas_touche(self):
        """
        Role : verifie que le fichier n'est pas réécrit si rien n'a changé.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        with open(self.chemin, "rb") as fichier:
            avant = fichier.read()
        recu = []
        editeur = EditeurTags(self.fenetre, self.chemin, recu.append)
        editeur.enregistrer()
        with open(self.chemin, "rb") as fichier:
            apres = fichier.read()
        self.assertEqual(avant, apres)
        self.assertEqual(recu, [])
        self.assertFalse(editeur.winfo_exists())

    def test_annuler_ne_modifie_rien(self):
        """
        Role : verifie que le bouton Annuler ferme la fenêtre sans modifier le fichier.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        editeur = EditeurTags(self.fenetre, self.chemin)
        self.saisir(editeur, "title", "Autre")
        editeur.bouton_annuler.invoke()
        self.assertEqual(extract_metadata(self.chemin).title, "Titre")
        self.assertFalse(editeur.winfo_exists())

    def test_erreur_d_ecriture_garde_la_fenetre_ouverte(self):
        """
        Role : verifie qu'une erreur d'écriture affiche un message et garde la fenêtre ouverte.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        editeur = EditeurTags(self.fenetre, self.chemin)
        self.saisir(editeur, "title", "Autre")
        with patch("gui.editeur_tags.write_metadata",
                   side_effect=ValueError("Impossible d'enregistrer")), \
                patch("gui.editeur_tags.messagebox.showerror") as erreur:
            editeur.enregistrer()
        erreur.assert_called_once()
        self.assertTrue(editeur.winfo_exists())
        self.assertIsNone(editeur.track)
        editeur.destroy()

    def test_fichier_illisible_leve_valueerror(self):
        """
        Role : verifie que ValueError est levée pour un fichier illisible.

        Arguments :
            self (TestEditeurTags) : instance de test

        Valeur renvoyee :
            None
        """
        faux = os.path.join(self._tmp.name, "faux.mp3")
        with open(faux, "wb") as fichier:
            fichier.write(b"pas un mp3")
        with self.assertRaises(ValueError):
            EditeurTags(self.fenetre, faux)


class TestModificationDansLeGui(unittest.TestCase):
    """
    Role : regroupe les tests du bouton « Modifier les tags » de MusicGUI.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        chemin (str) : chemin d'un MP3 de test
        fenetre (tk.Tk) : fenêtre principale masquée
        application (MusicGUI) : interface testée

    Prototypes des methodes :
        setUp(self)
        charger_morceau(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : cree un MP3 de test, une fenêtre Tk masquée et une interface MusicGUI ;
        leur nettoyage est enregistré avec addCleanup.

        Arguments :
            self (TestModificationDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.chemin = outils_audio.creer_mp3(
            os.path.join(self._tmp.name, "a.mp3"), "Titre", "Artiste", "Album")
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)
        self.addCleanup(self.fenetre.destroy)

    def charger_morceau(self):
        """
        Role : affiche le MP3 de test dans le tableau (sélection simulée du fichier).

        Arguments :
            self (TestModificationDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.chemin):
            self.application.choisir_morceau()

    def test_sans_selection_avertit(self):
        """
        Role : verifie qu'un avertissement s'affiche quand aucun morceau n'est sélectionné.

        Arguments :
            self (TestModificationDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.gui.messagebox.showwarning") as avertissement:
            self.application.modifier_tags_selectionne()
        avertissement.assert_called_once()

    def test_ouvre_la_fenetre_pour_le_morceau_selectionne(self):
        """
        Role : verifie que la fenêtre s'ouvre pour le morceau sélectionné.

y        Arguments :
            self (TestModificationDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.charger_morceau()
        with patch("gui.gui.EditeurTags") as editeur:
            self.application.modifier_tags_selectionne()
        editeur.assert_called_once()
        self.assertEqual(editeur.call_args[0][1], self.chemin)

    def test_tableau_et_infos_mis_a_jour_apres_enregistrement(self):
        """
        Role : verifie que le tableau et la zone d'informations sont mis à jour.

        Arguments :
            self (TestModificationDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.charger_morceau()
        from library.metadata import write_metadata
        track = write_metadata(self.chemin, title="Nouveau", artist="Autre")
        self.application.apres_modification_tags(track)
        valeurs = self.application.tableau.item(self.chemin, "values")
        self.assertEqual(valeurs[1], "Nouveau")
        self.assertEqual(valeurs[2], "Autre")
        self.assertEqual(valeurs[3], "Album")
        self.assertIn("Nouveau", self.application.label_titre.cget("text"))

    def test_fichier_illisible_affiche_une_erreur(self):
        """
        Role : verifie qu'un fichier illisible affiche un message d'erreur.

        Arguments :
            self (TestModificationDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.charger_morceau()
        with open(self.chemin, "wb") as fichier:
            fichier.write(b"corrompu")
        with patch("gui.gui.messagebox.showerror") as erreur:
            self.application.modifier_tags_selectionne()
        erreur.assert_called_once()


if __name__ == "__main__":
    unittest.main()
