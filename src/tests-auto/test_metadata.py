"""
test_metadata.py

Nom : test_metadata.py
Role : tests automatiques de la lecture et de l'écriture des métadonnées
       (src/library/metadata.py : extract_metadata et write_metadata) sur
       de vrais fichiers MP3 et FLAC créés à la volée.
Auteur : SIMYA Meriem
Version : 1.1 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 -m unittest test_metadata -v
            (depuis le dossier src/tests-auto)
"""

import os
import stat
import tempfile
import unittest

import mutagen

import outils_audio
from library.metadata import extract_metadata, write_metadata
from library.track import Track


class TestExtractMetadata(unittest.TestCase):

    """
    Role : regroupe les tests de la lecture des métadonnées (extract_metadata).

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
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name

    def tearDown(self):
        """
        Role : supprime le dossier temporaire du test.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp.cleanup()

    def chemin(self, nom):
        """
        Role : construit le chemin d'un fichier du dossier temporaire.

        Arguments :
            self (TestExtractMetadata) : instance de test
            nom (str) : nom du fichier

        Valeur renvoyee :
            str : chemin complet du fichier
        """
        return os.path.join(self.dossier, nom)

    def test_mp3_avec_tags_id3(self):
        """
        Role : verifie la lecture des tags ID3 d'un MP3.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(
            self.chemin("a.mp3"), "Mon titre", "Mon artiste", "Mon album")
        track = extract_metadata(chemin)
        self.assertIsInstance(track, Track)
        self.assertEqual(track.path, chemin)
        self.assertEqual(track.format, "mp3")
        self.assertEqual(track.title, "Mon titre")
        self.assertEqual(track.artist, "Mon artiste")
        self.assertEqual(track.album, "Mon album")
        self.assertAlmostEqual(track.duration, outils_audio.DUREE_MP3, delta=0.1)

    def test_flac_avec_tags_vorbis(self):
        """
        Role : verifie la lecture des tags Vorbis d'un FLAC.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(
            self.chemin("a.flac"), "Titre FLAC", "Artiste FLAC", "Album FLAC")
        track = extract_metadata(chemin)
        self.assertEqual(track.format, "flac")
        self.assertEqual(track.title, "Titre FLAC")
        self.assertEqual(track.artist, "Artiste FLAC")
        self.assertEqual(track.album, "Album FLAC")
        self.assertAlmostEqual(track.duration, outils_audio.DUREE_FLAC, places=2)

    def test_accents_conserves(self):
        """
        Role : verifie que les accents des tags sont conservés.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(
            self.chemin("a.mp3"), "Élégie", "Zaïd", "Été 2026")
        track = extract_metadata(chemin)
        self.assertEqual(track.title, "Élégie")
        self.assertEqual(track.artist, "Zaïd")
        self.assertEqual(track.album, "Été 2026")

    def test_mp3_sans_tags_donne_chaines_vides(self):
        """
        Role : verifie qu'un MP3 sans tag donne des chaînes vides.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("nu.mp3"))
        track = extract_metadata(chemin)
        self.assertEqual((track.title, track.artist, track.album), ("", "", ""))
        self.assertGreater(track.duration, 0)

    def test_flac_sans_tags_donne_chaines_vides(self):
        """
        Role : verifie qu'un FLAC sans tag donne des chaînes vides.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(self.chemin("nu.flac"))
        track = extract_metadata(chemin)
        self.assertEqual((track.title, track.artist, track.album), ("", "", ""))

    def test_tags_partiels(self):
        """
        Role : verifie qu'un tag absent donne une chaîne vide et que les autres sont lus.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("p.mp3"), titre="Seulement")
        track = extract_metadata(chemin)
        self.assertEqual(track.title, "Seulement")
        self.assertEqual(track.artist, "")
        self.assertEqual(track.album, "")

    def test_extension_en_majuscules(self):
        """
        Role : verifie qu'une extension en majuscules (.MP3) est acceptée.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("A.MP3"), "Titre")
        track = extract_metadata(chemin)
        self.assertEqual(track.format, "mp3")
        self.assertEqual(track.title, "Titre")

    def test_extension_non_supportee(self):
        """
        Role : verifie que ValueError est levée pour une extension non supportée.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("notes.txt")
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write("pas de la musique")
        with self.assertRaises(ValueError) as contexte:
            extract_metadata(chemin)
        self.assertIn(".txt", str(contexte.exception))

    def test_fichier_corrompu_leve_valueerror(self):
        """
        Role : verifie que ValueError est levée pour un fichier corrompu.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("faux.mp3")
        with open(chemin, "wb") as fichier:
            fichier.write(b"ceci n'est pas un vrai mp3")
        with self.assertRaises(ValueError):
            extract_metadata(chemin)

    def test_fichier_vide_leve_valueerror(self):
        """
        Role : verifie que ValueError est levée pour un fichier vide.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("vide.flac")
        open(chemin, "wb").close()
        with self.assertRaises(ValueError):
            extract_metadata(chemin)

    def test_fichier_inexistant_leve_valueerror(self):
        # mutagen convertit l'erreur « fichier introuvable » en MutagenError,
        # que extract_metadata transforme à son tour en ValueError.
        """
        Role : verifie que ValueError est levée pour un fichier inexistant.

        Arguments :
            self (TestExtractMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        with self.assertRaises(ValueError):
            extract_metadata(self.chemin("absent.mp3"))


class TestWriteMetadata(unittest.TestCase):
    """
    Role : regroupe les tests de l'écriture des tags (write_metadata).

    Attributs d'instance :
        _tmp (tempfile.TemporaryDirectory) : dossier temporaire du test
        dossier (str) : chemin de ce dossier

    Prototypes des methodes :
        setUp(self)
        chemin(self, nom)
        test_*(self) : un test par comportement vérifié
    """

    def setUp(self):
        """
        Role : cree le dossier temporaire du test ; sa suppression est enregistrée
        avec addCleanup pour s'exécuter après les nettoyages des tests.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = self._tmp.name
        # enregistré ici (et non dans tearDown) pour s'exécuter après les
        # addCleanup des tests, qui ont pu rendre un fichier en lecture seule
        self.addCleanup(self._tmp.cleanup)

    def chemin(self, nom):
        """
        Role : construit le chemin d'un fichier du dossier temporaire.

        Arguments :
            self (TestWriteMetadata) : instance de test
            nom (str) : nom du fichier

        Valeur renvoyee :
            str : chemin complet du fichier
        """
        return os.path.join(self.dossier, nom)

    def test_mp3_ecrit_puis_relu(self):
        """
        Role : verifie que les tags écrits dans un MP3 sont retrouvés à la relecture.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Ancien", "Vieux", "Old")
        write_metadata(chemin, title="Nouveau titre", artist="Nouvel artiste",
                       album="Nouvel album")
        track = extract_metadata(chemin)
        self.assertEqual(track.title, "Nouveau titre")
        self.assertEqual(track.artist, "Nouvel artiste")
        self.assertEqual(track.album, "Nouvel album")

    def test_flac_ecrit_puis_relu(self):
        """
        Role : verifie que les tags écrits dans un FLAC sont retrouvés à la relecture.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(self.chemin("a.flac"), "Ancien", "Vieux", "Old")
        write_metadata(chemin, title="Titre FLAC", artist="Artiste FLAC",
                       album="Album FLAC")
        track = extract_metadata(chemin)
        self.assertEqual(track.title, "Titre FLAC")
        self.assertEqual(track.artist, "Artiste FLAC")
        self.assertEqual(track.album, "Album FLAC")

    def test_renvoie_le_track_relu(self):
        """
        Role : verifie que la fonction renvoie un Track relu depuis le fichier.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Ancien")
        track = write_metadata(chemin, title="Nouveau")
        self.assertIsInstance(track, Track)
        self.assertEqual(track.path, chemin)
        self.assertEqual(track.format, "mp3")
        self.assertEqual(track.title, "Nouveau")
        self.assertAlmostEqual(track.duration, outils_audio.DUREE_MP3, delta=0.1)

    def test_un_seul_champ_modifie_les_autres_inchanges(self):
        """
        Role : verifie que les champs non donnés ne changent pas.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre", "Artiste", "Album")
        track = write_metadata(chemin, artist="Autre artiste")
        self.assertEqual(track.title, "Titre")
        self.assertEqual(track.artist, "Autre artiste")
        self.assertEqual(track.album, "Album")

    def test_chaine_vide_efface_le_tag(self):
        """
        Role : verifie qu'une chaîne vide efface le tag.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(self.chemin("a.flac"), "Titre", "Artiste", "Album")
        track = write_metadata(chemin, artist="")
        self.assertEqual(track.artist, "")
        self.assertEqual(track.title, "Titre")
        self.assertEqual(track.album, "Album")

    def test_effacer_un_tag_absent_ne_plante_pas(self):
        """
        Role : verifie qu'effacer un tag absent ne provoque pas d'erreur.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        track = write_metadata(chemin, album="")
        self.assertEqual(track.album, "")
        self.assertEqual(track.title, "Titre")

    def test_espaces_autour_supprimes(self):
        """
        Role : verifie que les espaces autour des valeurs sont supprimés.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        track = write_metadata(chemin, title="  Nouveau  ")
        self.assertEqual(track.title, "Nouveau")

    def test_accents_conserves(self):
        """
        Role : verifie que les accents sont écrits et relus correctement.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"))
        track = write_metadata(chemin, title="Élégie", artist="Zaïd", album="Été 2026")
        self.assertEqual(track.title, "Élégie")
        self.assertEqual(track.artist, "Zaïd")
        self.assertEqual(track.album, "Été 2026")

    def test_mp3_sans_tags_accepte_de_nouveaux_tags(self):
        """
        Role : verifie qu'un MP3 sans tag accepte de nouveaux tags.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("nu.mp3"))
        track = write_metadata(chemin, title="Premier titre", artist="Moi")
        self.assertEqual(track.title, "Premier titre")
        self.assertEqual(track.artist, "Moi")
        self.assertEqual(track.album, "")

    def test_flac_sans_tags_accepte_de_nouveaux_tags(self):
        """
        Role : verifie qu'un FLAC sans tag accepte de nouveaux tags.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_flac(self.chemin("nu.flac"))
        track = write_metadata(chemin, title="Premier titre", album="Mon album")
        self.assertEqual(track.title, "Premier titre")
        self.assertEqual(track.album, "Mon album")

    def test_les_autres_tags_sont_conserves(self):
        # la date n'est pas un des trois tags gérés : elle doit survivre
        """
        Role : verifie que les tags non gérés (la date) sont conservés.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        audio = mutagen.File(chemin, easy=True)
        audio["date"] = "2020"
        audio.save()
        write_metadata(chemin, title="Autre titre")
        self.assertEqual(mutagen.File(chemin, easy=True)["date"], ["2020"])

    def test_la_duree_ne_change_pas(self):
        """
        Role : verifie que la durée du morceau n'est pas modifiée.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        avant = extract_metadata(chemin).duration
        apres = write_metadata(chemin, title="Autre titre").duration
        self.assertAlmostEqual(avant, apres, places=3)

    def test_aucun_champ_donne_ne_modifie_pas_le_fichier(self):
        """
        Role : verifie que le fichier n'est pas réécrit si aucun champ n'est donné.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("a.mp3"), "Titre")
        with open(chemin, "rb") as fichier:
            avant = fichier.read()
        track = write_metadata(chemin)
        with open(chemin, "rb") as fichier:
            apres = fichier.read()
        self.assertEqual(avant, apres)
        self.assertEqual(track.title, "Titre")

    def test_extension_non_supportee(self):
        """
        Role : verifie que ValueError est levée pour une extension non supportée.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("notes.txt")
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write("pas de la musique")
        with self.assertRaises(ValueError) as contexte:
            write_metadata(chemin, title="x")
        self.assertIn(".txt", str(contexte.exception))

    def test_fichier_corrompu_leve_valueerror(self):
        """
        Role : verifie que ValueError est levée pour un fichier corrompu.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = self.chemin("faux.mp3")
        with open(chemin, "wb") as fichier:
            fichier.write(b"ceci n'est pas un vrai mp3")
        with self.assertRaises(ValueError):
            write_metadata(chemin, title="x")

    def test_fichier_inexistant_leve_valueerror(self):
        """
        Role : verifie que ValueError est levée pour un fichier inexistant.

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        with self.assertRaises(ValueError):
            write_metadata(self.chemin("absent.mp3"), title="x")

    def test_fichier_en_lecture_seule_leve_valueerror(self):
        """
        Role : verifie que ValueError est levée pour un fichier en lecture seule
        (test ignoré si le système ignore le mode lecture seule).

        Arguments :
            self (TestWriteMetadata) : instance de test

        Valeur renvoyee :
            None
        """
        chemin = outils_audio.creer_mp3(self.chemin("ro.mp3"), "Titre")
        os.chmod(chemin, stat.S_IREAD)
        # on remet le droit d'écriture à la fin, sinon Windows ne peut pas
        # supprimer le dossier temporaire
        self.addCleanup(os.chmod, chemin, stat.S_IWRITE | stat.S_IREAD)
        if os.access(chemin, os.W_OK):
            self.skipTest("ce système ignore le mode lecture seule (compte administrateur)")
        with self.assertRaises(ValueError):
            write_metadata(chemin, title="x")
        self.assertEqual(extract_metadata(chemin).title, "Titre")


if __name__ == "__main__":
    unittest.main()
