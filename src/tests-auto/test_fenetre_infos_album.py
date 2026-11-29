"""
Module : Tests automatiques de la fenêtre des informations d'un album

Rôle :
    Vérifier le bouton « Infos de l'album » de l'interface graphique
    (gui.py) et la fenêtre qui affiche l'album et les paroles
    (fenetre_infos_album.py).

    Aucun test n'utilise Internet : la recherche d'album et les
    fenêtres de message sont simulées à l'aide de unittest.mock.

Auteur : LAIFAOUI Ines
Version : 1.0 - 29/11/2026
Licence : usage pédagogique (L3)
Compilation : aucune (Python interprété)
Exécution : python3 -m unittest test_fenetre_infos_album -v
            (depuis le dossier src/tests-auto)
"""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch
import tkinter as tk

# Ajout du dossier src au chemin de recherche
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import outils_audio
from gui.gui import MusicGUI
from gui.fenetre_infos_album import FenetreInfosAlbum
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


class TestInfosAlbumGUI(unittest.TestCase):
    """
    Rôle :
        Regrouper les tests du bouton « Infos de l'album » et de la
        fenêtre d'affichage. Chaque test utilise une fenêtre Tkinter
        masquée et un dossier temporaire.

    Attributs :
        fenetre (tk.Tk) : fenêtre principale masquée.
        application (MusicGUI) : l'interface graphique testée.
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test.
        dossier (str) : chemin de ce dossier temporaire.

    Prototypes des méthodes :
        setUp(self)
        tearDown(self)
        selectionner(self, chemin)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Rôle :
            Créer la fenêtre masquée, l'interface et le dossier
            temporaire utilisés par le test.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name

    def tearDown(self):
        """
        Rôle :
            Détruire la fenêtre et supprimer le dossier temporaire.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.fenetre.destroy()
        self._tmp.cleanup()

    def selectionner(self, chemin):
        """
        Rôle :
            Ajouter un fichier dans le tableau et le sélectionner,
            comme le ferait l'utilisateur.

        Arguments :
            chemin (str) : chemin du fichier à sélectionner.

        Valeur renvoyée :
            Aucune.
        """
        self.application.tableau.insert(
            "",
            "end",
            iid=chemin,
            text=os.path.basename(chemin)
        )
        self.application.tableau.selection_set(chemin)

    def test_aucun_morceau_selectionne(self):
        """
        Rôle :
            Vérifier qu'un avertissement est affiché quand aucun morceau
            n'est sélectionné, et qu'aucune fenêtre d'album n'est créée.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.messagebox.showwarning") as mock_message, \
             patch("gui.gui.FenetreInfosAlbum") as mock_fenetre:
            self.application.afficher_infos_album()

        mock_message.assert_called_once()
        mock_fenetre.assert_not_called()

    def test_tags_manquants(self):
        """
        Rôle :
            Vérifier qu'un morceau sans artiste ni album donne un
            avertissement, sans lancer de recherche.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"))
        self.selectionner(chemin)

        with patch("gui.gui.messagebox.showwarning") as mock_message, \
             patch("gui.gui.FenetreInfosAlbum") as mock_fenetre:
            self.application.afficher_infos_album()

        mock_message.assert_called_once()
        mock_fenetre.assert_not_called()

    def test_morceau_valide_lance_la_recherche(self):
        """
        Rôle :
            Vérifier qu'un morceau avec artiste et album ouvre la
            fenêtre d'album avec les bonnes valeurs, puis lance la
            recherche.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        chemin = outils_audio.creer_mp3(
            os.path.join(self.dossier, "a.mp3"),
            "Premier", "Groupe Test", "Album Test"
        )
        self.selectionner(chemin)

        with patch("gui.gui.FenetreInfosAlbum") as mock_fenetre:
            self.application.afficher_infos_album()

        mock_fenetre.assert_called_once_with(
            self.fenetre, "Groupe Test", "Album Test"
        )
        mock_fenetre.return_value.lancer_recherche.assert_called_once()

    def test_resultat_affiche(self):
        """
        Rôle :
            Vérifier que le résultat de la recherche (album, pistes et
            paroles) est affiché dans la zone de texte.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        fenetre_album = FenetreInfosAlbum(self.fenetre, "Groupe Test", "Album Test")

        with patch("gui.fenetre_infos_album.obtenir_infos_album",
                   return_value=INFOS_ALBUM):
            fenetre_album.lancer_recherche()

        texte = fenetre_album.zone_texte.get("1.0", "end")
        self.assertIn("Album Test", texte)
        self.assertIn("01. Premier (03:35)", texte)
        self.assertIn("mes paroles", texte)
        fenetre_album.fenetre.destroy()

    def test_erreur_reseau(self):
        """
        Rôle :
            Vérifier qu'une erreur de connexion affiche un message
            d'erreur et ferme la fenêtre d'album.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        fenetre_album = FenetreInfosAlbum(self.fenetre, "Groupe Test", "Album Test")

        with patch("gui.fenetre_infos_album.obtenir_infos_album",
                   side_effect=ErreurApi("connexion impossible")), \
             patch("gui.fenetre_infos_album.messagebox.showerror") as mock_message:
            fenetre_album.lancer_recherche()

        mock_message.assert_called_once_with("Erreur", "connexion impossible")

    def test_album_introuvable(self):
        """
        Rôle :
            Vérifier qu'un album introuvable affiche un avertissement.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        fenetre_album = FenetreInfosAlbum(self.fenetre, "Groupe Test", "Album Test")

        with patch("gui.fenetre_infos_album.obtenir_infos_album",
                   return_value=None), \
             patch("gui.fenetre_infos_album.messagebox.showwarning") as mock_message:
            fenetre_album.lancer_recherche()

        mock_message.assert_called_once()


if __name__ == "__main__":
    unittest.main()
