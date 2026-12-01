"""
test_gui_ouvrir_playlist.py

Nom : test_gui_ouvrir_playlist.py
Role : Vérifier que le bouton « Ouvrir une playlist » de l'interface
       graphique (gui.py) rouvre une playlist XSPF enregistrée : ses pistes
       s'affichent dans le tableau avec leurs métadonnées, y compris quand
       le chemin contient des espaces et des accents (URI encodées), et les
       cas d'erreur (annulation, fichier invalide, playlist vide, fichiers
       déplacés) sont signalés sans planter.
       Les tests travaillent avec de vrais fichiers dans un dossier
       temporaire. Seules les fenêtres de dialogue sont simulées avec
       unittest.mock.
Auteur : LAIFAOUI Ines
Version : 1.0 - 30/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_gui_ouvrir_playlist -v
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
from library.playlist_xspf import creer_playlist, piste_depuis_fichier


class TestOuvrirPlaylistGUI(unittest.TestCase):
    """
    Rôle :
        Regrouper les tests de la méthode ouvrir_playlist de la GUI.
        Chaque test utilise une fenêtre Tkinter masquée et un dossier
        temporaire contenant deux morceaux (le dossier a un espace et un
        accent dans son nom).

    Attributs :
        fenetre (tk.Tk) : fenêtre principale masquée.
        application (MusicGUI) : l'interface graphique testée.
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test.
        dossier (str) : dossier de musique de test.
        morceau_a (str) : chemin du MP3 de test.
        morceau_b (str) : chemin du FLAC de test.

    Prototypes des méthodes :
        setUp(self)
        tearDown(self)
        ecrire_playlist(self, chemins) -> str
        lignes_du_tableau(self) -> list[str]
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Rôle :
            Créer la fenêtre masquée, l'interface et deux morceaux de
            test dans un dossier dont le nom contient un espace et un
            accent.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)

        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = os.path.join(self._tmp.name, "ma musique é")
        os.makedirs(self.dossier)
        self.morceau_a = os.path.join(self.dossier, "a.mp3")
        self.morceau_b = os.path.join(self.dossier, "b.flac")
        outils_audio.creer_mp3(self.morceau_a, "Titre A", "Artiste A", "Album A")
        outils_audio.creer_flac(self.morceau_b, "Titre B", "Artiste B", "Album B")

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

    def ecrire_playlist(self, chemins):
        """
        Rôle :
            Écrire un fichier .xspf contenant les chemins donnés.

        Arguments :
            chemins (list[str]) : chemins des fichiers audio à mettre
                dans la playlist.

        Valeur renvoyée :
            str : chemin du fichier .xspf créé.
        """
        sortie = os.path.join(self._tmp.name, "ma playlist.xspf")
        creer_playlist([piste_depuis_fichier(chemin) for chemin in chemins], sortie)
        return sortie

    def lignes_du_tableau(self):
        """
        Rôle :
            Lister les identifiants des lignes affichées dans le tableau.

        Arguments :
            Aucun.

        Valeur renvoyée :
            list[str] : chemins des fichiers affichés, dans l'ordre.
        """
        return list(self.application.tableau.get_children())

    def test_pistes_affichees_avec_metadonnees(self):
        """
        Rôle :
            Vérifier que les deux pistes de la playlist apparaissent
            dans l'ordre, avec format, titre, artiste et album, malgré
            l'espace et l'accent du dossier.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        playlist = self.ecrire_playlist([self.morceau_b, self.morceau_a])
        with patch("gui.gui.filedialog.askopenfilename", return_value=playlist), \
             patch("gui.gui.messagebox") as mock_message:
            self.application.ouvrir_playlist()

        self.assertEqual(self.lignes_du_tableau(),
                         [os.path.normpath(self.morceau_b),
                          os.path.normpath(self.morceau_a)])
        valeurs = self.application.tableau.item(
            os.path.normpath(self.morceau_b), "values")
        self.assertEqual(tuple(valeurs[:4]), ("FLAC", "Titre B", "Artiste B", "Album B"))
        valeurs = self.application.tableau.item(
            os.path.normpath(self.morceau_a), "values")
        self.assertEqual(tuple(valeurs[:4]), ("MP3", "Titre A", "Artiste A", "Album A"))
        mock_message.showwarning.assert_not_called()
        mock_message.showerror.assert_not_called()

    def test_remplace_le_contenu_et_oublie_le_dossier(self):
        """
        Rôle :
            Vérifier que l'ouverture remplace le contenu précédent du
            tableau et que le dossier exploré est oublié (la playlist
            par défaut ne doit plus viser l'ancien dossier).

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.application.dossier_courant = self.dossier
        self.application.tableau.insert("", "end", iid="ancien", text="ancien")
        playlist = self.ecrire_playlist([self.morceau_a])
        with patch("gui.gui.filedialog.askopenfilename", return_value=playlist):
            self.application.ouvrir_playlist()

        self.assertEqual(self.lignes_du_tableau(), [os.path.normpath(self.morceau_a)])
        self.assertIsNone(self.application.dossier_courant)

    def test_annulation(self):
        """
        Rôle :
            Vérifier qu'annuler la boîte de dialogue ne change rien.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.application.tableau.insert("", "end", iid="ancien", text="ancien")
        with patch("gui.gui.filedialog.askopenfilename", return_value=""):
            self.application.ouvrir_playlist()

        self.assertEqual(self.lignes_du_tableau(), ["ancien"])

    def test_fichier_deplace_signale(self):
        """
        Rôle :
            Vérifier qu'une piste dont le fichier n'existe plus est
            affichée avec « Fichier introuvable » et qu'un avertissement
            est montré, sans empêcher l'affichage des autres pistes.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        playlist = self.ecrire_playlist([self.morceau_a, self.morceau_b])
        os.remove(self.morceau_b)
        with patch("gui.gui.filedialog.askopenfilename", return_value=playlist), \
             patch("gui.gui.messagebox") as mock_message:
            self.application.ouvrir_playlist()

        self.assertEqual(len(self.lignes_du_tableau()), 2)
        valeurs = self.application.tableau.item(
            os.path.normpath(self.morceau_b), "values")
        self.assertEqual(valeurs[1], "Fichier introuvable")
        mock_message.showwarning.assert_called_once()
        self.assertIn("1 fichier", mock_message.showwarning.call_args[0][1])

    def test_doublon_affiche_une_fois(self):
        """
        Rôle :
            Vérifier qu'un morceau présent deux fois dans la playlist
            ne plante pas et n'apparaît qu'une fois.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        playlist = self.ecrire_playlist([self.morceau_a, self.morceau_a])
        with patch("gui.gui.filedialog.askopenfilename", return_value=playlist):
            self.application.ouvrir_playlist()

        self.assertEqual(self.lignes_du_tableau(), [os.path.normpath(self.morceau_a)])

    def test_fichier_non_xspf(self):
        """
        Rôle :
            Vérifier qu'un fichier qui n'est pas une playlist XSPF
            valide donne une erreur et laisse le tableau inchangé.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        faux = os.path.join(self._tmp.name, "faux.xspf")
        with open(faux, "w", encoding="UTF-8") as fichier:
            fichier.write("ceci n'est pas du XML")
        self.application.tableau.insert("", "end", iid="ancien", text="ancien")
        with patch("gui.gui.filedialog.askopenfilename", return_value=faux), \
             patch("gui.gui.messagebox") as mock_message:
            self.application.ouvrir_playlist()

        mock_message.showerror.assert_called_once()
        self.assertEqual(self.lignes_du_tableau(), ["ancien"])

    def test_playlist_vide(self):
        """
        Rôle :
            Vérifier qu'une playlist valide sans aucune piste donne un
            avertissement et laisse le tableau inchangé.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        playlist = self.ecrire_playlist([])
        self.application.tableau.insert("", "end", iid="ancien", text="ancien")
        with patch("gui.gui.filedialog.askopenfilename", return_value=playlist), \
             patch("gui.gui.messagebox") as mock_message:
            self.application.ouvrir_playlist()

        mock_message.showwarning.assert_called_once()
        self.assertEqual(self.lignes_du_tableau(), ["ancien"])


if __name__ == "__main__":
    unittest.main()
