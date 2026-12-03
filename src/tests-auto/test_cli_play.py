"""
test_cli_play.py

Nom : test_cli_play.py
Role : Vérifier que l'option -p de cli.py joue un morceau MP3/FLAC ou une
       playlist .xspf, attend la fin de la lecture, s'arrête proprement en cas d'interruption
       et signale les erreurs (fichier absent, illisible, carte son
       indisponible). Les tests utilisent un faux lecteur audio : aucun son
       n'est joué.
Auteur : LAIFAOUI Ines
Version : 1.0 - 30/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_cli_play -v
            (depuis le dossier src/tests-auto)
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cli")
)

import outils_audio
import cli


class FauxLecteur:
    """
    Rôle :
        Remplacer LecteurAudio dans les tests : mémorise ce qu'on lui
        demande et simule un morceau qui dure un nombre fixé de
        vérifications.

    Attributs :
        morceaux (list[str]) : chemins des morceaux lancés.
        playlists (list[str]) : chemins des playlists lancées.
        ferme (bool) : True une fois fermer() appelé.
        tours (int) : nombre de vérifications avant la fin du morceau.
        erreur_lecture (Exception ou None) : erreur à lever au lancement.

    Prototypes des méthodes :
        __init__(self, tours=2, erreur_lecture=None)
        lire_morceau(self, chemin)
        lire_playlist(self, chemin)
        est_en_lecture(self) -> bool
        morceau_suivant(self) -> bool
        fermer(self)
    """

    def __init__(self, tours=2, erreur_lecture=None):
        """
        Rôle :
            Créer un faux lecteur qui « joue » un nombre de tours donné.
        Arguments :
            tours (int) : nombre d'interrogations avant la fin de la lecture.
            erreur_lecture (Exception ou None) : erreur levée au lancement.
        Valeur renvoyée :
            Aucune.
        """
        self.morceaux = []
        self.playlists = []
        self.ferme = False
        self.tours = tours
        self.restant = 0
        self.erreur_lecture = erreur_lecture

    def lire_morceau(self, chemin):
        """
        Rôle :
            Mémoriser le morceau demandé (ou lever l'erreur prévue).
        Arguments :
            chemin (str) : fichier à lire.
        Valeur renvoyée :
            Aucune.
        """
        if self.erreur_lecture:
            raise self.erreur_lecture
        self.morceaux.append(chemin)
        self.restant = self.tours

    def lire_playlist(self, chemin):
        """
        Rôle :
            Mémoriser la playlist demandée (ou lever l'erreur prévue).
        Arguments :
            chemin (str) : fichier .xspf à lire.
        Valeur renvoyée :
            Aucune.
        """
        if self.erreur_lecture:
            raise self.erreur_lecture
        self.playlists.append(chemin)
        self.restant = self.tours

    def est_en_lecture(self):
        """
        Rôle :
            Indiquer si la lecture continue (un tour de moins à chaque appel).
        Arguments :
            Aucun.
        Valeur renvoyée :
            bool : True tant qu'il reste des tours.
        """
        self.restant -= 1
        return self.restant >= 0

    def morceau_suivant(self):
        """
        Rôle :
            Passer au morceau suivant de la playlist simulée.
        Arguments :
            Aucun.
        Valeur renvoyée :
            bool : True si la lecture continue.
        """
        return self.est_en_lecture()

    def fermer(self):
        """
        Rôle :
            Noter que le lecteur a été fermé.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.ferme = True


def lancer(chemin, lecteur=None, creer=None, attendre=lambda secondes: None):
    """
    Rôle :
        Exécuter cli.lire_en_console en récupérant stdout et stderr.

    Arguments :
        chemin (str) : fichier à jouer.
        lecteur (FauxLecteur ou None) : lecteur renvoyé par la fabrique.
        creer (fonction ou None) : fabrique de lecteur personnalisée.
        attendre (fonction) : fonction d'attente simulée.

    Valeur renvoyée :
        tuple : (code (int), stdout (str), stderr (str)).
    """
    sortie, erreur = io.StringIO(), io.StringIO()
    if creer is None:
        creer = lambda: lecteur
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreur):
        code = cli.lire_en_console(chemin, creer, attendre, lambda: "")
    return code, sortie.getvalue(), erreur.getvalue()


class TestLectureConsole(unittest.TestCase):
    """
    Rôle :
        Regrouper les tests de cli.lire_en_console et de l'option -p.

    Attributs :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire.
        mp3 (str) : un MP3 de test avec ses tags.

    Prototypes des méthodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Rôle :
            Créer un fichier MP3 de test dans un dossier temporaire.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.mp3 = os.path.join(self._tmp.name, "a.mp3")
        outils_audio.creer_mp3(self.mp3, "Titre A", "Artiste A", "Album A")

    def tearDown(self):
        """
        Rôle :
            Supprimer le dossier temporaire.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self._tmp.cleanup()

    def test_morceau_joue_jusqu_a_la_fin(self):
        """
        Rôle :
            le morceau est lancé, son titre affiché, le lecteur fermé.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur()
        code, sortie, _ = lancer(self.mp3, lecteur)
        self.assertEqual(code, 0)
        self.assertEqual(lecteur.morceaux, [self.mp3])
        self.assertIn("Titre A", sortie)
        self.assertIn("Artiste A", sortie)
        self.assertIn("Lecture terminée", sortie)
        self.assertTrue(lecteur.ferme)

    def test_attente_pendant_la_lecture(self):
        """
        Rôle :
            le programme attend tant que le morceau est en cours.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(tours=3)
        attentes = []
        lancer(self.mp3, lecteur, attendre=attentes.append)
        self.assertEqual(len(attentes), 3)

    def test_fichier_inexistant(self):
        """
        Rôle :
            un fichier absent donne une erreur sans créer de lecteur.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        appels = []
        code, _, erreur = lancer("absent.mp3", creer=lambda: appels.append(1))
        self.assertEqual(code, 1)
        self.assertIn("n'existe pas", erreur)
        self.assertEqual(appels, [])

    def test_fichier_corrompu(self):
        """
        Rôle :
            un faux MP3 est refusé avant toute lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        faux = os.path.join(self._tmp.name, "faux.mp3")
        with open(faux, "w") as fichier:
            fichier.write("pas de la musique")
        lecteur = FauxLecteur()
        code, _, erreur = lancer(faux, lecteur)
        self.assertEqual(code, 1)
        self.assertIn("Erreur", erreur)
        self.assertEqual(lecteur.morceaux, [])

    def test_format_non_pris_en_charge(self):
        """
        Rôle :
            un fichier .txt est refusé avec un message d'erreur.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        texte = os.path.join(self._tmp.name, "notes.txt")
        with open(texte, "w") as fichier:
            fichier.write("bonjour")
        code, _, erreur = lancer(texte, FauxLecteur())
        self.assertEqual(code, 1)
        self.assertIn("Erreur", erreur)

    def test_ctrl_c_arrete_proprement(self):
        """
        Rôle :
            Ctrl+C interrompt la lecture, ferme le lecteur, code 0.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(tours=10)

        def interrompre(secondes):
            """
            Rôle :
                Simuler un Ctrl+C pendant l'attente.
            Arguments :
                secondes (float) : durée d'attente demandée (ignorée).
            Valeur renvoyée :
                Aucune (lève KeyboardInterrupt).
            """
            raise KeyboardInterrupt

        code, sortie, _ = lancer(self.mp3, lecteur, attendre=interrompre)
        self.assertEqual(code, 0)
        self.assertIn("interrompue", sortie)
        self.assertTrue(lecteur.ferme)

    def test_carte_son_indisponible(self):
        """
        Rôle :
            une erreur à la création du lecteur est signalée.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        def echouer():
            """
            Rôle :
                Simuler l'absence de carte son.
            Arguments :
                Aucun.
            Valeur renvoyée :
                Aucune (lève RuntimeError).
            """
            raise RuntimeError("pas de carte son")

        code, _, erreur = lancer(self.mp3, creer=echouer)
        self.assertEqual(code, 1)
        self.assertIn("pas de carte son", erreur)

    def test_erreur_au_lancement_ferme_le_lecteur(self):
        """
        Rôle :
            si le lancement échoue, l'erreur est affichée et le lecteur fermé.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(erreur_lecture=ValueError("Format musical non pris en charge."))
        code, _, erreur = lancer(self.mp3, lecteur)
        self.assertEqual(code, 1)
        self.assertIn("non pris en charge", erreur)
        self.assertTrue(lecteur.ferme)

    def test_playlist_xspf(self):
        """
        Rôle :
            un fichier .xspf est joué comme une playlist.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        playlist = os.path.join(self._tmp.name, "liste.xspf")
        with open(playlist, "w") as fichier:
            fichier.write("<playlist/>")
        lecteur = FauxLecteur()
        code, sortie, _ = lancer(playlist, lecteur)
        self.assertEqual(code, 0)
        self.assertEqual(lecteur.playlists, [playlist])
        self.assertEqual(lecteur.morceaux, [])
        self.assertIn("playlist", sortie)
        self.assertTrue(lecteur.ferme)

    def test_main_route_vers_la_lecture(self):
        """
        Rôle :
            main -p appelle lire_en_console avec le fichier donné.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        # noinspection unresolved-references
        with patch("cli.lire_en_console", return_value=0) as faux:
            self.assertEqual(cli.main(["-p", self.mp3]), 0)
        faux.assert_called_once_with(self.mp3)

    def test_p_et_f_sont_exclusifs(self):
        """
        Rôle :
            -p ne se combine pas avec -f.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as contexte:
                cli.main(["-p", self.mp3, "-f", self.mp3])
        self.assertEqual(contexte.exception.code, 2)

    def test_p_avec_o_refuse(self):
        """
        Rôle :
            -o n'a de sens qu'avec -d.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as contexte:
                cli.main(["-p", self.mp3, "-o", "liste.xspf"])
        self.assertEqual(contexte.exception.code, 2)

    def test_p_avec_infos_refuse(self):
        """
        Rôle :
            -i ne s'utilise qu'avec -f.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as contexte:
                cli.main(["-p", self.mp3, "-i"])
        self.assertEqual(contexte.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
