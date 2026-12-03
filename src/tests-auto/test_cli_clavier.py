"""
test_cli_clavier.py

Nom : test_cli_clavier.py
Role : tests des touches du mode console (-p) : p met en pause, r reprend,
       s arrête la lecture, sans Ctrl+C. Utilise un faux lecteur et des
       touches simulées (ni son, ni clavier).
Auteur : SIMYA Meriem
Version : 1.0 - 03/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_cli_clavier.py
            (depuis le dossier src/tests-auto)
"""

import contextlib
import io
import os
import sys
import unittest

sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cli")
)

import cli


class FauxLecteur:
    """
    Rôle :
        Remplacer LecteurAudio : mémorise les appels et simule une lecture
        qui dure un nombre fixé de vérifications. Comme pygame, il signale
        « plus de lecture » pendant la pause.

    Attributs :
        tours (int) : vérifications restantes avant la fin du morceau.
        en_pause (bool) : True entre mettre_en_pause et reprendre.
        appels (list[str]) : noms des méthodes appelées, dans l'ordre.

    Prototypes des méthodes :
        __init__(self, tours)
        est_en_lecture(self) -> bool
        mettre_en_pause(self)
        reprendre(self)
        arreter(self)
    """

    def __init__(self, tours):
        """
        Rôle :
            Créer le faux lecteur.
        Arguments :
            tours (int) : vérifications avant la fin du morceau.
        Valeur renvoyée :
            Aucune.
        """
        self.tours = tours
        self.en_pause = False
        self.appels = []

    def est_en_lecture(self):
        """
        Rôle :
            Dire si la lecture continue (faux pendant la pause).
        Arguments :
            Aucun.
        Valeur renvoyée :
            bool : True tant qu'il reste des tours et hors pause.
        """
        if self.en_pause:
            return False
        self.tours -= 1
        return self.tours >= 0

    def mettre_en_pause(self):
        """
        Rôle :
            Noter la pause.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.appels.append("pause")
        self.en_pause = True

    def reprendre(self):
        """
        Rôle :
            Noter la reprise.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.appels.append("reprendre")
        self.en_pause = False

    def arreter(self):
        """
        Rôle :
            Noter l'arrêt.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.appels.append("arreter")


def piloter(lecteur, touches):
    """
    Rôle :
        Lancer cli.piloter_lecture avec une suite de touches simulées
        (une par tour, puis "" quand la liste est vide).

    Arguments :
        lecteur (FauxLecteur) : lecteur simulé.
        touches (list[str]) : touches « tapées », dans l'ordre.

    Valeur renvoyée :
        str : ce qui a été affiché.
    """
    suite = iter(touches)
    sortie = io.StringIO()
    with contextlib.redirect_stdout(sortie):
        cli.piloter_lecture(lecteur, lecteur.est_en_lecture,
                            lambda secondes: None,
                            lambda: next(suite, ""))
    return sortie.getvalue()


class TestToucheClavier(unittest.TestCase):
    """
    Rôle :
        Tester les touches p, r et s de cli.piloter_lecture.

    Attributs :
        Aucun.

    Prototypes des méthodes :
        test_sans_touche_jusqu_a_la_fin(self)
        test_pause_puis_reprise(self)
        test_stop(self)
        test_touche_inconnue_ignoree(self)
        test_stop_pendant_la_pause(self)
        test_reprise_sans_pause_ignoree(self)
    """

    def test_sans_touche_jusqu_a_la_fin(self):
        """
        Rôle :
            Sans touche, la lecture va jusqu'à la fin.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(3)
        sortie = piloter(lecteur, [])
        self.assertIn("terminée", sortie)
        self.assertEqual(lecteur.appels, [])

    def test_pause_puis_reprise(self):
        """
        Rôle :
            p met en pause (la fin n'est pas déclarée), r reprend et la
            lecture finit normalement.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(5)
        sortie = piloter(lecteur, ["", "p", "", "", "", "r"])
        self.assertEqual(lecteur.appels, ["pause", "reprendre"])
        self.assertIn("Pause", sortie)
        self.assertIn("reprise", sortie)
        self.assertIn("terminée", sortie)

    def test_stop(self):
        """
        Rôle :
            s arrête la lecture avant la fin.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(50)
        sortie = piloter(lecteur, ["", "s"])
        self.assertEqual(lecteur.appels, ["arreter"])
        self.assertIn("arrêtée", sortie)
        self.assertNotIn("terminée", sortie)

    def test_touche_inconnue_ignoree(self):
        """
        Rôle :
            Une touche inconnue ne change rien.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(2)
        piloter(lecteur, ["x", "z"])
        self.assertEqual(lecteur.appels, [])

    def test_stop_pendant_la_pause(self):
        """
        Rôle :
            On peut arrêter la lecture alors qu'elle est en pause.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(50)
        piloter(lecteur, ["p", "s"])
        self.assertEqual(lecteur.appels, ["pause", "arreter"])

    def test_reprise_sans_pause_ignoree(self):
        """
        Rôle :
            r sans pause préalable n'appelle pas reprendre.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        lecteur = FauxLecteur(2)
        piloter(lecteur, ["r"])
        self.assertNotIn("reprendre", lecteur.appels)


if __name__ == "__main__":
    unittest.main()
