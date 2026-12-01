"""
test_gui_lecture_playlist.py

Nom : test_gui_lecture_playlist.py
Role : Vérifier le lecteur de la GUI (gui.py) : « Lire une playlist » affiche
       les pistes dans le tableau, la piste jouée est marquée et
       sélectionnée et change quand les morceaux s'enchaînent ; le bouton
       ▶/pause, les boutons précédent et suivant, et la barre de
       progression (déplacement dans le morceau) fonctionnent ; les
       commandes n'apparaissent que pendant la lecture. Un faux lecteur
       audio remplace pygame : aucun son n'est joué. Seules les fenêtres de
       dialogue sont simulées avec unittest.mock.
Auteur : LAIFAOUI Ines
Version : 1.0 - 30/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_gui_lecture_playlist -v
            (depuis le dossier src/tests-auto)
"""

import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import tkinter as tk

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import outils_audio
from gui.gui import MusicGUI
from library.playlist_xspf import creer_playlist, piste_depuis_fichier


class FauxLecteur:
    """
    Rôle :
        Remplacer LecteurAudio dans les tests : mémorise les morceaux
        lancés, la pause et les déplacements dans le morceau.

    Attributs :
        lues (list[str]) : chemins des morceaux lancés, dans l'ordre.
        en_cours (bool) : True tant que le morceau « joue ».
        pauses (int) : nombre d'appels à mettre_en_pause().
        reprises (int) : nombre d'appels à reprendre().
        sauts (list[tuple]) : arguments de chaque appel à aller_a().
        reponse_aller_a (bool) : valeur renvoyée par aller_a().
        erreur_aller_a (Exception ou None) : erreur levée par aller_a().
        temps (float) : valeur renvoyée par position().

    Prototypes des méthodes :
        lire_morceau(self, chemin)
        est_en_lecture(self) -> bool
        position(self) -> float
        aller_a(self, secondes, duree=None) -> bool
        mettre_en_pause(self)
        reprendre(self)
        arreter(self)
        fermer(self)
    """

    def __init__(self):
        """
        Rôle :
            Créer un faux lecteur qui enregistre les appels reçus.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.lues = []
        self.en_cours = False
        self.pauses = 0
        self.reprises = 0
        self.sauts = []
        self.reponse_aller_a = True
        self.erreur_aller_a = None
        self.temps = 0.0

    def lire_morceau(self, chemin):
        """
        Rôle :
            Noter le morceau lu et passer en lecture.
        Arguments :
            chemin (str) : fichier à lire.
        Valeur renvoyée :
            Aucune.
        """
        self.lues.append(chemin)
        self.en_cours = True

    def est_en_lecture(self):
        """
        Rôle :
            Indiquer si le faux lecteur est en lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            bool : l'état de lecture simulé.
        """
        return self.en_cours

    def position(self):
        """
        Rôle :
            Donner la position simulée dans le morceau.
        Arguments :
            Aucun.
        Valeur renvoyée :
            float : position en secondes.
        """
        return self.temps

    def aller_a(self, secondes, duree=None):
        """
        Rôle :
            Noter un déplacement dans le morceau (ou lever l'erreur prévue).
        Arguments :
            secondes (float) : position demandée.
            duree (float ou None) : durée du morceau.
        Valeur renvoyée :
            bool : réponse prévue par le test.
        """
        if self.erreur_aller_a:
            raise self.erreur_aller_a
        self.sauts.append((secondes, duree))
        return self.reponse_aller_a

    def mettre_en_pause(self):
        """
        Rôle :
            Compter une mise en pause.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.pauses += 1

    def reprendre(self):
        """
        Rôle :
            Compter une reprise.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.reprises += 1

    def arreter(self):
        """
        Rôle :
            Arrêter la lecture simulée.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.en_cours = False

    def fermer(self):
        """
        Rôle :
            Fermer le faux lecteur.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.arreter()


class TestLecturePlaylistGUI(unittest.TestCase):
    """
    Rôle :
        Regrouper les tests de la lecture de playlist dans la GUI.
        Chaque test utilise une fenêtre Tkinter masquée, un faux lecteur
        et une playlist de trois morceaux dans un dossier temporaire.

    Attributs :
        fenetre (tk.Tk) : fenêtre principale masquée.
        application (MusicGUI) : l'interface graphique testée.
        lecteur (FauxLecteur) : le lecteur simulé, déjà installé.
        morceaux (list[str]) : chemins des trois morceaux de test.
        playlist (str) : chemin du fichier .xspf de test.

    Prototypes des méthodes :
        setUp(self)
        tearDown(self)
        demarrer(self)
        finir_morceau(self, verifications=3)
        nom(self, index) -> str
        commandes_visibles(self) -> tuple
        texte_bouton(self) -> str
        cliquer(self, ligne, x0=10, y0=5, x1=11, y1=6)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Rôle :
            Créer la fenêtre, un faux lecteur, trois MP3 et une playlist de test.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        # métadonnées simulées : chaque morceau dure 200 s
        self.patch_meta = patch(
            "gui.gui.extract_metadata",
            return_value=SimpleNamespace(title="T", artist="A", album="B", duration=200.0))
        self.patch_meta.start()
        self.fenetre = tk.Tk()
        self.fenetre.withdraw()
        self.application = MusicGUI(self.fenetre)
        self.lecteur = FauxLecteur()
        self.application.lecteur = self.lecteur

        self._tmp = tempfile.TemporaryDirectory()
        self.morceaux = []
        for nom in ("a.mp3", "b.mp3", "c.mp3"):
            chemin = os.path.normpath(os.path.join(self._tmp.name, nom))
            outils_audio.creer_mp3(chemin, "Titre " + nom[0], "Artiste", "Album")
            self.morceaux.append(chemin)
        self.playlist = os.path.join(self._tmp.name, "liste.xspf")
        creer_playlist([piste_depuis_fichier(c) for c in self.morceaux], self.playlist)

    def tearDown(self):
        """
        Rôle :
            Arrêter la lecture, fermer la fenêtre et supprimer les fichiers.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.application.arreter_lecture()
        self.fenetre.destroy()
        self.patch_meta.stop()
        self._tmp.cleanup()

    def demarrer(self):
        """
        Rôle :
            Lancer « Lire une playlist » sur la playlist de test.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.playlist), \
             patch("gui.gui.messagebox"):
            self.application.lire_playlist_audio()

    def finir_morceau(self, verifications=3):
        """
        Rôle :
            Simuler la fin du morceau en cours : le lecteur ne joue plus
            et la GUI le constate à plusieurs vérifications de suite.

        Arguments :
            verifications (int) : nombre de vérifications à effectuer.

        Valeur renvoyée :
            Aucune.
        """
        self.lecteur.en_cours = False
        for _ in range(verifications):
            self.application.verifier_lecture()

    def nom(self, index):
        """
        Rôle :
            Donner le texte affiché dans la colonne des noms du tableau
            pour le morceau d'indice donné.

        Arguments :
            index (int) : indice du morceau de test.

        Valeur renvoyée :
            str : le texte de la ligne.
        """
        return self.application.tableau.item(self.morceaux[index], "text")

    def commandes_visibles(self):
        """
        Rôle :
            Indiquer quelles commandes de lecture sont affichées.

        Arguments :
            Aucun.

        Valeur renvoyée :
            tuple : (précédent, suivant, progression), chacun True si
            affiché.
        """
        app = self.application
        return (app.bouton_precedent.winfo_manager() == "pack",
                app.bouton_suivant.winfo_manager() == "pack",
                app.ligne_progression.winfo_manager() == "pack")

    def test_pistes_affichees_et_premiere_marquee(self):
        """
        Rôle :
            les 3 pistes s'affichent, la 1re est jouée, marquée et sélectionnée.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.assertEqual(list(self.application.tableau.get_children()), self.morceaux)
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])
        self.assertEqual(self.application.tableau.selection(), (self.morceaux[0],))
        self.assertEqual(self.nom(0), "▶ a.mp3")
        self.assertEqual(self.nom(1), "b.mp3")
        self.assertIn("(1/3)", self.application.label_lecture.cget("text"))
        self.assertIn("Pause", self.application.bouton_lire.cget("text"))

    def test_commandes_masquees_au_depart(self):
        """
        Rôle :
            avant toute lecture, seule la barre de base est visible.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.assertEqual(self.commandes_visibles(), (False, False, False))

    def test_commandes_affichees_pour_une_playlist(self):
        """
        Rôle :
            une playlist affiche précédent, suivant et la progression.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.assertEqual(self.commandes_visibles(), (True, True, True))
        self.assertEqual(self.application.label_total.cget("text"), "3:20")

    def test_morceau_seul_sans_precedent_ni_suivant(self):
        """
        Rôle :
            un tableau d'un seul morceau affiche la progression seulement.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.application.tableau.insert("", "end", iid=self.morceaux[1], text="b.mp3")
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues, [self.morceaux[1]])
        self.assertEqual(self.commandes_visibles(), (False, False, True))
        self.assertNotIn("/", self.application.label_lecture.cget("text"))

    def remplir_tableau(self):
        """
        Rôle :
            Remplir le tableau comme après le choix d'un dossier : a.mp3
            à la racine, puis un sous-dossier contenant b.mp3 et c.mp3.

        Arguments :
            Aucun.

        Valeur renvoyée :
            str : l'identifiant de la ligne du sous-dossier.
        """
        tableau = self.application.tableau
        dossier = os.path.join(self._tmp.name, "album")
        os.makedirs(dossier, exist_ok=True)
        tableau.insert("", "end", iid=self.morceaux[0], text="a.mp3")
        tableau.insert("", "end", iid=dossier, text="album")
        tableau.insert(dossier, "end", iid=self.morceaux[1], text="b.mp3")
        tableau.insert(dossier, "end", iid=self.morceaux[2], text="c.mp3")
        return dossier

    def test_lire_sans_selection_joue_le_premier(self):
        """
        Rôle :
            ▶ sans sélection joue le 1er morceau du tableau, puis la suite suit.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.remplir_tableau()
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])
        self.assertEqual(self.application.file_lecture, self.morceaux)
        self.assertEqual(self.commandes_visibles(), (True, True, True))
        self.assertIn("(1/3)", self.application.label_lecture.cget("text"))

    def test_lire_commence_au_morceau_selectionne(self):
        """
        Rôle :
            ▶ avec un morceau sélectionné commence par lui, la suite suit.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.remplir_tableau()
        self.application.tableau.selection_set(self.morceaux[1])
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues, [self.morceaux[1]])
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def test_lire_avec_un_dossier_selectionne_commence_au_premier(self):
        """
        Rôle :
            si la sélection est un dossier, la lecture commence au 1er morceau.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        dossier = self.remplir_tableau()
        self.application.tableau.selection_set(dossier)
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_lire_avec_un_tableau_vide(self):
        """
        Rôle :
            ▶ sans aucun morceau affiché donne un avertissement.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.messagebox") as mock_message:
            self.application.basculer_lecture()
        mock_message.showwarning.assert_called_once()
        self.assertEqual(self.lecteur.lues, [])

    def test_fichiers_du_tableau_dans_l_ordre_d_affichage(self):
        """
        Rôle :
            la liste des fichiers suit l'ordre du tableau, sous-dossiers compris.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.remplir_tableau()
        self.assertEqual(self.application.fichiers_du_tableau(), self.morceaux)

    def texte_bouton(self):
        """
        Rôle :
            Donner le texte du bouton principal de lecture.

        Arguments :
            Aucun.

        Valeur renvoyée :
            str : le texte du bouton.
        """
        return self.application.bouton_lire.cget("text")

    def test_bouton_suit_la_selection(self):
        """
        Rôle :
            choisir un autre morceau change le bouton en « Lire », le revenir en « Pause ».
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.assertIn("Pause", self.texte_bouton())
        self.application.tableau.selection_set(self.morceaux[2])
        self.application.mettre_a_jour_bouton_lire()
        self.assertIn("Lire", self.texte_bouton())
        self.application.tableau.selection_set(self.morceaux[0])
        self.application.mettre_a_jour_bouton_lire()
        self.assertIn("Pause", self.texte_bouton())

    def test_bouton_en_pause_avec_la_meme_selection(self):
        """
        Rôle :
            en pause sur le morceau sélectionné, le bouton propose « Reprendre ».
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.assertIn("Reprendre", self.texte_bouton())

    def test_autre_morceau_selectionne_pendant_la_pause_se_lit(self):
        """
        Rôle :
            en pause, choisir un autre morceau puis ▶ le lit (au lieu de reprendre l'ancien).
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.application.tableau.selection_set(self.morceaux[2])
        self.application.mettre_a_jour_bouton_lire()
        self.assertIn("Lire", self.texte_bouton())
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[2])
        self.assertEqual(self.lecteur.reprises, 0)
        self.assertFalse(self.application.en_pause)
        self.assertIn("(3/3)", self.application.label_lecture.cget("text"))
        self.assertEqual(self.nom(2), "▶ c.mp3")
        self.assertEqual(self.nom(0), "a.mp3")
        self.assertIn("Pause", self.texte_bouton())

    def test_autre_morceau_selectionne_pendant_la_lecture_se_lit(self):
        """
        Rôle :
            en lecture, choisir un autre morceau puis ▶ le lit, et la suite s'enchaîne.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.tableau.selection_set(self.morceaux[1])
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[1])
        self.assertEqual(self.lecteur.pauses, 0)
        self.assertEqual(self.application.file_lecture, self.morceaux)
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def cliquer(self, ligne, x0=10, y0=5, x1=11, y1=6):
        """
        Rôle :
            Simuler un clic (appui puis relâchement) sur une ligne du
            tableau.

        Arguments :
            ligne (str) : identifiant de la ligne cliquée.
            x0 (int) : abscisse de l'appui.
            y0 (int) : ordonnée de l'appui.
            x1 (int) : abscisse du relâchement.
            y1 (int) : ordonnée du relâchement.

        Valeur renvoyée :
            Aucune.
        """
        self.application.tableau.identify_row = lambda y: ligne
        self.application.noter_clic(SimpleNamespace(x=x0, y=y0))
        self.application.lire_au_clic(SimpleNamespace(x=x1, y=y1))

    def test_clic_pendant_la_lecture_lit_directement(self):
        """
        Rôle :
            en lecture, un simple clic sur un autre morceau le lit tout de suite.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.cliquer(self.morceaux[2])
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[2])
        self.assertIn("(3/3)", self.application.label_lecture.cget("text"))
        self.assertEqual(self.nom(2), "▶ c.mp3")
        self.assertEqual(self.nom(0), "a.mp3")
        self.assertIn("Pause", self.texte_bouton())

    def test_clic_pendant_la_pause_lit_directement(self):
        """
        Rôle :
            en pause, un clic sur un autre morceau le lit (pas de reprise de l'ancien).
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.cliquer(self.morceaux[1])
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[1])
        self.assertEqual(self.lecteur.reprises, 0)
        self.assertFalse(self.application.en_pause)

    def test_clic_sans_lecture_ne_lit_pas(self):
        """
        Rôle :
            sans lecture en cours, cliquer sur un morceau ne lance rien (bouton « Lire »).
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.remplir_tableau()
        self.cliquer(self.morceaux[1])
        self.assertEqual(self.lecteur.lues, [])

    def test_clic_apres_ouverture_d_une_playlist_ne_lit_pas(self):
        """
        Rôle :
            après « Ouvrir une playlist », un clic sur un morceau ne le lit pas.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.playlist), \
             patch("gui.gui.messagebox"):
            self.application.ouvrir_playlist()
        lues = list(self.lecteur.lues)
        self.cliquer(self.morceaux[1])
        self.assertEqual(self.lecteur.lues, lues)
        self.assertIn("Lire", self.texte_bouton())

    def test_clic_sur_le_morceau_en_cours_ne_relance_pas(self):
        """
        Rôle :
            cliquer sur le morceau déjà en cours ne le relance pas.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.cliquer(self.morceaux[0])
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_glisser_deposer_n_est_pas_un_clic(self):
        """
        Rôle :
            tirer un morceau vers la playlist n'en change pas la lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.cliquer(self.morceaux[2], x0=10, y0=5, x1=150, y1=80)
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_clic_sur_un_dossier_ne_lit_pas(self):
        """
        Rôle :
            cliquer sur une ligne de dossier ne change pas la lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        dossier = os.path.join(self._tmp.name, "album")
        os.makedirs(dossier, exist_ok=True)
        self.application.tableau.insert("", "end", iid=dossier, text="album")
        self.cliquer(dossier)
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_double_clic_sur_le_morceau_en_cours_ne_relance_pas(self):
        """
        Rôle :
            le double-clic sur le morceau en cours ne le relance pas.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.tableau.identify_row = lambda y: self.morceaux[0]
        self.application.lire_au_double_clic(SimpleNamespace(y=5))
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_clics_successifs_lisent_chaque_morceau(self):
        """
        Rôle :
            après « Lire une playlist », chaque clic (2e, 3e, puis 1er) lit directement.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        for chemin in (self.morceaux[1], self.morceaux[2], self.morceaux[0]):
            self.cliquer(chemin)
            self.assertEqual(self.lecteur.lues[-1], chemin)
            self.assertIn("Pause", self.texte_bouton())

    def test_clic_apres_lecture_par_bouton_arrete_et_propose_lire(self):
        """
        Rôle :
            playlist ouverte puis « Lire » : un clic sur un autre morceau arrête et propose « Lire ».
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.remplir_tableau()
        self.application.tableau.selection_set(self.morceaux[0])
        self.application.basculer_lecture()
        lues = list(self.lecteur.lues)
        self.cliquer(self.morceaux[1])
        self.assertEqual(self.lecteur.lues, lues)
        self.assertIn("Lire", self.texte_bouton())
        self.assertEqual(self.application.file_lecture, [])
        self.assertEqual(self.application.tableau.selection(), (self.morceaux[1],))
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[1])

    def test_double_clic_lit_directement(self):
        """
        Rôle :
            un double-clic sur un morceau le lit tout de suite.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.tableau.identify_row = lambda y: self.morceaux[1]
        self.application.lire_au_double_clic(SimpleNamespace(y=5))
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[1])
        self.assertEqual(self.application.tableau.selection(), (self.morceaux[1],))
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def test_double_clic_sur_un_dossier_ne_lit_pas(self):
        """
        Rôle :
            un double-clic sur une ligne qui n'est pas un fichier ne lance rien.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        dossier = self.remplir_tableau()
        self.application.tableau.identify_row = lambda y: dossier
        self.application.lire_au_double_clic(SimpleNamespace(y=5))
        self.assertEqual(self.lecteur.lues, [])

    def test_ouvrir_une_playlist_arrete_la_lecture_precedente(self):
        """
        Rôle :
            ouvrir une playlist pendant une lecture l'arrête et remet « Lire ».
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.playlist), \
             patch("gui.gui.messagebox"):
            self.application.ouvrir_playlist()
        self.assertEqual(self.application.file_lecture, [])
        self.assertIn("Lire", self.texte_bouton())
        self.assertIn("arrêtée", self.application.label_lecture.cget("text"))
        self.assertEqual(self.commandes_visibles(), (False, False, False))
        self.assertEqual(self.nom(0), "a.mp3")

    def test_ouvrir_une_playlist_puis_lire_un_morceau(self):
        """
        Rôle :
            après l'ouverture d'une playlist, ▶ lit le morceau choisi, pas l'ancienne lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.playlist), \
             patch("gui.gui.messagebox"):
            self.application.ouvrir_playlist()
        self.application.tableau.selection_set(self.morceaux[1])
        self.application.mettre_a_jour_bouton_lire()
        self.assertIn("Lire", self.texte_bouton())
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[1])
        self.assertEqual(self.lecteur.reprises, 0)
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def test_choisir_un_morceau_arrete_la_lecture_precedente(self):
        """
        Rôle :
            « Choisir un morceau » pendant une lecture l'arrête.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.morceaux[0]):
            self.application.choisir_morceau()
        self.assertEqual(self.application.file_lecture, [])
        self.assertIn("Lire", self.texte_bouton())

    def test_choisir_un_dossier_arrete_la_lecture_precedente(self):
        """
        Rôle :
            « Choisir un dossier » pendant une lecture l'arrête.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        with patch("gui.gui.filedialog.askdirectory", return_value=self._tmp.name):
            self.application.choisir_dossier()
        self.assertEqual(self.application.file_lecture, [])
        self.assertIn("Lire", self.texte_bouton())

    def test_pause(self):
        """
        Rôle :
            pause puis reprise sont comptées par le lecteur.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.application.basculer_lecture()
        self.assertEqual((self.lecteur.pauses, self.lecteur.reprises), (1, 1))

    def test_pause_et_reprise(self):
        """
        Rôle :
            le bouton ▶/pause met en pause puis reprend, avec le texte qui change.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.pauses, 1)
        self.assertIn("Reprendre", self.application.bouton_lire.cget("text"))
        self.assertIn("en pause", self.application.label_lecture.cget("text"))
        self.application.basculer_lecture()
        self.assertEqual(self.lecteur.reprises, 1)
        self.assertIn("Pause", self.application.bouton_lire.cget("text"))
        self.assertNotIn("en pause", self.application.label_lecture.cget("text"))

    def test_enchainement_automatique_suit_a_l_ecran(self):
        """
        Rôle :
            quand le morceau finit, le suivant est joué, marqué et sélectionné.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.finir_morceau()
        self.assertEqual(self.lecteur.lues, self.morceaux[:2])
        self.assertEqual(self.application.tableau.selection(), (self.morceaux[1],))
        self.assertEqual(self.nom(0), "a.mp3")
        self.assertEqual(self.nom(1), "▶ b.mp3")
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def test_pas_d_enchainement_trop_rapide(self):
        """
        Rôle :
            un silence très bref (moins de 3 vérifications) ne change pas de morceau.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.finir_morceau(verifications=2)
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_pas_d_enchainement_pendant_la_pause(self):
        """
        Rôle :
            en pause, le silence du lecteur ne lance pas le morceau suivant.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.lecteur.en_cours = False
        for _ in range(5):
            self.application.verifier_lecture()
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_fin_de_playlist(self):
        """
        Rôle :
            après le dernier morceau : « terminée », commandes et marquage retirés.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.finir_morceau()
        self.finir_morceau()
        self.finir_morceau()
        self.assertEqual(self.lecteur.lues, self.morceaux)
        self.assertIn("terminée", self.application.label_lecture.cget("text"))
        self.assertEqual(self.nom(2), "c.mp3")
        self.assertEqual(self.commandes_visibles(), (False, False, False))
        self.assertIn("Lire", self.application.bouton_lire.cget("text"))

    def test_suivant(self):
        """
        Rôle :
            ▶▶ joue la piste suivante, la marque et la sélectionne.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.piste_suivante()
        self.assertEqual(self.lecteur.lues, self.morceaux[:2])
        self.assertEqual(self.application.tableau.selection(), (self.morceaux[1],))
        self.assertEqual(self.nom(0), "a.mp3")
        self.assertEqual(self.nom(1), "▶ b.mp3")
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def test_suivant_sur_la_derniere_piste_sans_effet(self):
        """
        Rôle :
            ▶▶ sur la dernière piste ne relance rien.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        for _ in range(4):
            self.application.piste_suivante()
        self.assertEqual(self.lecteur.lues, self.morceaux)

    def test_precedent_au_debut_d_une_piste_revient_en_arriere(self):
        """
        Rôle :
            ◀◀ en début de piste (moins de 3 s) joue la piste précédente.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.piste_suivante()
        self.lecteur.temps = 1.0
        self.application.piste_precedente()
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[0])
        self.assertEqual(self.nom(0), "▶ a.mp3")
        self.assertEqual(self.nom(1), "b.mp3")

    def test_precedent_apres_3_secondes_relance_la_piste(self):
        """
        Rôle :
            ◀◀ après 3 s relance la piste en cours depuis le début.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.piste_suivante()
        self.lecteur.temps = 30.0
        self.application.piste_precedente()
        self.assertEqual(self.lecteur.lues[-1], self.morceaux[1])
        self.assertIn("(2/3)", self.application.label_lecture.cget("text"))

    def test_precedent_sur_la_premiere_piste_la_relance(self):
        """
        Rôle :
            ◀◀ sur la 1re piste la relance depuis le début.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.piste_precedente()
        self.assertEqual(self.lecteur.lues, [self.morceaux[0], self.morceaux[0]])

    def test_progression_mise_a_jour(self):
        """
        Rôle :
            pendant la lecture, le curseur et le temps suivent la position.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.lecteur.temps = 65.0
        self.application.verifier_lecture()
        self.assertEqual(self.application.curseur_position.get(), 65.0)
        self.assertEqual(self.application.label_ecoule.cget("text"), "1:05")

    def test_progression_figee_pendant_que_l_on_tient_le_curseur(self):
        """
        Rôle :
            le curseur tenu par l'utilisateur n'est pas déplacé automatiquement.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.curseur_position.set(10)
        self.application.debut_glisse(None)
        self.lecteur.temps = 65.0
        self.application.verifier_lecture()
        self.assertEqual(self.application.curseur_position.get(), 10.0)

    def test_deplacement_en_relachant_le_curseur(self):
        """
        Rôle :
            relâcher le curseur à 42 s va à 42 s dans le morceau.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.debut_glisse(None)
        self.application.curseur_position.set(42)
        self.application.fin_glisse(None)
        self.assertEqual(self.lecteur.sauts, [(42.0, 200.0)])
        self.assertFalse(self.application.glisse)
        self.assertEqual(self.application.label_ecoule.cget("text"), "0:42")

    def test_deplacement_pendant_la_pause_reste_en_pause(self):
        """
        Rôle :
            se déplacer pendant la pause remet la pause (la relance l'annulerait).
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.basculer_lecture()
        self.application.aller_a_position(42)
        self.assertEqual(self.lecteur.pauses, 2)
        self.assertTrue(self.application.en_pause)

    def test_deplacement_a_la_fin_passe_au_suivant(self):
        """
        Rôle :
            relâcher le curseur tout à droite joue la piste suivante.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.lecteur.reponse_aller_a = False
        self.application.aller_a_position(200)
        self.assertEqual(self.lecteur.lues, self.morceaux[:2])
        self.assertEqual(self.nom(1), "▶ b.mp3")

    def test_deplacement_a_la_fin_du_dernier_morceau(self):
        """
        Rôle :
            aller à la fin du dernier morceau termine la lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.application.piste_suivante()
        self.application.piste_suivante()
        self.lecteur.reponse_aller_a = False
        self.application.aller_a_position(200)
        self.assertIn("terminée", self.application.label_lecture.cget("text"))
        self.assertEqual(self.commandes_visibles(), (False, False, False))

    def test_deplacement_impossible_affiche_une_erreur(self):
        """
        Rôle :
            si pygame ne sait pas se déplacer, un message est affiché.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.demarrer()
        self.lecteur.erreur_aller_a = RuntimeError("non supporté")
        with patch("gui.gui.messagebox") as mock_message:
            self.application.aller_a_position(42)
        mock_message.showerror.assert_called_once()
        self.assertEqual(self.lecteur.lues, [self.morceaux[0]])

    def test_deplacement_sans_lecture(self):
        """
        Rôle :
            se déplacer sans lecture en cours ne fait rien.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.application.aller_a_position(42)
        self.assertEqual(self.lecteur.sauts, [])

    def test_formater_temps(self):
        """
        Rôle :
            les secondes sont affichées en minutes:secondes.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.assertEqual(MusicGUI.formater_temps(0), "0:00")
        self.assertEqual(MusicGUI.formater_temps(65.9), "1:05")
        self.assertEqual(MusicGUI.formater_temps(3605), "60:05")

    def test_annulation_du_choix(self):
        """
        Rôle :
            annuler le choix du fichier ne lance rien.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        with patch("gui.gui.filedialog.askopenfilename", return_value=""):
            self.application.lire_playlist_audio()
        self.assertEqual(self.lecteur.lues, [])
        self.assertEqual(self.commandes_visibles(), (False, False, False))

    def test_playlist_sans_fichier_lisible(self):
        """
        Rôle :
            si tous les fichiers ont disparu, un avertissement est affiché.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        for chemin in self.morceaux:
            os.remove(chemin)
        with patch("gui.gui.filedialog.askopenfilename", return_value=self.playlist), \
             patch("gui.gui.messagebox") as mock_message:
            self.application.lire_playlist_audio()
        self.assertEqual(self.lecteur.lues, [])
        self.assertEqual(mock_message.showwarning.call_count, 2)

    def test_titre_de_la_fenetre(self):
        """
        Rôle :
            la fenêtre porte le nom PyTunes.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.assertIn("PyTunes", self.fenetre.title())


if __name__ == "__main__":
    unittest.main()
