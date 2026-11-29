"""
Module : Lecture audio

Rôle :
    Permettre la lecture des fichiers musicaux MP3 et FLAC
    ainsi que des playlists XSPF à l'aide de pygame.

    Ce module est utilisable depuis l'interface graphique
    et l'interface en ligne de commande.
"""

import os
import pygame
from urllib.request import url2pathname
from .playlist_xspf import lire_playlist, valider_playlist


class LecteurAudio:
    """
    Rôle :
        Gérer la lecture et l'arrêt des fichiers musicaux
        ainsi que l'enchaînement des morceaux d'une playlist.
    """

    def __init__(self):
        """
        Rôle :
            Initialiser le système de lecture audio.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        pygame.mixer.init()
        self.morceaux = []

    def lire_morceau(self, chemin):
        """
        Rôle :
            Charger et lire un fichier musical MP3 ou FLAC.

        Arguments :
            chemin (str) : Chemin du fichier musical.

        Valeur renvoyée :
            Aucune.
        """
        if not os.path.isfile(chemin):
            raise FileNotFoundError("Fichier musical introuvable.")

        extension = os.path.splitext(chemin)[1].lower()

        if extension not in (".mp3", ".flac"):
            raise ValueError("Format musical non pris en charge.")

        pygame.mixer.music.load(chemin)
        pygame.mixer.music.play()
        self.morceaux = []

    def charger_playlist(self, chemin):
        """
        Rôle :
            Récupérer les chemins des morceaux contenus
            dans une playlist XSPF valide.

        Arguments :
            chemin (str) : Chemin de la playlist XSPF.

        Valeur renvoyée :
            list[str] : Liste des chemins des fichiers musicaux.
        """
        valide, erreurs = valider_playlist(chemin)

        if not valide:
            raise ValueError("\n".join(erreurs))

        pistes = lire_playlist(chemin)
        morceaux = []

        for piste in pistes:
            uri = piste["location"]

            if uri.startswith("file://"):
                fichier = url2pathname(uri[7:])
            else:
                fichier = uri

            morceaux.append(fichier)

        if not morceaux:
            raise ValueError("La playlist est vide.")

        return morceaux

    def lire_playlist(self, chemin):
        """
        Rôle :
            Charger une playlist et lancer son premier morceau.

        Arguments :
            chemin (str) : Chemin de la playlist XSPF.

        Valeur renvoyée :
            Aucune.
        """
        morceaux = self.charger_playlist(chemin)
        self.lire_morceau(morceaux[0])
        self.morceaux = morceaux[1:]

    def morceau_suivant(self):
        """
        Rôle :
            Lire le morceau suivant lorsque le morceau
            en cours est terminé.

        Arguments :
            Aucun.

        Valeur renvoyée :
            bool : True si la lecture continue,
            False si la playlist est terminée.
        """
        if self.est_en_lecture():
            return True

        if self.morceaux:
            chemin = self.morceaux[0]
            restants = self.morceaux[1:]
            self.lire_morceau(chemin)
            self.morceaux = restants
            return True

        return False

    def arreter(self):
        """
        Rôle :
            Arrêter la lecture et vider la liste des morceaux.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        pygame.mixer.music.stop()
        self.morceaux = []

    def est_en_lecture(self):
        """
        Rôle :
            Vérifier si un morceau est en cours de lecture.

        Arguments :
            Aucun.

        Valeur renvoyée :
            bool : True si un morceau est en cours de lecture,
            False sinon.
        """
        return pygame.mixer.music.get_busy()

    def fermer(self):
        """
        Rôle :
            Arrêter la lecture et libérer les ressources audio.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.arreter()
        pygame.mixer.quit()
