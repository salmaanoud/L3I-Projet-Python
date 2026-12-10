"""
gui.py

Nom : gui.py
Role : interface graphique Tkinter du gestionnaire de fichiers musicaux
       MP3 et FLAC : exploration d'un dossier, affichage et modification
       des métadonnées, pochettes, informations d'album et paroles
       (API web), génération et lecture de playlists XSPF (avec réglage du
       volume), et composition d'une playlist par glisser-déposer.
Auteur : ANOUD Salma, LAIFAOUI Ines, SIMYA Meriem
Version : 1.3 - 01/12/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : python3 gui.py
            (depuis le dossier src/gui ; python3 src/gui/gui.py depuis
            la racine du projet)
"""

import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os
import sys
from io import BytesIO
from PIL import Image, ImageTk
from mutagen import MutagenError

# Ajout du dossier src au chemin de recherche
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import des fonctions du projet
from library.explorateur import lister_fichiers_musicaux
from library.metadata import extract_metadata
from library.playlist_xspf import (
    generer_playlist_par_defaut,
    lire_chemins_playlist,
    lire_playlist,
    valider_playlist,
)
from library.lecteur_audio import LecteurAudio
from library.pochette import extraire_pochette, chercher_pochette_web, sauvegarder_pochette
from library.api_web import ErreurApi

# import relatif quand gui.py est importe comme module du package gui
# (tests), import direct quand on lance  python3 gui.py
try:
    from .composeur_playlist import ComposeurPlaylist
    from .editeur_tags import EditeurTags
    from .fenetre_infos_album import FenetreInfosAlbum
except ImportError:
    from composeur_playlist import ComposeurPlaylist
    from editeur_tags import EditeurTags
    from fenetre_infos_album import FenetreInfosAlbum


class MusicGUI:
    """
    Role :
        Representer l'interface graphique du gestionnaire musical.

        Cette classe permet de parcourir les fichiers MP3 et FLAC,
        d'afficher leurs metadonnees, de generer des playlists XSPF et de
        rouvrir une playlist enregistree.

    Attributs :
        fenetre : Fenetre principale Tkinter.
        tableau : Arborescence des fichiers musicaux.
        cadre_tableau : Conteneur du tableau.
        barre_horizontale : Barre de defilement horizontale.
        zone_infos : Zone d'affichage des metadonnees.
        dossier_courant (str ou None) : Dossier explore et affiche dans
            le tableau (None tant qu'aucun dossier n'a ete choisi). C'est
            lui qui est utilise pour la playlist par defaut.
    """

    def __init__(self, fenetre):
        """
        Role :
            Initialiser la fenetre principale et les composants graphiques.

        Arguments :
            fenetre (tk.Tk) : Fenetre principale de l'application.

        Valeur renvoyee :
            Aucune.
        """
        self.fenetre = fenetre
        self.lecteur = None
        self.volume = 1.0
        self.tache_audio = None
        self.file_lecture = []
        self.index_lecture = 0
        self.polls_inactifs = 0
        self.piste_marquee = None
        self.en_pause = False
        self.duree_courante = 0.0
        self.glisse = False
        self.point_clic = None
        self.clic_direct = False
        self.image_pochette = None
        self.donnees_pochette = None
        self.fenetre.protocol("WM_DELETE_WINDOW", self.fermer_fenetre)

        # Dossier actuellement explore (aucun au demarrage)
        self.dossier_courant = None

        # Configuration de la fenetre et des couleurs
        self.fenetre.title("PyTunes - Gestionnaire de musique MP3/FLAC")
        self.fenetre.geometry("1280x720")
        self.fenetre.minsize(1000, 680)
        fond = "#111827"
        panneau = "#1e293b"
        texte = "#f1f5f9"
        secondaire = "#b4bfd0"
        violet = "#7c3aed"
        self.fenetre.configure(bg=fond)

        # Personnalisation des composants ttk
        style = ttk.Style(self.fenetre)
        style.theme_use("clam")
        style.configure("Treeview", background=panneau,
                        fieldbackground=panneau, foreground=texte,
                        rowheight=32, borderwidth=0, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background="#334155",
                        foreground=texte, font=("Segoe UI", 10, "bold"),
                        padding=8)
        style.map("Treeview", background=[("selected", "#514078")],
                  foreground=[("selected", "#ffffff")])
        style.map("Treeview.Heading", background=[("active", "#475569")])
        style.configure("TScrollbar", background="#475569",
                        troughcolor=panneau, arrowcolor=texte,
                        bordercolor=panneau, lightcolor=panneau,
                        darkcolor=panneau)
        style.configure("TButton", background="#334155", foreground=texte,
                        font=("Segoe UI", 10), padding=10, borderwidth=0)
        style.map("TButton", background=[("active", "#475569")])
        style.configure("Lecture.TButton", background=violet,
                        foreground="#ffffff", font=("Segoe UI", 10, "bold"),
                        padding=10, borderwidth=0)
        style.map("Lecture.TButton", background=[("active", "#6d28d9")])
        style.configure("Infos.TLabelframe", background=panneau,
                        bordercolor="#334155", relief="solid")
        style.configure("Infos.TLabelframe.Label", background=panneau,
                        foreground=texte, font=("Segoe UI", 11, "bold"))
        style.configure("Infos.TLabel", background=panneau,
                        foreground=texte, font=("Segoe UI", 10))

        # En-tete de l'application
        entete = tk.Frame(self.fenetre, bg=fond)
        entete.pack(fill="x", padx=22, pady=16)
        tk.Label(entete, text="♫  PyTunes", bg=fond, fg=texte,
                 font=("Segoe UI", 23, "bold")).pack(side="left")
        tk.Label(entete, text="MP3 / FLAC", bg=fond, fg="#c4b5fd",
                 font=("Segoe UI", 10, "bold")).pack(side="right")

        # Barre de lecture en bas de la fenetre
        self.cadre_audio = tk.Frame(self.fenetre, bg=panneau)
        self.cadre_audio.pack(side="bottom", fill="x", padx=20, pady=(0, 16))
        self.label_lecture = tk.Label(self.cadre_audio,
                                      text="Lecture : arrêtée", bg=panneau,
                                      fg=secondaire, font=("Segoe UI", 11))
        self.label_lecture.pack(side="left", padx=16, pady=14)
        # reglage du volume, a droite de la barre de lecture
        self.cadre_volume = tk.Frame(self.cadre_audio, bg=panneau)
        self.cadre_volume.pack(side="right", padx=16)
        tk.Label(self.cadre_volume, text="Volume", bg=panneau, fg=secondaire,
                 font=("Segoe UI", 9)).pack(side="left")
        self.curseur_volume = ttk.Scale(self.cadre_volume, from_=0, to=100,
                                        orient="horizontal", length=110)
        self.curseur_volume.set(100)
        self.label_volume = tk.Label(self.cadre_volume, text="100 %", bg=panneau,
                                     fg=secondaire, font=("Segoe UI", 9), width=5)
        self.curseur_volume.pack(side="left", padx=6)
        self.label_volume.pack(side="left")
        self.curseur_volume.config(command=self.changer_volume)
        # commandes de lecture : ◀◀ ▶/▮▮ ▶▶ puis la barre de progression
        # (placés au milieu de la barre ; le bouton Lire garde toujours la même
        # place : des cases de largeur fixe réservent celle de ◀◀ et ▶▶)
        self.cadre_audio.config(height=84)
        self.cadre_audio.pack_propagate(False)
        zone_controles = tk.Frame(self.cadre_audio, bg=panneau)
        zone_controles.place(relx=0.5, y=10, anchor="n")
        self.ligne_boutons = tk.Frame(zone_controles, bg=panneau)
        self.ligne_boutons.pack()
        self.bouton_precedent = ttk.Button(self.ligne_boutons, text="◀◀", width=5,
                                           command=self.piste_precedente)
        self.bouton_lire = ttk.Button(self.ligne_boutons, text="▶  Lire",
                                      style="Lecture.TButton", width=13,
                                      command=self.basculer_lecture)
        self.bouton_suivant = ttk.Button(self.ligne_boutons, text="▶▶", width=5,
                                         command=self.piste_suivante)
        # cales de la largeur des boutons ◀◀ et ▶▶ : quand ceux-ci sont
        # cachés, elles gardent le bouton Lire à la même place
        largeur_cale = (self.bouton_precedent.winfo_reqwidth() or 58) + 8
        self.cale_gauche = tk.Frame(self.ligne_boutons, bg=panneau,
                                    width=largeur_cale, height=1)
        self.cale_droite = tk.Frame(self.ligne_boutons, bg=panneau,
                                    width=largeur_cale, height=1)
        self.cale_gauche.pack(side="left")
        self.bouton_lire.pack(side="left", padx=4)
        self.cale_droite.pack(side="left")
        # barre de progression (affichée seulement pendant la lecture)
        self.ligne_progression = tk.Frame(zone_controles, bg=panneau)
        self.label_ecoule = tk.Label(self.ligne_progression, text="0:00", bg=panneau,
                                     fg=secondaire, font=("Segoe UI", 9), width=5)
        self.curseur_position = ttk.Scale(self.ligne_progression, from_=0, to=1,
                                          orient="horizontal", length=240)
        self.label_total = tk.Label(self.ligne_progression, text="0:00", bg=panneau,
                                    fg=secondaire, font=("Segoe UI", 9), width=5)
        self.label_ecoule.pack(side="left")
        self.curseur_position.pack(side="left", padx=4)
        self.label_total.pack(side="left")
        self.curseur_position.bind("<ButtonPress-1>", self.debut_glisse)
        self.curseur_position.bind("<B1-Motion>", self.pendant_glisse)
        self.curseur_position.bind("<ButtonRelease-1>", self.fin_glisse)

        # Menu lateral et espace principal
        contenu = tk.Frame(self.fenetre, bg=fond)
        contenu.pack(fill="both", expand=True, padx=20, pady=(0, 14))
        menu = tk.Frame(contenu, bg=panneau, width=205)
        menu.pack(side="left", fill="y", padx=(0, 16))
        menu.pack_propagate(False)
        # espacements réduits pour que tous les boutons restent visibles
        tk.Label(menu, text="BIBLIOTHÈQUE", bg=panneau, fg=secondaire,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(14, 6))
        self.bouton_dossier = ttk.Button(menu, text="Choisir un dossier",
                                         command=self.choisir_dossier)
        self.bouton_dossier.pack(fill="x", padx=12, pady=3)
        self.bouton_morceau = ttk.Button(menu, text="Choisir un morceau",
                                         command=self.choisir_morceau)
        self.bouton_morceau.pack(fill="x", padx=12, pady=3)
        self.bouton_tags = ttk.Button(menu, text="Modifier les tags",
                                      command=self.modifier_tags_selectionne)
        self.bouton_tags.pack(fill="x", padx=12, pady=3)
        ttk.Separator(menu).pack(fill="x", padx=14, pady=8)
        tk.Label(menu, text="PLAYLISTS", bg=panneau, fg=secondaire,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(0, 6))
        self.bouton_playlist = ttk.Button(menu, text="Générer la playlist",
                                          command=self.generer_playlist)
        self.bouton_playlist.pack(fill="x", padx=12, pady=3)
        self.bouton_ouvrir_playlist = ttk.Button(menu, text="Ouvrir une playlist",
                                                 command=self.ouvrir_playlist)
        self.bouton_ouvrir_playlist.pack(fill="x", padx=12, pady=3)
        self.bouton_lire_playlist = ttk.Button(menu, text="Lire une playlist",
                                               command=self.lire_playlist_audio)
        self.bouton_lire_playlist.pack(fill="x", padx=12, pady=3)
        ttk.Separator(menu).pack(fill="x", padx=14, pady=8)
        tk.Label(menu, text="INTERNET", bg=panneau, fg=secondaire,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(0, 6))
        self.bouton_infos = ttk.Button(menu, text="Infos de l'album",
                                       command=self.afficher_infos_album)
        self.bouton_infos.pack(fill="x", padx=12, pady=3)
        self.bouton_pochette_web = ttk.Button(menu, text="Chercher une pochette",
                                              command=self.rechercher_pochette)
        self.bouton_pochette_web.pack(fill="x", padx=12, pady=3)
        # Panneau « Ma playlist » : composition par glisser-déposer
        self.composeur = ComposeurPlaylist(contenu)
        self.composeur.pack(side="right", fill="y", padx=(16, 0))
        principal = tk.Frame(contenu, bg=fond)
        principal.pack(side="left", fill="both", expand=True)
        tk.Label(principal, text="Ma bibliothèque", bg=fond, fg=texte,
                 font=("Segoe UI", 17, "bold")).pack(anchor="w")
        tk.Label(principal, text="Parcourez vos fichiers musicaux", bg=fond,
                 fg=secondaire, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 12))

        # Informations du morceau et emplacement de la future pochette
        self.zone_infos = ttk.LabelFrame(principal, text="Informations du morceau",
                                         style="Infos.TLabelframe", padding=10)
        self.zone_infos.pack(side="bottom", fill="x", pady=(12, 0))
        self.label_pochette = tk.Label(self.zone_infos, text="♫\nPochette",
                                        bg="#334155", fg="#c4b5fd",
                                        font=("Segoe UI", 12), width=12, height=5)
        self.label_pochette.pack(side="left", padx=(0, 16))
        self.bouton_sauvegarder_pochette = ttk.Button(
            self.zone_infos, text="Sauvegarder la pochette",
            command=self.enregistrer_pochette, state="disabled")
        self.bouton_sauvegarder_pochette.pack(side="right", padx=4)
        infos = tk.Frame(self.zone_infos, bg=panneau)
        infos.pack(side="left", fill="both", expand=True)
        self.label_titre = ttk.Label(infos, text="Titre :", style="Infos.TLabel", wraplength=480)
        self.label_artiste = ttk.Label(infos, text="Artiste :", style="Infos.TLabel", wraplength=480)
        self.label_album = ttk.Label(infos, text="Album :", style="Infos.TLabel", wraplength=480)
        self.label_duree = ttk.Label(infos, text="Duree :", style="Infos.TLabel")
        for label in (self.label_titre, self.label_artiste, self.label_album, self.label_duree):
            label.pack(anchor="w", pady=3)

        # Tableau des fichiers et barres de defilement
        self.cadre_tableau = tk.Frame(principal, bg=panneau)
        self.cadre_tableau.pack(fill="both", expand=True)
        self.tableau = ttk.Treeview(self.cadre_tableau,
                                    columns=("format", "titre", "artiste", "album", "duree"),
                                    show="tree headings")
        self.tableau.heading("#0", text="Nom du fichier / Dossier")
        self.tableau.heading("format", text="Format")
        self.tableau.heading("titre", text="Titre")
        self.tableau.heading("artiste", text="Artiste")
        self.tableau.heading("album", text="Album")
        self.tableau.heading("duree", text="Durée")
        self.tableau.column("#0", width=210, minwidth=150)
        self.tableau.column("format", width=65, minwidth=60, anchor="center")
        self.tableau.column("titre", width=160, minwidth=100)
        self.tableau.column("artiste", width=125, minwidth=100)
        self.tableau.column("album", width=125, minwidth=100)
        self.tableau.column("duree", width=65, minwidth=60, anchor="center")
        self.barre_horizontale = ttk.Scrollbar(self.cadre_tableau,
                                               orient="horizontal", command=self.tableau.xview)
        self.barre_horizontale.pack(side="bottom", fill="x")
        self.barre_verticale = ttk.Scrollbar(self.cadre_tableau,
                                             orient="vertical", command=self.tableau.yview)
        self.barre_verticale.pack(side="right", fill="y")
        self.tableau.configure(xscrollcommand=self.barre_horizontale.set,
                               yscrollcommand=self.barre_verticale.set)
        self.tableau.pack(fill="both", expand=True)
        self.tableau.bind("<<TreeviewSelect>>", self.afficher_metadonnees)
        # le bouton de lecture suit la sélection ; double-clic = lire ce morceau
        self.tableau.bind("<<TreeviewSelect>>", self.mettre_a_jour_bouton_lire, add="+")
        self.tableau.bind("<Double-1>", self.lire_au_double_clic, add="+")
        # pendant une lecture, un simple clic sur un autre morceau le lit
        self.tableau.bind("<ButtonPress-1>", self.noter_clic, add="+")
        self.tableau.bind("<ButtonRelease-1>", self.lire_au_clic, add="+")
        self.composeur.activer_glisser(self.tableau)

    def choisir_morceau(self):
        """
        Role :
            Permettre a  l'utilisateur de choisir un fichier MP3 ou FLAC.

            Le fichier selectionne est affiche dans le tableau
            avec ses metadonnees.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        fichier = filedialog.askopenfilename(
            title="Choisir un morceau",
            filetypes=[
                ("Fichiers musicaux", "*.mp3 *.flac"),
                ("Fichiers MP3", "*.mp3"),
                ("Fichiers FLAC", "*.flac")
            ]
        )

        if not fichier:
            return

        # Recuperation des metadonnees du morceau
        try:
            morceau = extract_metadata(fichier)
            titre = morceau.title or ""
            artiste = morceau.artist or ""
            album = morceau.album or ""
            minutes = int(morceau.duration // 60)
            secondes = int(morceau.duration % 60)
            duree = f"{minutes}:{secondes:02d}"
        except (ValueError, OSError):
            titre = ""
            artiste = ""
            album = ""
            duree = ""

        # Remplacement du contenu du tableau par le morceau choisi :
        # aucun dossier n'est plus affiche, et la lecture precedente s'arrete
        self.arreter_lecture()
        self.dossier_courant = None
        for ligne in self.tableau.get_children():
            self.tableau.delete(ligne)

        self.effacer_metadonnees()
        self.tableau.insert(
            "",
            "end",
            iid=fichier,
            text=os.path.basename(fichier),
            values=(
                os.path.splitext(fichier)[1].lstrip(".").upper(),
                titre,
                artiste,
                album,
                duree
            )
        )
        self.tableau.selection_set(fichier)
        self.afficher_metadonnees(None)

    def choisir_dossier(self):
        """
        Role :
            Permettre a  l'utilisateur de selectionner un dossier musical.

            Rechercher les fichiers MP3 et FLAC dans le dossier
            et ses sous-dossiers, puis afficher leur arborescence
            et leurs metadonnees dans le tableau.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        dossier = filedialog.askdirectory()

        if dossier:
            # Memorisation du dossier explore (utilise pour la playlist)
            self.dossier_courant = dossier

            # Recherche des fichiers MP3 et FLAC
            fichiers = lister_fichiers_musicaux(dossier)

            # Suppression des anciennes lignes (la lecture precedente s'arrete)
            self.arreter_lecture()
            for ligne in self.tableau.get_children():
                self.tableau.delete(ligne)

            # Creation du dossier principal
            racine = self.tableau.insert(
                "",
                "end",
                text=os.path.basename(os.path.normpath(dossier)),
                open=True
            )

            # Dictionnaire des dossiers deja  crees
            dossiers = {".": racine}

            # Ajout des fichiers dans l'arborescence
            for fichier in fichiers:
                chemin_relatif = os.path.relpath(fichier, dossier)
                parties = chemin_relatif.split(os.sep)

                parent = racine
                chemin_dossier = "."

                # Creation des sous-dossiers
                for nom_dossier in parties[:-1]:
                    chemin_dossier = os.path.join(
                        chemin_dossier,
                        nom_dossier
                    )

                    if chemin_dossier not in dossiers:
                        dossiers[chemin_dossier] = self.tableau.insert(
                            parent,
                            "end",
                            text=nom_dossier,
                            open=True
                        )

                    parent = dossiers[chemin_dossier]

                # Recuperation du nom et du format
                nom = os.path.basename(fichier)
                format_fichier = os.path.splitext(fichier)[1].lstrip(".").upper()

                # Recuperation des metadonnees du fichier
                try:
                    morceau = extract_metadata(fichier)

                    titre = morceau.title or ""
                    artiste = morceau.artist or ""
                    album = morceau.album or ""

                    minutes = int(morceau.duration // 60)
                    secondes = int(morceau.duration % 60)
                    duree = f"{minutes}:{secondes:02d}"

                except (ValueError, OSError):
                    # Si le fichier est illisible, les champs restent vides
                    titre = ""
                    artiste = ""
                    album = ""
                    duree = ""

                # Ajout du fichier musical avec ses metadonnees
                self.tableau.insert(
                    parent,
                    "end",
                    iid=fichier,
                    text=nom,
                    values=(
                        format_fichier,
                        titre,
                        artiste,
                        album,
                        duree
                    )
                )

            # Reinitialisation des informations
            self.effacer_metadonnees()

    def generer_playlist(self):
        """
        Role :
            Generer la playlist par defaut au format XSPF : tous les
            fichiers MP3 et FLAC du dossier actuellement explore (celui
            affiche dans le tableau), sous-dossiers compris.

            Demander seulement l'emplacement d'enregistrement, avec
            default_playlist.xspf comme nom propose.

            Afficher un message avec le nombre de pistes et le resultat
            de la validation du fichier, ou un message d'erreur. Si
            aucun dossier n'a ete explore, inviter a en choisir un.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        if not self.dossier_courant:
            messagebox.showwarning(
                "Aucun dossier",
                "Choisissez d'abord un dossier à explorer "
                "(bouton « Choisir un dossier »)."
            )
            return

        # Choix du nom et de l'emplacement de la playlist
        chemin_sortie = filedialog.asksaveasfilename(
            title="Enregistrer la playlist XSPF",
            defaultextension=".xspf",
            filetypes=[("Playlists XSPF", "*.xspf")],
            initialfile="default_playlist.xspf"
        )

        if not chemin_sortie:
            return

        try:
            # Generation de la playlist du dossier explore
            chemin_playlist = generer_playlist_par_defaut(
                self.dossier_courant,
                chemin_sortie
            )

            # Controle du fichier genere
            nombre_pistes = len(lire_playlist(chemin_playlist))
            valide, erreurs = valider_playlist(chemin_playlist)

        except OSError as erreur:
            messagebox.showerror(
                "Erreur",
                f"Impossible de generer la playlist :\n{erreur}"
            )
            return

        message = (
            f"La playlist a ete creee :\n{os.path.abspath(chemin_playlist)}"
            f"\n\n{nombre_pistes} piste(s)."
        )
        if valide:
            message += "\nLe fichier est valide."
        else:
            message += "\nAttention, le fichier n'est pas valide :\n- "
            message += "\n- ".join(erreurs)

        messagebox.showinfo("Playlist generee", message)

    def ouvrir_playlist(self):
        """
        Rôle :
            Rouvrir une playlist XSPF enregistrée : choisir le fichier,
            puis afficher ses pistes dans le tableau avec leurs
            métadonnées, à la place du contenu actuel.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.afficher_playlist("Ouvrir une playlist")

    def afficher_playlist(self, titre_fenetre):
        """
        Rôle :
            Choisir une playlist XSPF enregistrée et afficher ses pistes
            dans le tableau avec leurs métadonnées, à la place du contenu
            actuel. Sert à « Ouvrir une playlist » et à « Lire une
            playlist ».

            Un fichier musical qui n'existe plus (déplacé ou supprimé)
            est affiché avec la mention « Fichier introuvable », et un
            avertissement indique combien de pistes sont concernées.
            Un morceau présent plusieurs fois n'est affiché qu'une fois.

        Arguments :
            titre_fenetre (str) : titre de la fenêtre de choix du fichier.

        Valeur renvoyée :
            list[str] ou None : chemins des fichiers musicaux existants,
            dans l'ordre de la playlist (None si le choix est annulé ou
            si la playlist est invalide ou vide).
        """
        chemin_playlist = filedialog.askopenfilename(
            title=titre_fenetre,
            filetypes=[("Playlists XSPF", "*.xspf")]
        )
        if not chemin_playlist:
            return None

        try:
            valide, erreurs = valider_playlist(chemin_playlist)
            if not valide:
                messagebox.showerror(
                    "Playlist invalide",
                    "Ce fichier n'est pas une playlist XSPF valide :\n"
                    + "\n".join(erreurs)
                )
                return None
            chemins = lire_chemins_playlist(chemin_playlist)
        except (OSError, ValueError) as erreur:
            messagebox.showerror("Erreur", f"Impossible de lire la playlist :\n{erreur}")
            return None

        if not chemins:
            messagebox.showwarning("Playlist vide", "Cette playlist ne contient aucune piste.")
            return None

        # Remplacement du contenu du tableau par les pistes de la playlist :
        # aucun dossier n'est plus affiché, et la lecture précédente s'arrête
        self.arreter_lecture()
        self.dossier_courant = None
        for ligne in self.tableau.get_children():
            self.tableau.delete(ligne)
        self.effacer_metadonnees()

        introuvables = 0
        lisibles = []
        for fichier in chemins:
            fichier = os.path.normpath(fichier)
            if self.tableau.exists(fichier):
                continue
            format_fichier = os.path.splitext(fichier)[1].lstrip(".").upper()
            if os.path.isfile(fichier):
                lisibles.append(fichier)
                try:
                    morceau = extract_metadata(fichier)
                    valeurs = (
                        format_fichier,
                        morceau.title or "",
                        morceau.artist or "",
                        morceau.album or "",
                        f"{int(morceau.duration // 60)}:{int(morceau.duration % 60):02d}"
                    )
                except (ValueError, OSError):
                    valeurs = (format_fichier, "", "", "", "")
            else:
                introuvables += 1
                valeurs = (format_fichier, "Fichier introuvable", "", "", "")
            self.tableau.insert("", "end", iid=fichier,
                                text=os.path.basename(fichier), values=valeurs)

        if introuvables:
            messagebox.showwarning(
                "Fichiers introuvables",
                f"{introuvables} fichier(s) de la playlist n'existent plus à "
                "l'emplacement enregistré (déplacés ou supprimés)."
            )
        return lisibles

    def afficher_infos_album(self):
        """
        Role :
            Afficher les informations completes de l'album du morceau
            selectionne, avec les paroles de tous ses morceaux, dans une
            nouvelle fenetre (recherche par API web sur Internet).

            Un message est affiche si aucun morceau n'est selectionne,
            si le fichier est illisible ou si son artiste ou son album
            est absent des tags.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        selection = self.tableau.selection()

        if not selection or not os.path.isfile(selection[0]):
            messagebox.showwarning(
                "Aucun morceau",
                "Sélectionnez d'abord un morceau dans le tableau."
            )
            return

        try:
            morceau = extract_metadata(selection[0])
        except (ValueError, OSError) as erreur:
            messagebox.showerror("Erreur", str(erreur))
            return

        if not morceau.artist or not morceau.album:
            messagebox.showwarning(
                "Tags manquants",
                "L'artiste ou l'album est absent des tags de ce morceau : "
                "impossible de chercher les informations de l'album."
            )
            return

        fenetre_album = FenetreInfosAlbum(
            self.fenetre,
            morceau.artist,
            morceau.album
        )
        fenetre_album.lancer_recherche()

    def effacer_metadonnees(self):
        """
        Role :
            Reinitialiser les informations du morceau selectionne.

            Remettre les champs titre, artiste, album et duree
            a  leurs valeurs initiales.

        Arguments :
            Aucun.

        Valeur renvoyee :
            Aucune.
        """
        self.label_titre.config(text="Titre :")
        self.label_artiste.config(text="Artiste :")
        self.label_album.config(text="Album :")
        self.label_duree.config(text="Duree :")
        self.effacer_pochette()

    def afficher_metadonnees(self, event):
        """
        Role :
            Afficher les metadonnees du fichier musical selectionne.

            Verifier que l'element selectionne est un fichier,
            puis afficher son titre, son artiste, son album
            et sa duree dans la zone d'informations.

            Effacer les informations si un dossier est selectionne.

        Arguments :
            event (tkinter.Event) :
                Evenement declenche lors de la selection
                d'un element du tableau.

        Valeur renvoyee :
            Aucune.
        """
        selection = self.tableau.selection()

        self.effacer_pochette()
        if not selection:
            self.effacer_metadonnees()
            return

        if selection:
            chemin = selection[0]

            # Verification que la selection est un fichier musical
            if not os.path.isfile(chemin):
                self.effacer_metadonnees()
                return

            try:
                morceau = extract_metadata(chemin)

                # Affichage des informations dans la fenetre
                self.label_titre.config(
                    text="Titre : " + str(morceau.title)
                )

                self.label_artiste.config(
                    text="Artiste : " + str(morceau.artist)
                )

                self.label_album.config(
                    text="Album : " + str(morceau.album)
                )

                minutes = int(morceau.duration // 60)
                secondes = int(morceau.duration % 60)

                self.label_duree.config(
                    text=f"Duree : {minutes}:{secondes:02d}"
                )

            # Affichage d'un message en cas d'erreur
            except (ValueError, OSError) as erreur:
                self.effacer_metadonnees()
                messagebox.showerror("Erreur", str(erreur))
                return

            try:
                donnees = extraire_pochette(chemin)
                if donnees is not None:
                    self.afficher_pochette(donnees)
            except (OSError, ValueError, MutagenError):
                self.effacer_pochette()

    def effacer_pochette(self):
        """
        Role : Reinitialiser la zone de la pochette : remettre le texte
        par defaut, oublier l'image affichee et desactiver le bouton de
        sauvegarde.
        Arguments : Aucun.
        Valeur renvoyee : Aucune.
        """
        self.label_pochette.config(image="", text="♫\nPochette", width=12, height=5)
        self.image_pochette = None
        self.donnees_pochette = None
        self.bouton_sauvegarder_pochette.config(state="disabled")

    def afficher_pochette(self, donnees):
        """
        Role : Afficher une pochette sans modifier ses proportions.
        Arguments : donnees (bytes) : donnees de l'image.
        Valeur renvoyee : Aucune.
        """
        with Image.open(BytesIO(donnees)) as image:
            image.thumbnail((110, 110))
            self.image_pochette = ImageTk.PhotoImage(image, master=self.fenetre)
        self.label_pochette.config(image=self.image_pochette, text="", width=110, height=110)
        self.donnees_pochette = donnees
        self.bouton_sauvegarder_pochette.config(state="normal")

    def rechercher_pochette(self):
        """
        Role : Rechercher sur Internet la pochette du morceau selectionne
        quand aucune n'est affichee, puis l'afficher. Un message est
        montre si aucun morceau n'est selectionne, si l'artiste ou
        l'album manque dans les tags, si rien n'est trouve ou en cas
        d'erreur.
        Arguments : Aucun.
        Valeur renvoyee : Aucune.
        """
        selection = self.tableau.selection()
        if not selection or not os.path.isfile(selection[0]):
            messagebox.showwarning("Pochette", "Sélectionnez un morceau musical.")
            return
        if self.donnees_pochette is not None:
            messagebox.showinfo("Pochette", "Une pochette est déjà affichée.")
            return
        try:
            morceau = extract_metadata(selection[0])
            if not morceau.artist or not morceau.album:
                messagebox.showwarning("Pochette", "Artiste ou album manquant.")
                return
            donnees = chercher_pochette_web(morceau.artist, morceau.album)
            if donnees is None:
                messagebox.showinfo("Pochette", "Aucune pochette trouvée.")
                return
            self.afficher_pochette(donnees)
        except (ErreurApi, OSError, ValueError, MutagenError) as erreur:
            messagebox.showerror("Erreur de pochette", str(erreur))

    def enregistrer_pochette(self):
        """
        Role : Sauvegarder la pochette affichee sous le nom cover.jpg
        dans le dossier du morceau selectionne, apres confirmation de
        l'utilisateur. Ne fait rien s'il n'y a pas de morceau selectionne
        ou de pochette affichee.
        Arguments : Aucun.
        Valeur renvoyee : Aucune.
        """
        selection = self.tableau.selection()
        if not selection or not os.path.isfile(selection[0]) or self.donnees_pochette is None:
            return
        dossier = os.path.dirname(os.path.abspath(selection[0]))
        chemin = os.path.join(dossier, "cover.jpg")
        message = f"Enregistrer cette pochette dans :\n{chemin} ?"
        if os.path.exists(chemin):
            message += "\nLe fichier existant sera remplacé."
        if not messagebox.askyesno("Confirmation", message):
            return
        try:
            sauvegarder_pochette(self.donnees_pochette, dossier)
            messagebox.showinfo("Pochette", "Pochette enregistrée.")
        except (OSError, ValueError) as erreur:
            messagebox.showerror("Erreur de sauvegarde", str(erreur))

    def modifier_tags_selectionne(self):
        """
        Rôle :
            Ouvrir la fenêtre de modification des tags du morceau
            sélectionné dans le tableau.

            La lecture est arrêtée avant, car le fichier en cours de
            lecture ne peut pas toujours être modifié (Windows).

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        selection = self.tableau.selection()
        if not selection or not os.path.isfile(selection[0]):
            messagebox.showwarning("Modifier les tags",
                                   "Sélectionnez un morceau musical.")
            return

        self.arreter_lecture()
        try:
            #On donne à l'éditeur la fct à appeler quand l'enregistrement a réusi
            EditeurTags(self.fenetre, selection[0], self.apres_modification_tags)
        except ValueError as erreur:
            #Le fichier n'a pas pu être lu: la fenêtre d'édition ne s'ouvre pas
            messagebox.showerror("Erreur", str(erreur))

    def apres_modification_tags(self, morceau):
        """
        Rôle :
            Mettre à jour le tableau et la zone d'informations
            après l'enregistrement de nouveaux tags.

        Arguments :
            morceau (Track) :
                Morceau relu depuis le fichier modifié.

        Valeur renvoyée :
            Aucune.
        """
        if self.tableau.exists(morceau.path):
            valeurs = list(self.tableau.item(morceau.path, "values"))
            valeurs[1] = morceau.title
            valeurs[2] = morceau.artist
            valeurs[3] = morceau.album
            self.tableau.item(morceau.path, values=valeurs)
        self.afficher_metadonnees(None)

    def fichiers_du_tableau(self, parent=""):
        """
        Role :
            Lister les fichiers musicaux affiches dans le tableau, dans
            l'ordre d'affichage (sous-dossiers compris).
        Arguments :
            parent (str) : ligne dont on liste le contenu (la racine du
            tableau par defaut).
        Valeur renvoyee :
            list[str] : chemins des fichiers musicaux.
        """
        fichiers = []
        for ligne in self.tableau.get_children(parent):
            if os.path.isfile(ligne):
                fichiers.append(ligne)
            else:
                fichiers.extend(self.fichiers_du_tableau(ligne))
        return fichiers

    def lire_morceau_selectionne(self):
        """
        Role :
            Lancer la lecture des morceaux affiches dans le tableau, a
            partir du morceau selectionne, ou du premier s'il n'y a pas
            de selection. Les morceaux suivants s'enchainent.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        fichiers = self.fichiers_du_tableau()
        if not fichiers:
            messagebox.showwarning(
                "Lecture",
                "Aucun morceau à lire : choisissez un dossier ou un morceau.")
            return
        selection = self.tableau.selection()
        depart = 0
        if selection and selection[0] in fichiers:
            depart = fichiers.index(selection[0])
        self.demarrer_file(fichiers, depart, playlist=len(fichiers) > 1)

    def selection_differente(self):
        """
        Role :
            Indiquer si le morceau selectionne dans le tableau n'est pas
            celui qui est en cours de lecture.
        Arguments :
            Aucun.
        Valeur renvoyee :
            bool : True si un fichier est selectionne alors qu'une
            lecture est en cours sur un autre morceau.
        """
        if not self.file_lecture:
            return False
        selection = self.tableau.selection()
        return bool(selection) and os.path.isfile(selection[0]) \
            and selection[0] != self.file_lecture[self.index_lecture]

    def mettre_a_jour_bouton_lire(self, _evenement=None):
        """
        Role :
            Afficher sur le bouton principal l'action qu'il va faire :
            « Lire » (rien ne joue, ou un autre morceau est selectionne),
            « Pause » ou « Reprendre » (le morceau en cours).
        Arguments :
            _evenement (tkinter.Event ou None) : evenement de selection
            du tableau.
        Valeur renvoyee :
            Aucune.
        """
        if not self.file_lecture or self.selection_differente():
            texte = "▶  Lire"
        elif self.en_pause:
            texte = "▶  Reprendre"
        else:
            texte = "▮▮  Pause"
        self.bouton_lire.config(text=texte)

    def noter_clic(self, evenement):
        """
        Role :
            Memoriser l'endroit ou l'on appuie dans le tableau, pour
            distinguer un simple clic d'un glisser-deposer.
        Arguments :
            evenement (tkinter.Event) : appui sur le bouton de la souris.
        Valeur renvoyee :
            Aucune.
        """
        self.point_clic = (evenement.x, evenement.y)

    def lire_au_clic(self, evenement):
        """
        Role :
            Gerer un clic sur un autre morceau pendant une lecture (en
            cours ou en pause). Si la lecture vient de « Lire une
            playlist », le morceau est lu directement. Si elle a ete lancee
            avec le bouton « Lire » (playlist ou dossier ouvert), la lecture
            s'arrete et le bouton propose « Lire » pour le morceau choisi.
            Sans lecture en cours, ne rien faire. Un glisser-deposer n'est
            pas un clic.
        Arguments :
            evenement (tkinter.Event) : relachement du bouton de la souris.
        Valeur renvoyee :
            Aucune.
        """
        depart = self.point_clic
        self.point_clic = None
        if depart is None or not self.file_lecture:
            return
        if abs(evenement.x - depart[0]) > 4 or abs(evenement.y - depart[1]) > 4:
            return
        ligne = self.tableau.identify_row(evenement.y)
        if not ligne or not os.path.isfile(ligne):
            return
        if ligne == self.file_lecture[self.index_lecture]:
            return
        self.tableau.selection_set(ligne)
        if self.clic_direct:
            self.lire_morceau_selectionne()
        else:
            self.arreter_lecture()

    def lire_au_double_clic(self, evenement):
        """
        Role :
            Lire directement le morceau sur lequel on double-clique dans
            le tableau (les suivants s'enchainent), sauf s'il est deja
            en cours de lecture.
        Arguments :
            evenement (tkinter.Event) : double-clic dans le tableau.
        Valeur renvoyee :
            Aucune.
        """
        ligne = self.tableau.identify_row(evenement.y)
        if not ligne or not os.path.isfile(ligne):
            return
        if self.file_lecture and ligne == self.file_lecture[self.index_lecture]:
            return
        self.tableau.selection_set(ligne)
        self.lire_morceau_selectionne()

    def basculer_lecture(self):
        """
        Role :
            Bouton principal de lecture : lance la lecture a partir du
            morceau selectionne (ou du premier du tableau) si rien ne joue
            ou si un autre morceau est selectionne, sinon met en pause ou
            reprend la lecture du morceau en cours.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.file_lecture and not self.selection_differente():
            self.basculer_pause()
        else:
            self.lire_morceau_selectionne()

    def lire_playlist_audio(self):
        """
        Role :
            Choisir une playlist XSPF, afficher ses pistes dans le tableau
            et lancer sa lecture, piste par piste, depuis la premiere.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        chemins = self.afficher_playlist("Lire une playlist")
        if chemins is None:
            return
        if not chemins:
            messagebox.showwarning("Lecture", "Aucun fichier de cette playlist n'est lisible.")
            return
        self.demarrer_file(chemins, playlist=True)
        if self.file_lecture:
            self.clic_direct = True

    def demarrer_file(self, chemins, index=0, playlist=False):
        """
        Role :
            Lancer la lecture d'une liste de morceaux : le morceau
            d'indice donne est joue, puis les suivants s'enchainent.
        Arguments :
            chemins (list[str]) : chemins des fichiers musicaux a lire.
            index (int) : indice du morceau par lequel commencer.
            playlist (bool) : True pour une playlist : les boutons
            « precedent » et « suivant » sont alors affiches.
        Valeur renvoyee :
            Aucune.
        """
        direct = self.clic_direct and bool(self.file_lecture)
        self.arreter_lecture()
        self.clic_direct = direct
        self.file_lecture = list(chemins)
        self.index_lecture = index
        try:
            self.jouer_index(index)
            self.afficher_commandes(playlist)
            self.lancer_verification()
        except Exception as erreur:
            self.arreter_lecture()
            messagebox.showerror("Erreur de lecture", str(erreur))

    def afficher_commandes(self, playlist):
        """
        Role :
            Afficher la barre de progression et, pour une playlist, les
            boutons « precedent » et « suivant ».
        Arguments :
            playlist (bool) : True pour une playlist.
        Valeur renvoyee :
            Aucune.
        """
        self.ligne_progression.pack(fill="x", pady=(4, 0))
        if playlist:
            self.cale_gauche.pack_forget()
            self.cale_droite.pack_forget()
            self.bouton_precedent.pack(side="left", padx=4, before=self.bouton_lire)
            self.bouton_suivant.pack(side="left", padx=4, after=self.bouton_lire)

    def masquer_commandes(self):
        """
        Role :
            Masquer la barre de progression et les boutons
            « precedent » et « suivant ».
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        self.ligne_progression.pack_forget()
        self.bouton_precedent.pack_forget()
        self.bouton_suivant.pack_forget()
        self.cale_gauche.pack(side="left", before=self.bouton_lire)
        self.cale_droite.pack(side="left", after=self.bouton_lire)

    def jouer_index(self, index):
        """
        Role :
            Jouer le morceau d'indice donne dans la liste en cours, le
            marquer et le selectionner dans le tableau, et remettre la
            barre de progression a zero.
        Arguments :
            index (int) : indice du morceau dans la liste de lecture.
        Valeur renvoyee :
            Aucune.
        """
        chemin = self.file_lecture[index]
        self.initialiser_lecteur()
        self.lecteur.lire_morceau(chemin)
        self.index_lecture = index
        self.polls_inactifs = 0
        self.en_pause = False
        try:
            self.duree_courante = float(extract_metadata(chemin).duration)
        except (ValueError, OSError, TypeError):
            self.duree_courante = 0.0
        self.curseur_position.config(to=max(self.duree_courante, 1.0))
        self.curseur_position.set(0)
        self.label_ecoule.config(text="0:00")
        self.label_total.config(text=self.formater_temps(self.duree_courante))
        self.marquer_piste(chemin)
        if self.tableau.exists(chemin):
            self.tableau.selection_set(chemin)
            self.tableau.focus(chemin)
            self.tableau.see(chemin)
        self.mettre_a_jour_bouton_lire()
        self.afficher_etat_lecture()

    @staticmethod
    def formater_temps(secondes):
        """
        Role :
            Convertir une duree en secondes en texte « minutes:secondes ».
        Arguments :
            secondes (float) : duree en secondes.
        Valeur renvoyee :
            str : par exemple « 3:05 ».
        """
        total = int(secondes) if secondes > 0 else 0
        return f"{total // 60}:{total % 60:02d}"

    def marquer_piste(self, chemin):
        """
        Role :
            Marquer dans le tableau le morceau qui est joue en ajoutant
            « ▶ » devant son nom, et retirer le marquage du morceau
            precedent.
        Arguments :
            chemin (str ou None) : chemin du morceau a marquer, ou None
            pour retirer tout marquage.
        Valeur renvoyee :
            Aucune.
        """
        precedent = self.piste_marquee
        if precedent is not None and self.tableau.exists(precedent):
            self.tableau.item(precedent, text=os.path.basename(precedent))
        self.piste_marquee = None
        if chemin is not None and self.tableau.exists(chemin):
            self.tableau.item(chemin, text="▶ " + os.path.basename(chemin))
            self.piste_marquee = chemin

    def afficher_etat_lecture(self):
        """
        Role :
            Afficher dans la barre de lecture le morceau en cours, avec
            sa position dans la liste (par exemple « 3/12 ») et la
            mention « en pause » le cas echeant.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if not self.file_lecture:
            return
        chemin = self.file_lecture[self.index_lecture]
        nom = os.path.splitext(os.path.basename(chemin))[0]
        if len(nom) > 32:
            nom = nom[:31] + "…"
        texte = "Lecture : " + nom
        if len(self.file_lecture) > 1:
            texte += f"  ({self.index_lecture + 1}/{len(self.file_lecture)})"
        if self.en_pause:
            texte += "  - en pause"
        self.label_lecture.config(text=texte)

    def basculer_pause(self):
        """
        Role :
            Mettre la lecture en pause, ou la reprendre si elle est deja
            en pause. Sans effet si rien n'est en lecture.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.lecteur is None or not self.file_lecture:
            return
        if self.en_pause:
            self.lecteur.reprendre()
            self.en_pause = False
        else:
            self.lecteur.mettre_en_pause()
            self.en_pause = True
        self.mettre_a_jour_bouton_lire()
        self.afficher_etat_lecture()

    def piste_suivante(self):
        """
        Role :
            Passer au morceau suivant de la liste en cours (sans effet
            sur le dernier morceau).
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.index_lecture + 1 >= len(self.file_lecture):
            return
        self.changer_piste(self.index_lecture + 1)

    def piste_precedente(self):
        """
        Role :
            Revenir au debut du morceau en cours s'il est joue depuis
            plus de 3 secondes (ou s'il est le premier), sinon passer
            au morceau precedent.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if not self.file_lecture or self.lecteur is None:
            return
        if self.index_lecture == 0 or self.lecteur.position() > 3:
            self.changer_piste(self.index_lecture)
        else:
            self.changer_piste(self.index_lecture - 1)

    def changer_piste(self, index):
        """
        Role :
            Jouer le morceau d'indice donne et relancer la surveillance
            de la lecture.
        Arguments :
            index (int) : indice du morceau dans la liste de lecture.
        Valeur renvoyee :
            Aucune.
        """
        try:
            self.jouer_index(index)
            self.lancer_verification()
        except Exception as erreur:
            self.arreter_lecture()
            messagebox.showerror("Erreur de lecture", str(erreur))

    def debut_glisse(self, _evenement):
        """
        Role :
            Noter que l'utilisateur tient le curseur de progression :
            la mise a jour automatique est suspendue.
        Arguments :
            _evenement (tkinter.Event) : clic sur le curseur.
        Valeur renvoyee :
            Aucune.
        """
        self.glisse = True

    def pendant_glisse(self, _evenement):
        """
        Role :
            Afficher le temps correspondant a la position du curseur
            pendant que l'utilisateur le deplace.
        Arguments :
            _evenement (tkinter.Event) : deplacement du curseur.
        Valeur renvoyee :
            Aucune.
        """
        self.label_ecoule.config(text=self.formater_temps(self.curseur_position.get()))

    def fin_glisse(self, _evenement):
        """
        Role :
            Aller a la position choisie quand l'utilisateur relache le
            curseur de progression.
        Arguments :
            _evenement (tkinter.Event) : relachement du curseur.
        Valeur renvoyee :
            Aucune.
        """
        self.glisse = False
        self.aller_a_position(self.curseur_position.get())

    def aller_a_position(self, secondes):
        """
        Role :
            Aller a une position du morceau en cours. Si elle est a la
            fin du morceau ou au-dela, passer au morceau suivant (ou
            terminer la lecture s'il n'y en a plus).
        Arguments :
            secondes (float) : position voulue, en secondes.
        Valeur renvoyee :
            Aucune.
        """
        if self.lecteur is None or not self.file_lecture:
            return
        try:
            if self.lecteur.aller_a(secondes, self.duree_courante or None):
                if self.en_pause:
                    self.lecteur.mettre_en_pause()
                self.label_ecoule.config(text=self.formater_temps(secondes))
            elif self.index_lecture + 1 < len(self.file_lecture):
                self.jouer_index(self.index_lecture + 1)
                self.lancer_verification()
            else:
                self.terminer_lecture()
        except Exception as erreur:
            messagebox.showerror("Erreur de lecture",
                                 "Impossible de se deplacer dans ce morceau :\n" + str(erreur))

    def mettre_a_jour_progression(self):
        """
        Role :
            Deplacer le curseur de progression et le temps ecoule selon
            la position de la lecture (sauf si l'utilisateur le tient).
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.glisse or self.lecteur is None:
            return
        position = min(self.lecteur.position(), max(self.duree_courante, 1.0))
        self.curseur_position.set(position)
        self.label_ecoule.config(text=self.formater_temps(position))

    def terminer_lecture(self):
        """
        Role :
            Terminer la lecture apres le dernier morceau : arreter le
            son, retirer le marquage et masquer les commandes.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.tache_audio is not None:
            self.fenetre.after_cancel(self.tache_audio)
            self.tache_audio = None
        if self.lecteur is not None:
            self.lecteur.arreter()
        self.file_lecture = []
        self.index_lecture = 0
        self.en_pause = False
        self.clic_direct = False
        self.marquer_piste(None)
        self.masquer_commandes()
        self.mettre_a_jour_bouton_lire()
        self.label_lecture.config(text="Lecture : terminée")

    def lancer_verification(self):
        """
        Role :
            (Re)demarrer la surveillance de la lecture, en annulant celle
            qui serait deja programmee.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.tache_audio is not None:
            self.fenetre.after_cancel(self.tache_audio)
            self.tache_audio = None
        self.verifier_lecture()

    def verifier_lecture(self):
        """
        Role :
            Verifier la lecture sans bloquer Tkinter : mettre a jour la
            barre de progression et, quand un morceau est termine
            (3 verifications de suite sans son), lancer le suivant de
            la liste et l'afficher dans le tableau.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        self.tache_audio = None
        try:
            if self.en_pause:
                self.tache_audio = self.fenetre.after(200, self.verifier_lecture)
                return
            if self.lecteur is not None and self.lecteur.est_en_lecture():
                self.polls_inactifs = 0
                self.mettre_a_jour_progression()
                self.tache_audio = self.fenetre.after(200, self.verifier_lecture)
                return
            self.polls_inactifs += 1
            if self.polls_inactifs < 3:
                self.tache_audio = self.fenetre.after(200, self.verifier_lecture)
            elif self.index_lecture + 1 < len(self.file_lecture):
                self.jouer_index(self.index_lecture + 1)
                self.tache_audio = self.fenetre.after(200, self.verifier_lecture)
            else:
                self.terminer_lecture()
        except Exception as erreur:
            self.arreter_lecture()
            messagebox.showerror("Erreur de lecture", str(erreur))

    def arreter_lecture(self):
        """
        Role :
            Arreter la lecture, vider la liste de lecture, masquer les
            commandes et annuler la verification programmee. Appelee
            avant chaque nouvelle lecture et a la fermeture de la fenetre.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.tache_audio is not None:
            self.fenetre.after_cancel(self.tache_audio)
            self.tache_audio = None
        if self.lecteur is not None:
            self.lecteur.arreter()
        self.file_lecture = []
        self.index_lecture = 0
        self.en_pause = False
        self.clic_direct = False
        self.marquer_piste(None)
        self.masquer_commandes()
        self.mettre_a_jour_bouton_lire()
        self.label_lecture.config(text="Lecture : arrêtée")

    def initialiser_lecteur(self):
        """
        Role :
            Initialiser le lecteur audio uniquement au moment de son utilisation.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        if self.lecteur is None:
            self.lecteur = LecteurAudio()
            if self.volume != 1.0:
                self.lecteur.regler_volume(self.volume)

    def changer_volume(self, valeur):
        """
        Role :
            Appliquer le volume choisi avec le curseur : l'afficher en
            pourcentage, le memoriser et, si le lecteur existe, le lui
            transmettre. Le volume memorise est applique des la creation
            du lecteur.

        Arguments :
            valeur (str ou float) : position du curseur, de 0 a 100.

        Valeur renvoyee :
            Aucune.
        """
        pourcentage = int(round(float(valeur)))
        self.volume = pourcentage / 100
        self.label_volume.config(text=f"{pourcentage} %")
        if self.lecteur is not None:
            self.lecteur.regler_volume(self.volume)

    def fermer_fenetre(self):
        """
        Role :
            Liberer les ressources audio avant de fermer la fenetre.
        Arguments :
            Aucun.
        Valeur renvoyee :
            Aucune.
        """
        try:
            self.arreter_lecture()
            if self.lecteur is not None:
                self.lecteur.fermer()
        finally:
            self.fenetre.destroy()


# Lancement de l'application uniquement en execution directe
if __name__ == "__main__":

    # Creation de la fenetre principale
    fenetre = tk.Tk()

    # Creation de l'objet interface graphique
    application = MusicGUI(fenetre)

    # Affichage de la fenetre
    fenetre.mainloop()
