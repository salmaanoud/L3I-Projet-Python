"""
test_composeur_playlist.py

Nom : test_composeur_playlist.py
Role : tests automatiques du panneau « Ma playlist »
       (src/gui/composeur_playlist.py) : ajout de morceaux et de
       dossiers, ordre, déplacement, retrait, enregistrement XSPF et
       glisser-déposer. Les événements de la souris sont simulés et les
       boîtes de dialogue remplacées avec unittest.mock.
Auteur : SIMYA Meriem
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_composeur_playlist -v
            (depuis le dossier src/tests-auto ; nécessite un affichage)
"""

import os
import sys
import tempfile
import tkinter as tk
import unittest
from tkinter import ttk
from types import SimpleNamespace
from unittest.mock import patch

import outils_audio

# Ajout du dossier src au chemin de recherche
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from gui.composeur_playlist import ComposeurPlaylist
from gui.gui import MusicGUI
from library.playlist_xspf import lire_chemins_playlist, valider_playlist


def evenement(widget, x=0, y=0, x_root=0, y_root=0):
    """
    Role : fabrique un faux événement de souris pour appeler directement
    les méthodes de glissement.

    Arguments :
        widget (tkinter.Misc) : widget qui reçoit l'événement
        x (int) : abscisse dans le widget
        y (int) : ordonnée dans le widget
        x_root (int) : abscisse dans l'écran
        y_root (int) : ordonnée dans l'écran

    Valeur renvoyee :
        types.SimpleNamespace : l'événement simulé
    """
    return SimpleNamespace(widget=widget, x=x, y=y, x_root=x_root, y_root=y_root)


class TestComposeurPlaylist(unittest.TestCase):
    """
    Role : regroupe les tests du contenu de la playlist (ajout, ordre,
    retrait, enregistrement). Chaque test travaille dans un dossier
    temporaire contenant quelques fichiers audio.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier
        a, b, c (str) : trois fichiers audio du dossier
        d (str) : un fichier audio dans le sous-dossier "sous"
        fenetre (tk.Tk) : fenêtre masquée
        composeur (ComposeurPlaylist) : panneau testé

    Prototypes des methodes :
        setUp(self)
        noms(self)
        test_*(self) : un test par comportement verifie
    """

    def setUp(self):
        """
        Role : cree les fichiers audio de test, une fenêtre Tk masquée et
        le panneau ; leur nettoyage est enregistré avec addCleanup.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dossier = self._tmp.name
        self.a = outils_audio.creer_mp3(
            os.path.join(self.dossier, "a.mp3"), "Titre A", "Artiste A", "Album")
        self.b = outils_audio.creer_flac(
            os.path.join(self.dossier, "b.flac"), "Titre B", "Artiste B", "Album")
        self.c = outils_audio.creer_mp3(os.path.join(self.dossier, "c.mp3"))
        os.mkdir(os.path.join(self.dossier, "sous"))
        self.d = outils_audio.creer_mp3(
            os.path.join(self.dossier, "sous", "d.mp3"), "Titre D")
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.addCleanup(self.fenetre.destroy)
        self.composeur = ComposeurPlaylist(self.fenetre)

    def noms(self):
        """
        Role : donne les noms de fichiers de la playlist, dans l'ordre.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            list[str] : noms des fichiers
        """
        return [os.path.basename(chemin) for chemin in self.composeur.chemins()]

    def test_playlist_vide_au_depart(self):
        """
        Role : verifie qu'une nouvelle playlist est vide et que le
        compteur l'indique.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(self.composeur.chemins(), [])
        self.assertEqual(self.composeur.label_compteur.cget("text"), "0 morceau")

    def test_ajouter_dans_l_ordre(self):
        """
        Role : verifie que les morceaux sont ajoutés à la fin, dans
        l'ordre donné.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        ajoutes = self.composeur.ajouter([self.b, self.a])
        self.assertEqual(ajoutes, 2)
        self.assertEqual(self.noms(), ["b.flac", "a.mp3"])
        self.assertEqual(self.composeur.label_compteur.cget("text"), "2 morceaux")

    def test_ajouter_ignore_les_fichiers_non_audio(self):
        """
        Role : verifie que les fichiers non audio, inexistants ou les
        dossiers ne sont pas ajoutés.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        texte = os.path.join(self.dossier, "notes.txt")
        with open(texte, "w", encoding="utf-8") as fichier:
            fichier.write("pas de la musique")
        ajoutes = self.composeur.ajouter(
            [texte, os.path.join(self.dossier, "absent.mp3"), self.dossier, self.a])
        self.assertEqual(ajoutes, 1)
        self.assertEqual(self.noms(), ["a.mp3"])

    def test_ajouter_a_une_position(self):
        """
        Role : verifie l'insertion à une position donnée.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b])
        self.composeur.ajouter([self.c, self.d], 1)
        self.assertEqual(self.noms(), ["a.mp3", "c.mp3", "d.mp3", "b.flac"])

    def test_meme_morceau_deux_fois(self):
        """
        Role : verifie qu'un même morceau peut figurer deux fois.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a])
        self.composeur.ajouter([self.a])
        self.assertEqual(self.noms(), ["a.mp3", "a.mp3"])

    def test_texte_artiste_titre_et_duree(self):
        """
        Role : verifie l'affichage « artiste - titre » et la durée.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a])
        iid = self.composeur.arbre.get_children()[0]
        titre, duree = self.composeur.arbre.item(iid, "values")
        self.assertEqual(titre, "Artiste A - Titre A")
        self.assertEqual(duree, "0:01")

    def test_fichier_illisible_affiche_son_nom(self):
        """
        Role : verifie qu'un fichier audio illisible est ajouté avec
        son nom de fichier, sans planter.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        faux = os.path.join(self.dossier, "faux.mp3")
        with open(faux, "wb") as fichier:
            fichier.write(b"pas un vrai mp3")
        self.assertEqual(self.composeur.ajouter([faux]), 1)
        iid = self.composeur.arbre.get_children()[0]
        self.assertEqual(self.composeur.arbre.item(iid, "values")[0], "faux.mp3")

    def test_deposer_un_dossier_ajoute_ses_morceaux(self):
        """
        Role : verifie qu'un dossier déposé est remplacé par tous les
        morceaux qu'il contient, sous-dossiers compris.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        ajoutes = self.composeur.deposer([self.dossier])
        self.assertEqual(ajoutes, 4)
        self.assertEqual(sorted(self.noms()),
                         ["a.mp3", "b.flac", "c.mp3", "d.mp3"])

    def test_deplacer_vers_le_bas(self):
        """
        Role : verifie le déplacement d'une ligne vers le bas.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b, self.c])
        premier = self.composeur.arbre.get_children()[0]
        self.composeur.deplacer([premier], 2)
        self.assertEqual(self.noms(), ["b.flac", "a.mp3", "c.mp3"])

    def test_deplacer_vers_le_haut(self):
        """
        Role : verifie le déplacement d'une ligne vers le haut.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b, self.c])
        dernier = self.composeur.arbre.get_children()[2]
        self.composeur.deplacer([dernier], 0)
        self.assertEqual(self.noms(), ["c.mp3", "a.mp3", "b.flac"])

    def test_deplacer_a_la_fin(self):
        """
        Role : verifie le déplacement d'une ligne à la fin (index None).

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b, self.c])
        premier = self.composeur.arbre.get_children()[0]
        self.composeur.deplacer([premier], None)
        self.assertEqual(self.noms(), ["b.flac", "c.mp3", "a.mp3"])

    def test_deplacer_plusieurs_lignes_garde_leur_ordre(self):
        """
        Role : verifie qu'un déplacement multiple garde l'ordre relatif
        des lignes déplacées.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b, self.c, self.d])
        enfants = self.composeur.arbre.get_children()
        self.composeur.deplacer([enfants[0], enfants[1]], 4)
        self.assertEqual(self.noms(), ["c.mp3", "d.mp3", "a.mp3", "b.flac"])

    def test_retirer_la_selection(self):
        """
        Role : verifie que « Retirer » enlève les lignes sélectionnées
        sans toucher aux fichiers.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b, self.c])
        enfants = self.composeur.arbre.get_children()
        self.composeur.arbre.selection_set(enfants[1])
        self.composeur.retirer_selection()
        self.assertEqual(self.noms(), ["a.mp3", "c.mp3"])
        self.assertTrue(os.path.isfile(self.b))
        self.assertEqual(self.composeur.label_compteur.cget("text"), "2 morceaux")

    def test_vider(self):
        """
        Role : verifie que « Vider » retire tous les morceaux.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b])
        self.composeur.vider()
        self.assertEqual(self.composeur.chemins(), [])
        self.assertEqual(self.composeur.label_compteur.cget("text"), "0 morceau")

    def test_enregistrer_cree_un_xspf_dans_l_ordre(self):
        """
        Role : verifie que l'enregistrement crée un fichier XSPF valide
        contenant les morceaux dans l'ordre de la playlist.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.b, self.a, self.c])
        sortie = os.path.join(self.dossier, "ma_playlist.xspf")
        with patch("gui.composeur_playlist.filedialog.asksaveasfilename",
                   return_value=sortie), \
                patch("gui.composeur_playlist.messagebox.showinfo") as info:
            resultat = self.composeur.enregistrer()
        self.assertEqual(resultat, sortie)
        self.assertEqual(valider_playlist(sortie), (True, []))
        chemins = [os.path.basename(c) for c in lire_chemins_playlist(sortie)]
        self.assertEqual(chemins, ["b.flac", "a.mp3", "c.mp3"])
        info.assert_called_once()
        self.assertIn("3 morceau", info.call_args[0][1])

    def test_enregistrer_playlist_vide_avertit(self):
        """
        Role : verifie qu'une playlist vide n'est pas enregistrée et
        qu'un avertissement s'affiche.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.composeur_playlist.messagebox.showwarning") as avertissement, \
                patch("gui.composeur_playlist.filedialog.asksaveasfilename") as dialogue:
            resultat = self.composeur.enregistrer()
        self.assertIsNone(resultat)
        avertissement.assert_called_once()
        dialogue.assert_not_called()

    def test_enregistrer_annule(self):
        """
        Role : verifie qu'annuler le choix de l'emplacement n'écrit rien.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a])
        with patch("gui.composeur_playlist.filedialog.asksaveasfilename",
                   return_value=""), \
                patch("gui.composeur_playlist.messagebox.showinfo") as info:
            resultat = self.composeur.enregistrer()
        self.assertIsNone(resultat)
        info.assert_not_called()

    def test_enregistrer_erreur_d_ecriture(self):
        """
        Role : verifie qu'une erreur d'écriture affiche un message au
        lieu de planter.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a])
        sortie = os.path.join(self.dossier, "dossier_absent", "p.xspf")
        with patch("gui.composeur_playlist.filedialog.asksaveasfilename",
                   return_value=sortie), \
                patch("gui.composeur_playlist.messagebox.showerror") as erreur:
            resultat = self.composeur.enregistrer()
        self.assertIsNone(resultat)
        erreur.assert_called_once()

    def test_ajouter_selection_sans_source_avertit(self):
        """
        Role : verifie que « Ajouter la sélection » avertit quand rien
        n'est sélectionné dans la bibliothèque.

        Arguments :
            self (TestComposeurPlaylist) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.composeur_playlist.messagebox.showwarning") as avertissement:
            self.composeur.ajouter_selection_source()
        avertissement.assert_called_once()


class TestGlisserDeposer(unittest.TestCase):
    """
    Role : regroupe les tests du glisser-déposer avec de faux événements
    de souris. Le tableau de la bibliothèque est un vrai Treeview dont
    les lignes ont pour identifiant le chemin du fichier.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        a, b, c (str) : trois fichiers audio
        fenetre (tk.Tk) : fenêtre masquée
        source (ttk.Treeview) : faux tableau de la bibliothèque
        composeur (ComposeurPlaylist) : panneau testé

    Prototypes des methodes :
        setUp(self)
        glisser(self, widget, ligne, arrivee_dans_la_liste=True, index=None, ...)
        test_*(self) : un test par comportement verifie
    """

    def setUp(self):
        """
        Role : cree trois fichiers audio, un tableau de bibliothèque et
        le panneau relié à ce tableau.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        dossier = self._tmp.name
        self.a = outils_audio.creer_mp3(os.path.join(dossier, "a.mp3"), "A")
        self.b = outils_audio.creer_mp3(os.path.join(dossier, "b.mp3"), "B")
        self.c = outils_audio.creer_mp3(os.path.join(dossier, "c.mp3"), "C")
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.addCleanup(self.fenetre.destroy)
        self.source = ttk.Treeview(self.fenetre, selectmode="extended")
        for chemin in (self.a, self.b, self.c):
            self.source.insert("", "end", iid=chemin, text=os.path.basename(chemin))
        self.composeur = ComposeurPlaylist(self.fenetre)
        self.composeur.activer_glisser(self.source)

    def glisser(self, widget: ttk.Treeview, ligne, sur_la_liste=True, index=None, distance=40):
        """
        Role : simule un glissement complet (appui, déplacement, relâché)
        en remplaçant la détection de la position de la souris.

        Arguments :
            self (TestGlisserDeposer) : instance de test
            widget (ttk.Treeview) : widget d'où part le glissement
            ligne (str) : identifiant de la ligne sous la souris à l'appui
            sur_la_liste (bool) : True si la souris est relâchée au-dessus
                de la liste de la playlist
            index (int ou None) : position d'insertion renvoyée au dépôt
            distance (int) : distance parcourue par la souris, en pixels

        Valeur renvoyee :
            valeur renvoyée par le gestionnaire d'appui ("break" ou None)
        """
        with patch.object(widget, "identify_row", return_value=ligne):
            retour = self.composeur._presser(evenement(widget, x_root=10, y_root=10))
        self.composeur._bouger(evenement(widget, x_root=10 + distance, y_root=10))
        with patch.object(self.composeur, "_sur_liste", return_value=sur_la_liste), \
                patch.object(self.composeur, "_index_depot", return_value=index):
            self.composeur._relacher(
                evenement(widget, x_root=10 + distance, y_root=10))
        return retour

    def test_glisser_un_morceau_vers_la_playlist(self):
        """
        Role : verifie qu'un morceau glissé depuis la bibliothèque est
        ajouté à la playlist.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.source.selection_set(self.b)
        self.glisser(self.source, self.b)
        self.assertEqual(self.composeur.chemins(), [self.b])

    def test_glisser_a_une_position(self):
        """
        Role : verifie que le morceau glissé est inséré à la position
        indiquée par la souris.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b])
        self.source.selection_set(self.c)
        self.glisser(self.source, self.c, index=1)
        self.assertEqual(self.composeur.chemins(), [self.a, self.c, self.b])

    def test_glisser_une_selection_multiple(self):
        """
        Role : verifie qu'une sélection multiple est conservée à
        l'appui et glissée en entier.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.source.selection_set((self.a, self.c))
        retour = self.glisser(self.source, self.a)
        self.assertEqual(retour, "break")
        self.assertEqual(sorted(self.composeur.chemins()), sorted([self.a, self.c]))

    def test_glisser_une_ligne_dossier(self):
        """
        Role : verifie qu'une ligne de dossier du tableau (sans chemin
        comme identifiant, avec des lignes enfants) ajoute tous les
        morceaux qu'elle contient, sous-dossiers compris.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        for chemin in (self.a, self.b, self.c):
            self.source.delete(chemin)
        dossier = self.source.insert("", "end", text="dossier")
        sous = self.source.insert(dossier, "end", text="sous-dossier")
        self.source.insert(sous, "end", iid=self.b, text="b")
        self.source.insert(sous, "end", iid=self.c, text="c")
        self.source.insert(dossier, "end", iid=self.a, text="a")
        self.source.selection_set(dossier)
        self.glisser(self.source, dossier)
        # ordre d'affichage : le sous-dossier d'abord, puis a.mp3
        self.assertEqual(self.composeur.chemins(), [self.b, self.c, self.a])

    def test_relacher_hors_de_la_liste_ne_fait_rien(self):
        """
        Role : verifie qu'un glissement relâché en dehors de la liste
        n'ajoute rien.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.source.selection_set(self.a)
        self.glisser(self.source, self.a, sur_la_liste=False)
        self.assertEqual(self.composeur.chemins(), [])

    def test_petit_deplacement_n_est_pas_un_glissement(self):
        """
        Role : verifie qu'un simple clic (souris presque immobile)
        n'ajoute rien à la playlist.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.source.selection_set(self.a)
        self.glisser(self.source, self.a, distance=2)
        self.assertEqual(self.composeur.chemins(), [])

    def test_glisser_sans_ligne_n_ajoute_rien(self):
        """
        Role : verifie qu'un glissement parti d'une zone vide du
        tableau est abandonné.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.glisser(self.source, "")
        self.assertEqual(self.composeur.chemins(), [])

    def test_fantome_cree_puis_detruit(self):
        """
        Role : verifie que l'étiquette qui suit le curseur existe
        pendant le glissement et disparaît au relâché.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.source.selection_set(self.a)
        with patch.object(self.source, "identify_row", return_value=self.a):
            self.composeur._presser(evenement(self.source, x_root=0, y_root=0))
        self.composeur._bouger(evenement(self.source, x_root=50, y_root=0))
        self.assertIsNotNone(self.composeur._fantome)
        with patch.object(self.composeur, "_sur_liste", return_value=False):
            self.composeur._relacher(evenement(self.source, x_root=50, y_root=0))
        self.assertIsNone(self.composeur._fantome)

    def test_reorganiser_dans_la_liste(self):
        """
        Role : verifie qu'une ligne glissée dans la liste change de
        place.

        Arguments :
            self (TestGlisserDeposer) : instance de test

        Valeur renvoyee :
            None
        """
        self.composeur.ajouter([self.a, self.b, self.c])
        premier = self.composeur.arbre.get_children()[0]
        self.composeur.arbre.selection_set(premier)
        self.glisser(self.composeur.arbre, premier, index=3)
        self.assertEqual(self.composeur.chemins(), [self.b, self.c, self.a])


class TestComposeurDansLeGui(unittest.TestCase):
    """
    Role : regroupe les tests de l'intégration du panneau dans la
    fenêtre principale MusicGUI.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        chemin (str) : un fichier MP3 de test
        fenetre (tk.Tk) : fenêtre masquée
        application (MusicGUI) : interface testée

    Prototypes des methodes :
        setUp(self)
        test_*(self) : un test par comportement verifie
    """

    def setUp(self):
        """
        Role : cree un MP3 de test et l'interface MusicGUI.

        Arguments :
            self (TestComposeurDansLeGui) : instance de test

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

    def test_panneau_relie_au_tableau(self):
        """
        Role : verifie que la fenêtre contient le panneau et qu'il est
        relié au tableau de la bibliothèque.

        Arguments :
            self (TestComposeurDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertIsInstance(self.application.composeur, ComposeurPlaylist)
        self.assertIs(self.application.composeur.source, self.application.tableau)

    def test_ajouter_la_selection_du_tableau(self):
        """
        Role : verifie que le bouton « Ajouter la sélection » ajoute le
        morceau sélectionné dans le tableau de la bibliothèque.

        Arguments :
            self (TestComposeurDansLeGui) : instance de test

        Valeur renvoyee :
            None
        """
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.chemin):
            self.application.choisir_morceau()
        self.application.composeur.bouton_ajouter.invoke()
        self.assertEqual(self.application.composeur.chemins(), [self.chemin])


if __name__ == "__main__":
    unittest.main()
