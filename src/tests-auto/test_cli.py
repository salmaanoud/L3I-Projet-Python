"""
test_cli.py

Nom : test_cli.py
Role : tests automatiques du mode console (src/cli/cli.py) : format de
       la durée, options de la ligne de commande, option -f (affichage et
       modification des tags avec --title, --artist, --album) et option
       -d / -o (dossier et playlist XSPF).
Auteur : SIMYA Meriem
Version : 1.1 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_cli -v
            (depuis le dossier src/tests-auto)
"""

import contextlib
import io
import os
import tempfile
import unittest

import outils_audio
import cli
from library.metadata import extract_metadata


def lancer(*arguments):
    """
    Role : execute cli.main avec ces arguments et récupère ce qu'il affiche.

    Arguments :
        *arguments (str) : les arguments de la ligne de commande

    Valeur renvoyee :
        tuple : (code de sortie (int), texte de stdout (str), texte de stderr (str))
    """
    sortie, erreur = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(erreur):
        try:
            code = cli.main(list(arguments))
        except SystemExit as quitter:
            code = quitter.code
    return code, sortie.getvalue(), erreur.getvalue()


class TestFormatDuree(unittest.TestCase):

    """
    Role : regroupe les tests de la fonction format_duree (mise en forme
    d'une durée en mm:ss).

    Prototypes des methodes :
        test_*(self) : un test par cas de durée
    """

    def test_zero(self):
        """
        Role : verifie qu'une durée nulle donne 00:00.

        Arguments :
            self (TestFormatDuree) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(cli.format_duree(0), "00:00")

    def test_moins_d_une_minute(self):
        """
        Role : verifie l'affichage d'une durée de quelques secondes.

        Arguments :
            self (TestFormatDuree) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(cli.format_duree(5), "00:05")

    def test_minutes_et_secondes(self):
        """
        Role : verifie l'affichage d'une durée en minutes et secondes.

        Arguments :
            self (TestFormatDuree) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(cli.format_duree(125), "02:05")

    def test_arrondi_a_la_seconde(self):
        """
        Role : verifie que la durée est arrondie à la seconde la plus proche.

        Arguments :
            self (TestFormatDuree) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(cli.format_duree(59.6), "01:00")
        self.assertEqual(cli.format_duree(61.2), "01:01")

    def test_plus_d_une_heure(self):
        """
        Role : verifie que les minutes continuent à compter au-delà de 60.

        Arguments :
            self (TestFormatDuree) : instance de test

        Valeur renvoyee :
            None
        """
        self.assertEqual(cli.format_duree(3725), "62:05")


class TestCliOptions(unittest.TestCase):
    """
    Role : regroupe les tests de la ligne de commande : options manquantes,
    exclusives ou inconnues.

    Prototypes des methodes :
        test_*(self) : un test par comportement vérifié
    """

    def test_aucun_parametre(self):
        """
        Role : verifie qu'un appel sans paramètre est refusé et propose -h.

        Arguments :
            self (TestCliOptions) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, erreur = lancer()
        self.assertEqual(code, 2)
        self.assertIn("-h", erreur)

    def test_aide(self):
        """
        Role : verifie que -h affiche l'aide et quitte avec le code 0.

        Arguments :
            self (TestCliOptions) : instance de test

        Valeur renvoyee :
            None
        """
        code, sortie, _ = lancer("-h")
        self.assertEqual(code, 0)
        for option in ("-f", "-d", "-o", "-h"):
            self.assertIn(option, sortie)

    def test_f_et_d_sont_exclusifs(self):
        """
        Role : verifie que -f et -d ne peuvent pas être utilisés ensemble.

        Arguments :
            self (TestCliOptions) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, _ = lancer("-f", "a.mp3", "-d", ".")
        self.assertEqual(code, 2)

    def test_o_sans_d(self):
        """
        Role : verifie que -o est refusé quand -d n'est pas donné.

        Arguments :
            self (TestCliOptions) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, erreur = lancer("-f", "a.mp3", "-o", "p.xspf")
        self.assertEqual(code, 2)
        self.assertIn("-o", erreur)

    def test_option_inconnue(self):
        """
        Role : verifie qu'une option inconnue est refusée.

        Arguments :
            self (TestCliOptions) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, _ = lancer("-z")
        self.assertEqual(code, 2)


class TestCliFichier(unittest.TestCase):

    """
    Role : regroupe les tests de l'option -f (affichage des métadonnées
    d'un fichier). Chaque test travaille dans un dossier temporaire.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : cree le dossier temporaire du test.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name

    def tearDown(self):
        """
        Role : supprime le dossier temporaire du test.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp.cleanup()

    def test_mp3_valide(self):
        """
        Role : verifie l'affichage des métadonnées d'un MP3 valide.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(
            os.path.join(self.dossier, "a.mp3"), "Mon titre", "Mon artiste", "Mon album")
        code, sortie, erreur = lancer("-f", chemin)
        self.assertEqual(code, 0)
        self.assertEqual(erreur, "")
        self.assertIn("MP3", sortie)
        self.assertIn("Mon titre", sortie)
        self.assertIn("Mon artiste", sortie)
        self.assertIn("Mon album", sortie)
        self.assertIn("00:01", sortie)

    def test_flac_valide(self):
        """
        Role : verifie l'affichage des métadonnées d'un FLAC valide.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(
            os.path.join(self.dossier, "a.flac"), "Titre FLAC", "Artiste FLAC", "Album FLAC")
        code, sortie, _ = lancer("-f", chemin)
        self.assertEqual(code, 0)
        self.assertIn("FLAC", sortie)
        self.assertIn("Titre FLAC", sortie)

    def test_tags_absents_affiche_inconnu(self):
        """
        Role : verifie que les tags absents s'affichent comme (inconnu).

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(os.path.join(self.dossier, "nu.mp3"))
        code, sortie, _ = lancer("-f", chemin)
        self.assertEqual(code, 0)
        self.assertEqual(sortie.count("(inconnu)"), 3)

    def test_fichier_inexistant(self):
        """
        Role : verifie le message d'erreur pour un fichier inexistant.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        code, sortie, erreur = lancer("-f", os.path.join(self.dossier, "absent.mp3"))
        self.assertEqual(code, 1)
        self.assertEqual(sortie, "")
        self.assertIn("n'existe pas", erreur)

    def test_format_non_supporte(self):
        """
        Role : verifie le message d'erreur pour un format non supporté.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = os.path.join(self.dossier, "notes.txt")
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write("texte")
        code, _, erreur = lancer("-f", chemin)
        self.assertEqual(code, 1)
        self.assertIn("Erreur", erreur)

    def test_fichier_corrompu(self):
        """
        Role : verifie le message d'erreur pour un fichier corrompu.

        Arguments :
            self (TestCliFichier) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = os.path.join(self.dossier, "faux.mp3")
        with open(chemin, "wb") as fichier:
            fichier.write(b"pas un vrai mp3")
        code, _, erreur = lancer("-f", chemin)
        self.assertEqual(code, 1)
        self.assertIn("Erreur", erreur)


class TestCliDossier(unittest.TestCase):

    """
    Role : regroupe les tests de l'option -d (analyse d'un dossier) et de
    -o (génération d'une playlist XSPF).

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : cree un dossier temporaire contenant des fichiers musicaux,
        dans le dossier et dans un sous-dossier.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name
        sous_dossier = os.path.join(self.dossier, "album")
        os.mkdir(sous_dossier)
        outils_audio.creer_mp3(
            os.path.join(self.dossier, "a.mp3"), "Titre A", "Artiste A", "Album A")
        outils_audio.creer_flac(
            os.path.join(sous_dossier, "b.flac"), "Titre B", "Artiste B", "Album B")
        # Un fichier qui n'est pas de la musique doit être ignoré.
        with open(os.path.join(self.dossier, "notes.txt"), "w", encoding="utf-8") as f:
            f.write("texte")

    def tearDown(self):
        """
        Role : supprime le dossier temporaire du test.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp.cleanup()

    def test_explore_recursivement(self):
        """
        Role : verifie que les sous-dossiers sont explorés.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        code, sortie, erreur = lancer("-d", self.dossier)
        self.assertEqual(code, 0)
        self.assertEqual(erreur, "")
        self.assertIn("Titre A", sortie)
        self.assertIn("Titre B", sortie)
        self.assertEqual(sortie.count("--- Morceau"), 2)

    def test_dossier_inexistant(self):
        """
        Role : verifie le message d'erreur pour un dossier inexistant.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, erreur = lancer("-d", os.path.join(self.dossier, "absent"))
        self.assertEqual(code, 1)
        self.assertIn("n'existe pas", erreur)

    def test_dossier_vide(self):
        """
        Role : verifie le comportement sur un dossier sans fichier musical.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        with tempfile.TemporaryDirectory() as vide:
            code, sortie, _ = lancer("-d", vide)
        self.assertEqual(code, 0)
        self.assertEqual(sortie.count("--- Morceau"), 0)

    def test_sans_o_ne_cree_pas_de_playlist(self):
        """
        Role : verifie qu'aucune playlist n'est créée sans -o.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        lancer("-d", self.dossier)
        self.assertFalse(
            [n for n in os.listdir(self.dossier) if n.endswith(".xspf")])

    def test_o_genere_une_playlist_xspf(self):
        """
        Role : verifie que -o crée un fichier XSPF valide.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        sortie_xspf = os.path.join(self.dossier, "playlist.xspf")
        code, sortie, _ = lancer("-d", self.dossier, "-o", sortie_xspf)
        self.assertEqual(code, 0)
        self.assertIn("playlist.xspf", sortie)
        self.assertTrue(os.path.isfile(sortie_xspf))
        with open(sortie_xspf, encoding="utf-8") as fichier:
            contenu = fichier.read()
        self.assertIn("Titre A", contenu)
        self.assertIn("Titre B", contenu)

    def test_fichier_corrompu_est_ignore_sans_planter(self):
        # Signature MP3 valide (« ID3 ») mais contenu inutilisable : il passe
        # l'exploration mais l'extraction échoue, le dossier doit quand même
        # être traité.
        """
        Role : verifie qu'un fichier corrompu est ignoré sans arrêter l'analyse.

        Arguments :
            self (TestCliDossier) : instance de test

        Valeur renvoyee :
            None
        """
        faux = os.path.join(self.dossier, "casse.mp3")
        with open(faux, "wb") as fichier:
            fichier.write(b"ID3" + b"\xff" * 50)
        code, sortie, erreur = lancer("-d", self.dossier)
        self.assertEqual(code, 0)
        self.assertIn("Ignoré", erreur)
        self.assertIn("casse.mp3", erreur)
        self.assertIn("Titre A", sortie)
        self.assertIn("Titre B", sortie)


class TestCliTags(unittest.TestCase):
    """
    Role : regroupe les tests de la modification des tags : option -f avec
    --title, --artist et --album. Chaque test travaille dans un dossier
    temporaire.

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier

    Prototypes des methodes :
        setUp(self)
        tearDown(self)
        chemin(self, nom)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : cree le dossier temporaire du test.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name

    def tearDown(self):
        """
        Role : supprime le dossier temporaire du test.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp.cleanup()

    def chemin(self, nom):
        """
        Role : construit le chemin d'un fichier du dossier temporaire.

        Arguments :
            self (TestCliTags) : instance de test
            nom (str) : nom du fichier

        Valeur renvoyee :
            str : chemin complet du fichier
        """
        return os.path.join(self.dossier, nom)

    def test_title_modifie_le_titre_et_affiche_le_resultat(self):
        """
        Role : verifie que --title change le titre, affiche le résultat et laisse les autres tags.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Ancien", "Artiste", "Album")
        code, sortie, erreur = lancer("-f", chemin, "--title", "Nouveau titre")
        self.assertEqual(code, 0)
        self.assertEqual(erreur, "")
        self.assertIn("Tags enregistrés", sortie)
        self.assertIn("Nouveau titre", sortie)
        track = extract_metadata(chemin)
        self.assertEqual(track.title, "Nouveau titre")
        self.assertEqual(track.artist, "Artiste")
        self.assertEqual(track.album, "Album")

    def test_les_trois_options_ensemble(self):
        """
        Role : verifie que les trois options peuvent être données en même temps.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"))
        code, _, _ = lancer("-f", chemin, "--title", "T", "--artist", "A", "--album", "B")
        self.assertEqual(code, 0)
        track = extract_metadata(chemin)
        self.assertEqual((track.title, track.artist, track.album), ("T", "A", "B"))

    def test_flac(self):
        """
        Role : verifie la modification des tags d'un fichier FLAC.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(self.chemin("a.flac"), "Ancien")
        code, sortie, _ = lancer("-f", chemin, "--album", "Nouvel album")
        self.assertEqual(code, 0)
        self.assertIn("FLAC", sortie)
        self.assertEqual(extract_metadata(chemin).album, "Nouvel album")
        self.assertEqual(extract_metadata(chemin).title, "Ancien")

    def test_chaine_vide_efface_le_tag(self):
        """
        Role : verifie qu'une valeur vide efface le tag.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre", "Artiste", "Album")
        code, sortie, _ = lancer("-f", chemin, "--artist", "")
        self.assertEqual(code, 0)
        self.assertEqual(sortie.count("(inconnu)"), 1)
        self.assertEqual(extract_metadata(chemin).artist, "")

    def test_sans_option_de_tags_le_fichier_n_est_pas_modifie(self):
        """
        Role : verifie que -f seul ne modifie pas le fichier.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        with open(chemin, "rb") as fichier:
            avant = fichier.read()
        lancer("-f", chemin)
        with open(chemin, "rb") as fichier:
            apres = fichier.read()
        self.assertEqual(avant, apres)

    def test_fichier_inexistant(self):
        """
        Role : verifie l'erreur (code 1) pour un fichier inexistant.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        code, sortie, erreur = lancer("-f", self.chemin("absent.mp3"), "--title", "x")
        self.assertEqual(code, 1)
        self.assertEqual(sortie, "")
        self.assertIn("n'existe pas", erreur)

    def test_format_non_supporte(self):
        """
        Role : verifie l'erreur (code 1) pour un format non supporté.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("notes.txt")
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write("texte")
        code, _, erreur = lancer("-f", chemin, "--title", "x")
        self.assertEqual(code, 1)
        self.assertIn("Erreur", erreur)

    def test_fichier_corrompu(self):
        """
        Role : verifie l'erreur (code 1) pour un fichier corrompu.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("faux.mp3")
        with open(chemin, "wb") as fichier:
            fichier.write(b"pas un vrai mp3")
        code, _, erreur = lancer("-f", chemin, "--title", "x")
        self.assertEqual(code, 1)
        self.assertIn("Erreur", erreur)

    def test_tags_avec_d_refuse(self):
        """
        Role : verifie que les options de tags sont refusées avec -d.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, erreur = lancer("-d", self.dossier, "--title", "x")
        self.assertEqual(code, 2)
        self.assertIn("-f", erreur)

    def test_tags_sans_f_refuse(self):
        """
        Role : verifie que les options de tags sont refusées sans -f.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, erreur = lancer("--artist", "x")
        self.assertEqual(code, 2)
        self.assertIn("-h", erreur)

    def test_option_sans_valeur_refusee(self):
        """
        Role : verifie qu'une option de tag sans valeur est refusée.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        code, _, _ = lancer("-f", "a.mp3", "--title")
        self.assertEqual(code, 2)

    def test_forme_avec_egal_efface_le_tag(self):
        # --artist= (valeur vide) marche aussi sous PowerShell 5.1
        """
        Role : verifie que la forme --artist= (valeur vide) efface le tag ;
        elle fonctionne aussi sous PowerShell 5.1.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre", "Artiste", "Album")
        code, _, _ = lancer("-f", chemin, "--artist=")
        self.assertEqual(code, 0)
        self.assertEqual(extract_metadata(chemin).artist, "")
        self.assertEqual(extract_metadata(chemin).title, "Titre")

    def test_tags_avec_infos_refuse(self):
        """
        Role : verifie que -i ne se combine pas avec les options de tags.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        code, _, erreur = lancer("-f", chemin, "-i", "--title", "x")
        self.assertEqual(code, 2)
        self.assertIn("-i", erreur)
        self.assertEqual(extract_metadata(chemin).title, "Titre")

    def test_aide_mentionne_les_options_de_tags(self):
        """
        Role : verifie que l'aide liste --title, --artist et --album.

        Arguments :
            self (TestCliTags) : instance de test

        Valeur renvoyee :
            None
        """
        _, sortie, _ = lancer("-h")
        for option in ("--title", "--artist", "--album"):
            self.assertIn(option, sortie)


if __name__ == "__main__":
    unittest.main()
