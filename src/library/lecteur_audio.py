"""
lecteur_audio.py

Nom : lecteur_audio.py
Role : lecture des fichiers musicaux MP3 et FLAC ainsi que des playlists
       XSPF à l'aide de pygame (lecture, pause, reprise, position dans le
       morceau, volume, passage au morceau suivant). Ce module est utilisable depuis
       l'interface graphique et l'interface en ligne de commande.
Auteur : ANOUD Salma, LAIFAOUI Ines, SIMYA Meriem
Version : 1.1 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : module de bibliothèque, importé par gui.py et cli.py (il ne se
            lance pas seul)
"""

import os
import pygame
from urllib.request import url2pathname
from .playlist_xspf import lire_playlist, valider_playlist


class LecteurAudio:
    """
    Role :
        Gerer la lecture et l'arret des fichiers musicaux
        ainsi que l'enchainement des morceaux d'une playlist.
    """

    def __init__(self):
        """
        Role :
            Initialiser le systeme de lecture audio.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        pygame.mixer.init()
        self.morceaux = []
        self.decalage = 0.0

    def lire_morceau(self, chemin):
        """
        Role :
            Charger et lire un fichier musical MP3 ou FLAC.

        Arguments :
            chemin (str) : Chemin du fichier musical.

        Valeur renvoyee :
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
        self.decalage = 0.0

    def charger_playlist(self, chemin):
        """
        Role :
            Recuperer les chemins des morceaux contenus
            dans une playlist XSPF valide.

        Arguments :
            chemin (str) : Chemin de la playlist XSPF.

        Valeur renvoyee :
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
        Role :
            Charger une playlist et lancer son premier morceau.

        Arguments :
            chemin (str) : Chemin de la playlist XSPF.

        Valeur renvoyee :
            Aucune.
        """
        morceaux = self.charger_playlist(chemin)
        self.lire_morceau(morceaux[0])
        self.morceaux = morceaux[1:]

    def morceau_suivant(self):
        """
        Role :
            Lire le morceau suivant lorsque le morceau
            en cours est termine.

        Arguments :
            Aucun.

        Valeur renvoyee :
            bool : True si la lecture continue,
            False si la playlist est terminee.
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
        Role :
            Arreter la lecture et vider la liste des morceaux.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        pygame.mixer.music.stop()
        self.morceaux = []

    def position(self):
        """
        Rôle :
            Donner la position actuelle de la lecture dans le morceau.

        Arguments :
            Aucun.

        Valeur renvoyée :
            float : position en secondes depuis le début du morceau.
        """
        ecoule = max(0, pygame.mixer.music.get_pos())
        return self.decalage + ecoule / 1000

    def aller_a(self, secondes, duree=None):
        """
        Rôle :
            Se placer à une position du morceau en cours : la lecture
            reprend à cet endroit.

        Arguments :
            secondes (float) : position voulue, en secondes depuis le
            début du morceau.
            duree (float ou None) : durée du morceau en secondes, si on
            la connaît.

        Valeur renvoyée :
            bool : True si la lecture a repris à cette position, False
            si la position est à la fin du morceau ou au-delà (rien
            n'est alors changé).
        """
        secondes = max(0.0, float(secondes))
        if duree is not None and secondes >= duree:
            return False
        pygame.mixer.music.play(start=secondes)
        self.decalage = secondes
        return True

    def mettre_en_pause(self):
        """
        Rôle :
            Mettre en pause le morceau en cours de lecture.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        pygame.mixer.music.pause()

    def reprendre(self):
        """
        Rôle :
            Reprendre la lecture d'un morceau mis en pause, à l'endroit
            où il s'était arrêté.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        pygame.mixer.music.unpause()

    def regler_volume(self, valeur):
        """
        Role :
            Regler le volume de la musique. Le volume reste le meme d'un
            morceau a l'autre, tant que le lecteur n'est pas ferme.

        Arguments :
            valeur (float) : volume voulu, de 0.0 (silence) a 1.0 (maximum).
            Une valeur hors de ces limites est ramenee a la limite la plus
            proche.

        Valeur renvoyee :
            float : le volume reellement applique, entre 0.0 et 1.0.
        """
        volume = min(1.0, max(0.0, float(valeur)))
        pygame.mixer.music.set_volume(volume)
        return volume

    def volume(self):
        """
        Role :
            Donner le volume actuel de la musique.

        Arguments :
            Aucun.

        Valeur renvoyee :
            float : volume entre 0.0 (silence) et 1.0 (maximum).
        """
        return pygame.mixer.music.get_volume()

    def est_en_lecture(self):
        """
        Role :
            Verifier si un morceau est en cours de lecture.

        Arguments :
            Aucun.

        Valeur renvoyee :
            bool : True si un morceau est en cours de lecture,
            False sinon.
        """
        return pygame.mixer.music.get_busy()

    def fermer(self):
        """
        Role :
            Arreter la lecture et liberer les ressources audio.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        self.arreter()
        pygame.mixer.quit()