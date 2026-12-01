"""
test_lecteur_avancer.py

Nom : test_lecteur_avancer.py
Role : Vérifier la position de lecture, le déplacement dans un morceau, la
       pause et la reprise de LecteurAudio (library/lecteur_audio.py). Le
       module pygame est simulé avec unittest.mock : aucun son n'est joué.
Auteur : LAIFAOUI Ines
Version : 1.1 - 30/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_lecteur_avancer -v
            (depuis le dossier src/tests-auto)
"""

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from library.lecteur_audio import LecteurAudio


class TestPositionEtCommandes(unittest.TestCase):
    """
    Rôle :
        Regrouper les tests de position, aller_a, mettre_en_pause et
        reprendre.

    Attributs :
        patcher (mock._patch) : remplace pygame dans lecteur_audio.
        pygame (MagicMock) : le faux pygame.
        lecteur (LecteurAudio) : le lecteur testé.

    Prototypes des méthodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Rôle :
            Remplacer pygame par un faux module et créer le lecteur.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.patcher = patch("library.lecteur_audio.pygame")
        self.pygame = self.patcher.start()
        self.lecteur = LecteurAudio()

    def tearDown(self):
        """
        Rôle :
            Rétablir le vrai module pygame.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.patcher.stop()

    def test_position_au_debut(self):
        """
        Rôle :
            sans décalage, la position est le temps écoulé.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.pygame.mixer.music.get_pos.return_value = 4500
        self.assertEqual(self.lecteur.position(), 4.5)

    def test_position_quand_rien_ne_joue(self):
        """
        Rôle :
            get_pos() = -1 (rien ne joue) donne la position 0.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.pygame.mixer.music.get_pos.return_value = -1
        self.assertEqual(self.lecteur.position(), 0.0)

    def test_aller_a_relance_a_la_position(self):
        """
        Rôle :
            aller à 42 s relance la lecture à 42 s.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.assertTrue(self.lecteur.aller_a(42, duree=200))
        self.pygame.mixer.music.play.assert_called_once_with(start=42.0)

    def test_position_apres_un_deplacement(self):
        """
        Rôle :
            après un déplacement, la position tient compte du décalage.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.lecteur.aller_a(42, duree=200)
        self.pygame.mixer.music.get_pos.return_value = 3000
        self.assertEqual(self.lecteur.position(), 45.0)

    def test_aller_a_la_fin_ou_au_dela(self):
        """
        Rôle :
            une position à la fin ou au-delà renvoie False sans rien relancer.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.assertFalse(self.lecteur.aller_a(200, duree=200))
        self.assertFalse(self.lecteur.aller_a(250, duree=200))
        self.pygame.mixer.music.play.assert_not_called()

    def test_aller_a_sans_duree_connue(self):
        """
        Rôle :
            sans durée, le déplacement est tenté.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.assertTrue(self.lecteur.aller_a(30))
        self.pygame.mixer.music.play.assert_called_once_with(start=30.0)

    def test_aller_a_negatif_ramene_a_zero(self):
        """
        Rôle :
            une position négative est ramenée à 0.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.lecteur.aller_a(-5, duree=200)
        self.pygame.mixer.music.play.assert_called_once_with(start=0.0)

    def test_nouveau_morceau_remet_le_decalage_a_zero(self):
        """
        Rôle :
            lire un nouveau morceau annule le décalage d'un déplacement.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.lecteur.aller_a(42, duree=200)
        # noinspection unresolved-references
        with patch("library.lecteur_audio.os.path.isfile", return_value=True):
            self.lecteur.lire_morceau("autre.mp3")
        self.pygame.mixer.music.get_pos.return_value = 3000
        self.assertEqual(self.lecteur.position(), 3.0)

    def test_pause(self):
        """
        Rôle :
            mettre_en_pause met la musique en pause.y
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.lecteur.mettre_en_pause()
        self.pygame.mixer.music.pause.assert_called_once_with()

    def test_reprise(self):
        """
        Rôle :
            reprendre relance la musique mise en pause.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.lecteur.reprendre()
        self.pygame.mixer.music.unpause.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
