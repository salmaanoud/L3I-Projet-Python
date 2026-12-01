"""
fenetre_infos_album.py

Nom : fenetre_infos_album.py
Role : Fournir la fenêtre Tkinter qui affiche les informations complètes
       d'un album (titre, artiste, date, liste des pistes) et les paroles
       de tous ses morceaux, récupérées sur Internet par une API web
       (module library/api_web.py).
Auteur : LAIFAOUI Ines
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : ce module est utilisé par gui.py (bouton « Infos de l'album »)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys

# Ajout du dossier src au chemin de recherche
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.api_web import ErreurApi, formater_infos, obtenir_infos_album


class FenetreInfosAlbum:
    """
    Rôle :
        Représenter la fenêtre d'affichage des informations d'un album.

        La recherche est lancée avec lancer_recherche. Pendant la
        recherche, un message indique la progression (paroles du
        morceau n sur total), puis le résultat est affiché dans une
        zone de texte avec barre de défilement.

    Attributs :
        parent (tk.Tk) : fenêtre principale de l'application.
        artiste (str) : nom de l'artiste de l'album recherché.
        album (str) : titre de l'album recherché.
        fenetre (tk.Toplevel) : la fenêtre des informations.
        label_etat (ttk.Label) : message d'état (progression).
        zone_texte (tk.Text) : zone d'affichage du résultat.

    Prototypes des méthodes :
        __init__(self, parent, artiste, album)
        mettre_a_jour_etat(self, numero, total, titre)
        afficher_texte(self, texte)
        lancer_recherche(self)
    """

    def __init__(self, parent, artiste, album):
        """
        Rôle :
            Créer la fenêtre et ses composants (message d'état et zone
            de texte avec barre de défilement). La recherche n'est pas
            encore lancée.

        Arguments :
            parent (tk.Tk) : fenêtre principale de l'application.
            artiste (str) : nom de l'artiste de l'album.
            album (str) : titre de l'album.

        Valeur renvoyée :
            Aucune.
        """
        self.parent = parent
        self.artiste = artiste
        self.album = album

        self.fenetre = tk.Toplevel(parent)
        self.fenetre.title(f"Album : {album} ({artiste})")
        self.fenetre.geometry("700x500")

        # Message d'état en haut de la fenêtre
        self.label_etat = ttk.Label(
            self.fenetre,
            text="Recherche de l'album sur Internet..."
        )
        self.label_etat.pack(anchor="w", padx=10, pady=5)

        # Zone de texte et barre de défilement verticale
        cadre = ttk.Frame(self.fenetre)
        cadre.pack(fill="both", expand=True, padx=10, pady=5)

        barre = ttk.Scrollbar(cadre, orient="vertical")
        barre.pack(side="right", fill="y")

        self.zone_texte = tk.Text(
            cadre,
            wrap="word",
            state="disabled",
            yscrollcommand=barre.set
        )
        self.zone_texte.pack(side="left", fill="both", expand=True)
        barre.config(command=self.zone_texte.yview)

    def mettre_a_jour_etat(self, numero, total, titre):
        """
        Rôle :
            Afficher la progression de la recherche des paroles, puis
            laisser Tkinter redessiner la fenêtre (sinon elle resterait
            figée pendant toute la recherche).

        Arguments :
            numero (int) : numéro du morceau en cours (à partir de 1).
            total (int) : nombre total de morceaux de l'album.
            titre (str) : titre du morceau en cours.

        Valeur renvoyée :
            Aucune.
        """
        self.label_etat.config(text=f"Paroles {numero}/{total} : {titre}")
        self.fenetre.update()

    def afficher_texte(self, texte):
        """
        Rôle :
            Remplacer le contenu de la zone de texte (qui est en lecture
            seule) par le texte donné.

        Arguments :
            texte (str) : le texte à afficher.

        Valeur renvoyée :
            Aucune.
        """
        self.zone_texte.config(state="normal")
        self.zone_texte.delete("1.0", "end")
        self.zone_texte.insert("1.0", texte)
        self.zone_texte.config(state="disabled")

    def lancer_recherche(self):
        """
        Rôle :
            Lancer la recherche de l'album et de ses paroles, puis
            afficher le résultat. Si la recherche échoue (pas de
            connexion, serveur en panne) ou si l'album est introuvable,
            la fenêtre est fermée et un message est affiché. Si
            l'utilisateur ferme la fenêtre pendant la recherche, la
            recherche s'arrête sans message.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        # affiche la fenêtre avant de commencer la recherche
        self.fenetre.update()

        try:
            infos = obtenir_infos_album(
                self.artiste,
                self.album,
                suivi=self.mettre_a_jour_etat
            )
        except ErreurApi as erreur:
            self.fenetre.destroy()
            messagebox.showerror("Erreur", erreur.message)
            return
        except tk.TclError:
            # la fenêtre a été fermée par l'utilisateur pendant la recherche
            return

        if infos is None:
            self.fenetre.destroy()
            messagebox.showwarning(
                "Album introuvable",
                f"Aucun résultat pour l'album « {self.album} » de {self.artiste}."
            )
            return

        self.label_etat.config(text="Recherche terminée.")
        self.afficher_texte(formater_infos(infos))
