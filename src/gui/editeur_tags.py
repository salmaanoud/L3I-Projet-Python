"""
editeur_tags.py

Nom : editeur_tags.py
Role : Fournir la fenêtre de dialogue permettant de modifier le titre,
       l'artiste et l'album d'un fichier musical (MP3 ou FLAC) depuis
       l'interface graphique. L'écriture dans le fichier est réalisée par
       la fonction write_metadata du module library.metadata.
Auteur : SIMYA Meriem
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : ce module est utilisé par gui.py (bouton « Modifier les tags »)
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox

# Ajout du dossier src au chemin de recherche
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.metadata import extract_metadata, write_metadata


class EditeurTags(tk.Toplevel):
    """
    Rôle :
        Fenêtre de dialogue de modification des tags d'un morceau.

        Afficher les valeurs actuelles du titre, de l'artiste et de
        l'album, puis enregistrer dans le fichier celles qui ont été
        modifiées. Un champ laissé vide efface le tag correspondant.

    Attributs :
        chemin (str) : chemin du fichier modifié.
        track (Track) : morceau relu après enregistrement
                        (None tant que rien n'a été enregistré).
        champs (dict) : zones de saisie, indexées par "title",
                        "artist" et "album".
    """

    def __init__(self, parent, chemin, apres_enregistrement=None):
        """
        Rôle :
            Construire la fenêtre et la remplir avec les tags actuels.

        Arguments :
            parent (tkinter.Misc) :
                Fenêtre parente.
            chemin (str) :
                Chemin du fichier musical à modifier.
            apres_enregistrement (callable) :
                Fonction appelée avec le Track relu après un
                enregistrement réussi (facultatif).

        Valeur renvoyée :
            Aucune.

        Exceptions levées :
            ValueError : si le fichier est illisible ou non supporté
                (la fenêtre n'est alors pas affichée).
        """
        # Lecture avant la création de la fenêtre pour ne pas laisser
        # une fenêtre vide en cas d'erreur
        morceau = extract_metadata(chemin)

        super().__init__(parent)
        self.chemin = chemin
        self.track = None
        #Fonction de rappel donnée par la fenêtre principale, appelée après l'écriture
        self.apres_enregistrement = apres_enregistrement
        #Tags d'origine, pour savoir plus tard quels champs ont été modifiés
        self.valeurs_initiales = {
            "title": morceau.title,
            "artist": morceau.artist,
            "album": morceau.album,
        }

        fond = "#111827"
        texte = "#f1f5f9"
        self.title("Modifier les tags")
        self.configure(bg=fond, padx=20, pady=16)
        self.resizable(False, False)
        self.transient(parent)

        tk.Label(self, text=os.path.basename(chemin), bg=fond, fg="#c4b5fd",
                 font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        self.champs = {}
        libelles = (("title", "Titre"), ("artist", "Artiste"), ("album", "Album"))
        for ligne, (cle, libelle) in enumerate(libelles, start=1):
            tk.Label(self, text=libelle + " :", bg=fond, fg=texte,
                     font=("Segoe UI", 10)).grid(row=ligne, column=0,
                                                 sticky="w", pady=5)
            zone = ttk.Entry(self, width=42)
            zone.insert(0, self.valeurs_initiales[cle])
            zone.grid(row=ligne, column=1, sticky="ew", padx=(12, 0), pady=5)
            self.champs[cle] = zone

        boutons = tk.Frame(self, bg=fond)
        boutons.grid(row=4, column=0, columnspan=2, sticky="e", pady=(14, 0))
        self.bouton_annuler = ttk.Button(boutons, text="Annuler",
                                         command=self.destroy)
        self.bouton_annuler.pack(side="right")
        self.bouton_enregistrer = ttk.Button(boutons, text="Enregistrer",
                                             style="Lecture.TButton",
                                             command=self.enregistrer)
        self.bouton_enregistrer.pack(side="right", padx=(0, 8))

        self.bind("<Return>", lambda event: self.enregistrer())
        self.bind("<Escape>", lambda event: self.destroy())
        self.champs["title"].focus_set()

    def enregistrer(self):
        """
        Rôle :
            Écrire dans le fichier les tags modifiés puis fermer la fenêtre.

            Seuls les champs différents de leur valeur initiale sont
            écrits. Si rien n'a changé, le fichier n'est pas touché.
            En cas d'erreur, un message est affiché et la fenêtre
            reste ouverte pour permettre de réessayer.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        #On ne garde que les champs différents de leur valeur d'origine
        modifications = {}
        for cle, zone in self.champs.items():
            valeur = zone.get().strip()
            if valeur != self.valeurs_initiales[cle]:
                modifications[cle] = valeur
        #Rien de modifié : on ne touche pas au fichier
        if not modifications:
            self.destroy()
            return

        try:
            #Ecrit les tags et renvoie le morceau relu depuis le fichier
            self.track = write_metadata(self.chemin, **modifications)
        except ValueError as erreur:
            #L'écriture a échoué : message d'erreur, la fenêtre reste ouverte
            messagebox.showerror("Erreur", str(erreur), parent=self)
            return
        #Succès : on prévient la fenêtre principale avec le nouveau Track
        if self.apres_enregistrement is not None:
            self.apres_enregistrement(self.track)
        self.destroy()
