"""
Module : Interface graphique

Rôle :
    Fournir une interface graphique Tkinter pour le gestionnaire
    de fichiers musicaux MP3 et FLAC.

    L'interface permet de choisir un dossier ou un morceau,
    de parcourir une arborescence musicale, d'afficher les
    métadonnées, de générer une playlist au format XSPF
    et de lire des morceaux ou des playlists.
"""

import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import os
import sys

# Ajout du dossier src au chemin de recherche
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import des fonctions du projet
from library.explorateur import lister_fichiers_musicaux
from library.metadata import extract_metadata
from library.playlist_xspf import generer_playlist_par_defaut
from library.lecteur_audio import LecteurAudio


class MusicGUI:
    """
    Rôle :
        Représenter l'interface graphique du gestionnaire musical.

        Cette classe permet de parcourir les fichiers MP3 et FLAC,
        d'afficher leurs métadonnées et de générer des playlists XSPF.

    Attributs :
        fenetre : Fenêtre principale Tkinter.
        tableau : Arborescence des fichiers musicaux.
        cadre_tableau : Conteneur du tableau.
        barre_horizontale : Barre de défilement horizontale.
        zone_infos : Zone d'affichage des métadonnées.
    """

    def __init__(self, fenetre):
        """
        Rôle :
            Initialiser la fenêtre principale et les composants graphiques.

        Arguments :
            fenetre (tk.Tk) : Fenêtre principale de l'application.

        Valeur renvoyée :
            Aucune.
        """
        self.fenetre = fenetre
        self.lecteur = None
        self.tache_audio = None
        self.fenetre.protocol("WM_DELETE_WINDOW", self.fermer_fenetre)

        # Configuration de la fenêtre et des couleurs
        self.fenetre.title("Gestionnaire de musique MP3/FLAC")
        self.fenetre.geometry("1100x680")
        self.fenetre.minsize(780, 500)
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

        # En-tête de l'application
        entete = tk.Frame(self.fenetre, bg=fond)
        entete.pack(fill="x", padx=22, pady=16)
        tk.Label(entete, text="♫  Music Library", bg=fond, fg=texte,
                 font=("Segoe UI", 23, "bold")).pack(side="left")
        tk.Label(entete, text="MP3 / FLAC", bg=fond, fg="#c4b5fd",
                 font=("Segoe UI", 10, "bold")).pack(side="right")

        # Barre de lecture en bas de la fenêtre
        self.cadre_audio = tk.Frame(self.fenetre, bg=panneau)
        self.cadre_audio.pack(side="bottom", fill="x", padx=20, pady=(0, 16))
        self.label_lecture = tk.Label(self.cadre_audio,
                                      text="Lecture : arrêtée", bg=panneau,
                                      fg=secondaire, font=("Segoe UI", 11))
        self.label_lecture.pack(side="left", padx=16, pady=14)
        self.bouton_arreter = ttk.Button(self.cadre_audio,
                                        text="■  Arrêter la lecture",
                                        command=self.arreter_lecture)
        self.bouton_arreter.pack(side="right", padx=(4, 14), pady=10)
        self.bouton_lire = ttk.Button(self.cadre_audio, text="▶  Lire le morceau",
                                     style="Lecture.TButton",
                                     command=self.lire_morceau_selectionne)
        self.bouton_lire.pack(side="right", padx=4, pady=10)

        # Menu latéral et espace principal
        contenu = tk.Frame(self.fenetre, bg=fond)
        contenu.pack(fill="both", expand=True, padx=20, pady=(0, 14))
        menu = tk.Frame(contenu, bg=panneau, width=205)
        menu.pack(side="left", fill="y", padx=(0, 16))
        menu.pack_propagate(False)
        tk.Label(menu, text="BIBLIOTHÈQUE", bg=panneau, fg=secondaire,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(20, 10))
        self.bouton_dossier = ttk.Button(menu, text="Choisir un dossier",
                                         command=self.choisir_dossier)
        self.bouton_dossier.pack(fill="x", padx=12, pady=4)
        self.bouton_morceau = ttk.Button(menu, text="Choisir un morceau",
                                         command=self.choisir_morceau)
        self.bouton_morceau.pack(fill="x", padx=12, pady=4)
        ttk.Separator(menu).pack(fill="x", padx=14, pady=18)
        tk.Label(menu, text="PLAYLISTS", bg=panneau, fg=secondaire,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(0, 10))
        self.bouton_playlist = ttk.Button(menu, text="Générer la playlist",
                                          command=self.generer_playlist)
        self.bouton_playlist.pack(fill="x", padx=12, pady=4)
        self.bouton_lire_playlist = ttk.Button(menu, text="Lire une playlist",
                                               command=self.lire_playlist_audio)
        self.bouton_lire_playlist.pack(fill="x", padx=12, pady=4)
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
        infos = tk.Frame(self.zone_infos, bg=panneau)
        infos.pack(side="left", fill="both", expand=True)
        self.label_titre = ttk.Label(infos, text="Titre :", style="Infos.TLabel", wraplength=480)
        self.label_artiste = ttk.Label(infos, text="Artiste :", style="Infos.TLabel", wraplength=480)
        self.label_album = ttk.Label(infos, text="Album :", style="Infos.TLabel", wraplength=480)
        self.label_duree = ttk.Label(infos, text="Duree :", style="Infos.TLabel")
        for label in (self.label_titre, self.label_artiste, self.label_album, self.label_duree):
            label.pack(anchor="w", pady=3)

        # Tableau des fichiers et barres de défilement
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

    def choisir_morceau(self):
        """
        Rôle :
            Permettre à  l'utilisateur de choisir un fichier MP3 ou FLAC.

            Le fichier sélectionné est affiché dans le tableau
            avec ses métadonnées.

        Arguments :
            Aucun.

        Valeur renvoyée :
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

        # Récupération des métadonnées du morceau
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

        # Remplacement du contenu du tableau par le morceau choisi
        for ligne in self.tableau.get_children():
            self.tableau.delete(ligne)

        self.effacer_metadonnees()
        self.tableau.insert(
            "",
            "end",
            iid=fichier,
            text=os.path.basename(fichier),
            values=(
                os.path.splitext(fichier)[1].lower(),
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
        Rôle :
            Permettre à  l'utilisateur de sélectionner un dossier musical.

            Rechercher les fichiers MP3 et FLAC dans le dossier
            et ses sous-dossiers, puis afficher leur arborescence
            et leurs métadonnées dans le tableau.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        dossier = filedialog.askdirectory()

        if dossier:
            # Recherche des fichiers MP3 et FLAC
            fichiers = lister_fichiers_musicaux(dossier)

            # Suppression des anciennes lignes
            for ligne in self.tableau.get_children():
                self.tableau.delete(ligne)

            # Création du dossier principal
            racine = self.tableau.insert(
                "",
                "end",
                text=os.path.basename(os.path.normpath(dossier)),
                open=True
            )

            # Dictionnaire des dossiers déjà  créés
            dossiers = {".": racine}

            # Ajout des fichiers dans l'arborescence
            for fichier in fichiers:
                chemin_relatif = os.path.relpath(fichier, dossier)
                parties = chemin_relatif.split(os.sep)

                parent = racine
                chemin_dossier = "."

                # Création des sous-dossiers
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

                # Récupération du nom et du format
                nom = os.path.basename(fichier)
                format_fichier = os.path.splitext(fichier)[1].lower()

                # Récupération des métadonnées du fichier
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

                # Ajout du fichier musical avec ses métadonnées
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

            # Réinitialisation des informations
            self.effacer_metadonnees()

    def generer_playlist(self):
        """
        Rôle :
            Générer une playlist au format XSPF à  partir d'un dossier.

            Permettre à  l'utilisateur de choisir le dossier musical
            et l'emplacement d'enregistrement de la playlist.

            Afficher un message de confirmation ou d'erreur.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        dossier = filedialog.askdirectory(
            title="Choisir un dossier pour la playlist"
        )

        if not dossier:
            return

        try:
            # Choix du nom et de l'emplacement de la playlist
            chemin_sortie = filedialog.asksaveasfilename(
                title="Enregistrer la playlist XSPF",
                defaultextension=".xspf",
                filetypes=[("Playlists XSPF", "*.xspf")],
                initialfile="default_playlist.xspf"
            )

            if not chemin_sortie:
                return

            # Génération de la playlist à  l'emplacement choisi
            chemin_playlist = generer_playlist_par_defaut(
                dossier,
                chemin_sortie
            )

            messagebox.showinfo(
                "Playlist generee",
                f"La playlist a ete creee :\n{os.path.abspath(chemin_playlist)}"
            )

        except Exception as erreur:
            messagebox.showerror(
                "Erreur",
                f"Impossible de generer la playlist :\n{erreur}"
            )

    def effacer_metadonnees(self):
        """
        Rôle :
            Réinitialiser les informations du morceau sélectionné.

            Remettre les champs titre, artiste, album et durée
            à  leurs valeurs initiales.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.label_titre.config(text="Titre :")
        self.label_artiste.config(text="Artiste :")
        self.label_album.config(text="Album :")
        self.label_duree.config(text="Duree :")

    def afficher_metadonnees(self, event):
        """
        Rôle :
            Afficher les métadonnées du fichier musical sélectionné.

            Vérifier que l'élément sélectionné est un fichier,
            puis afficher son titre, son artiste, son album
            et sa durée dans la zone d'informations.

            Effacer les informations si un dossier est sélectionné.

        Arguments :
            event (tkinter.Event) :
                Événement déclenché lors de la sélection
                d'un élément du tableau.

        Valeur renvoyée :
            Aucune.
        """
        selection = self.tableau.selection()

        if selection:
            chemin = selection[0]

            # Vérification que la sélection est un fichier musical
            if not os.path.isfile(chemin):
                self.effacer_metadonnees()
                return

            try:
                morceau = extract_metadata(chemin)

                # Affichage des informations dans la fenêtre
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


    def initialiser_lecteur(self):
        """
        Rôle :
            Initialiser le lecteur audio uniquement au moment de son utilisation.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        if self.lecteur is None:
            self.lecteur = LecteurAudio()

    def lire_morceau_selectionne(self):
        """
        Rôle :
            Lire le fichier musical sélectionné dans le tableau.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        selection = self.tableau.selection()
        if not selection or not os.path.isfile(selection[0]):
            messagebox.showwarning("Lecture", "Sélectionnez un morceau musical.")
            return

        try:
            self.arreter_lecture()
            self.initialiser_lecteur()
            self.lecteur.lire_morceau(selection[0])
            self.label_lecture.config(text="Lecture : en cours")
            self.verifier_lecture()
        except Exception as erreur:
            self.arreter_lecture()
            messagebox.showerror("Erreur de lecture", str(erreur))

    def lire_playlist_audio(self):
        """
        Rôle :
            Choisir une playlist XSPF et lancer sa lecture.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        chemin = filedialog.askopenfilename(
            title="Choisir une playlist",
            filetypes=[("Playlists XSPF", "*.xspf")]
        )
        if not chemin:
            return

        try:
            self.arreter_lecture()
            self.initialiser_lecteur()
            self.lecteur.lire_playlist(chemin)
            self.label_lecture.config(text="Lecture : playlist en cours")
            self.verifier_lecture()
        except Exception as erreur:
            self.arreter_lecture()
            messagebox.showerror("Erreur de lecture", str(erreur))

    def verifier_lecture(self):
        """
        Rôle :
            Vérifier la lecture et enchaîner les morceaux sans bloquer Tkinter.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        self.tache_audio = None
        try:
            if self.lecteur is not None and self.lecteur.morceau_suivant():
                self.tache_audio = self.fenetre.after(200, self.verifier_lecture)
            else:
                self.label_lecture.config(text="Lecture : terminée")
        except Exception as erreur:
            self.arreter_lecture()
            messagebox.showerror("Erreur de lecture", str(erreur))

    def arreter_lecture(self):
        """
        Rôle :
            Arrêter la lecture et annuler la vérification programmée.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        if self.tache_audio is not None:
            self.fenetre.after_cancel(self.tache_audio)
            self.tache_audio = None
        if self.lecteur is not None:
            self.lecteur.arreter()
        self.label_lecture.config(text="Lecture : arrêtée")

    def fermer_fenetre(self):
        """
        Rôle :
            Libérer les ressources audio avant de fermer la fenêtre.
        Arguments :
            Aucun.
        Valeur renvoyée :
            Aucune.
        """
        try:
            self.arreter_lecture()
            if self.lecteur is not None:
                self.lecteur.fermer()
        finally:
            self.fenetre.destroy()


# Lancement de l'application uniquement en exécution directe
if __name__ == "__main__":

    # Création de la fenêtre principale
    fenetre = tk.Tk()

    # Création de l'objet interface graphique
    application = MusicGUI(fenetre)

    # Affichage de la fenêtre
    fenetre.mainloop()
