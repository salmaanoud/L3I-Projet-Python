"""
Module : Tests automatiques de la playlist par défaut dans la GUI

Rôle :
    Vérifier que le bouton « Générer la playlist par défaut » de
    l'interface graphique (gui.py) fait ce que demande le sujet : la
    playlist contient tous les MP3 et FLAC du dossier actuellement
    exploré (sous-dossiers compris), sans redemander de dossier.

    Les tests travaillent avec de vrais fichiers dans un dossier
    temporaire. Seules les fenêtres de dialogue sont simulées avec
    unittest.mock.

Auteur : LAIFAOUI Ines
Version : 1.0 - 29/11/2026
Licence : usage pédagogique (L3)
Compilation : aucune (Python interprété)
Exécution : python3 -m unittest test_gui_playlist -v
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
from library.playlist_xspf import lire_playlist, valider_playlist


class TestPlaylistParDefautGUI(unittest.TestCase):
    """
    Rôle :
        Regrouper les tests de la playlist par défaut dans la GUI et de
        la mémorisation du dossier exploré. Chaque test utilise une
        fenêtre Tkinter masquée et un dossier temporaire contenant un
        album de test.

    Attributs :
        fenetre (tk.Tk) : fenêtre principale masquée.
        application (MusicGUI) : l'interface graphique testée.
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test.
        dossier (str) : dossier de musique de test (2 morceaux dont un
            dans un sous-dossier, plus un faux MP3 et un fichier texte).
        sortie (str) : chemin du fichier .xspf à créer.

    Prototypes des méthodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Rôle :
            Créer la fenêtre masquée, l'interface, et un dossier de
            musique de test avec un MP3, un FLAC dans un sous-dossier,
            un faux MP3 et un fichier texte.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)

        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = os.path.join(self._tmp.name, "musique")
        os.makedirs(os.path.join(self.dossier, "album"))
        outils_audio.creer_mp3(os.path.join(self.dossier, "a.mp3"),
                               "Titre A", "Artiste", "Album")
        outils_audio.creer_flac(os.path.join(self.dossier, "album", "b.flac"),
                                "Titre B", "Artiste", "Album")
        with open(os.path.join(self.dossier, "faux.mp3"), "w") as fichier:
            fichier.write("pas de la musique")
        with open(os.path.join(self.dossier, "notes.txt"), "w") as fichier:
            fichier.write("bonjour")
        self.sortie = os.path.join(self._tmp.name, "default_playlist.xspf")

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

    def test_sans_dossier_explore(self):
        """
        Rôle :
            Vérifier qu'un avertissement est affiché quand aucun dossier
            n'a été exploré, sans demander d'emplacement ni créer de
            fichier.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.messagebox.showwarning") as mock_message, \
             patch("gui.gui.filedialog.asksaveasfilename") as mock_sortie:
            self.application.generer_playlist()

        mock_message.assert_called_once()
        mock_sortie.assert_not_called()
        self.assertFalse(os.path.exists(self.sortie))

    def test_utilise_le_dossier_explore(self):
        """
        Rôle :
            Vérifier que la playlist contient les morceaux du dossier
            exploré (sous-dossiers compris, faux MP3 exclu), sans
            redemander de dossier, et que le message indique le nombre
            de pistes et la validité du fichier.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.filedialog.askdirectory",
                   return_value=self.dossier):
            self.application.choisir_dossier()

        with patch("gui.gui.filedialog.askdirectory") as mock_dossier, \
             patch("gui.gui.filedialog.asksaveasfilename",
                   return_value=self.sortie), \
             patch("gui.gui.messagebox.showinfo") as mock_message:
            self.application.generer_playlist()

        # aucun nouveau dossier n'a été demandé
        mock_dossier.assert_not_called()

        # le fichier existe, est valide et contient les 2 vrais morceaux
        self.assertTrue(os.path.isfile(self.sortie))
        self.assertEqual(valider_playlist(self.sortie), (True, []))
        titres = sorted(piste["title"] for piste in lire_playlist(self.sortie))
        self.assertEqual(titres, ["Titre A", "Titre B"])

        # le message donne le nombre de pistes et la validité
        mock_message.assert_called_once()
        texte = mock_message.call_args[0][1]
        self.assertIn("2 piste(s)", texte)
        self.assertIn("valide", texte)

    def test_annulation_du_choix_du_fichier(self):
        """
        Rôle :
            Vérifier qu'annuler le choix de l'emplacement ne crée aucun
            fichier et n'affiche aucun message.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.application.dossier_courant = self.dossier

        with patch("gui.gui.filedialog.asksaveasfilename", return_value=""), \
             patch("gui.gui.messagebox.showinfo") as mock_info, \
             patch("gui.gui.messagebox.showerror") as mock_erreur:
            self.application.generer_playlist()

        mock_info.assert_not_called()
        mock_erreur.assert_not_called()
        self.assertFalse(os.path.exists(self.sortie))

    def test_emplacement_impossible(self):
        """
        Rôle :
            Vérifier qu'un emplacement d'enregistrement impossible (dossier
            qui n'existe pas) affiche un message d'erreur.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.application.dossier_courant = self.dossier
        impossible = os.path.join(self._tmp.name, "absent", "p.xspf")

        with patch("gui.gui.filedialog.asksaveasfilename",
                   return_value=impossible), \
             patch("gui.gui.messagebox.showerror") as mock_erreur:
            self.application.generer_playlist()

        mock_erreur.assert_called_once()

    def test_dossier_memorise_puis_oublie(self):
        """
        Rôle :
            Vérifier que choisir un dossier mémorise ce dossier, et que
            choisir ensuite un seul morceau l'oublie (le tableau ne
            montre plus ce dossier).

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.assertIsNone(self.application.dossier_courant)

        with patch("gui.gui.filedialog.askdirectory",
                   return_value=self.dossier):
            self.application.choisir_dossier()
        self.assertEqual(self.application.dossier_courant, self.dossier)

        morceau = os.path.join(self.dossier, "a.mp3")
        with patch("gui.gui.filedialog.askopenfilename",
                   return_value=morceau):
            self.application.choisir_morceau()
        self.assertIsNone(self.application.dossier_courant)

    def test_format_sans_point_en_majuscules(self):
        """
        Rôle :
            Vérifier que la colonne Format affiche « MP3 » et « FLAC »
            (sans point, en majuscules), comme le mode console.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.filedialog.askdirectory",
                   return_value=self.dossier):
            self.application.choisir_dossier()

        mp3 = os.path.join(self.dossier, "a.mp3")
        flac = os.path.join(self.dossier, "album", "b.flac")
        self.assertEqual(self.application.tableau.item(mp3, "values")[0], "MP3")
        self.assertEqual(self.application.tableau.item(flac, "values")[0], "FLAC")


if __name__ == "__main__":
    unittest.main()
