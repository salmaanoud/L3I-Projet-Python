"""
composeur_playlist.py

Nom : composeur_playlist.py
Role : Fournir le panneau « Ma playlist » de l'interface graphique. On y
       glisse des morceaux (ou un dossier entier) depuis le tableau de la
       bibliothèque, on réorganise l'ordre en glissant les lignes, puis on
       enregistre la playlist au format XSPF.
       Le glisser-déposer est écrit avec les événements de la souris de
       Tkinter (aucune bibliothèque externe). Les boutons « Ajouter la
       sélection », « Retirer » et « Vider » offrent la même chose sans
       la souris.
Auteur : SIMYA Meriem
Version : 1.0 - 29/11/2026
Licence : usage pedagogique (L3)
Compilation : aucune (Python interprete)
Execution : ce module est utilisé par gui.py (panneau « Ma playlist »)
"""

import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Ajout du dossier src au chemin de recherche
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.explorateur import lister_fichiers_musicaux
from library.metadata import EXTENSIONS_SUPPORTEES, extract_metadata
from library.playlist_xspf import (
    creer_playlist,
    piste_depuis_fichier,
    valider_playlist,
)

# Couleurs de l'interface (les mêmes que dans gui.py)
FOND = "#111827"
PANNEAU = "#1e293b"
TEXTE = "#f1f5f9"
SECONDAIRE = "#b4bfd0"
VIOLET = "#7c3aed"

# Distance (en pixels) à partir de laquelle un clic maintenu devient un glissement
SEUIL_GLISSEMENT = 6


class ComposeurPlaylist(tk.Frame):
    """
    Rôle :
        Panneau de composition d'une playlist : liste ordonnée de
        morceaux alimentée par glisser-déposer depuis le tableau de la
        bibliothèque, et enregistrement au format XSPF.

    Attributs :
        arbre (ttk.Treeview) : liste des morceaux de la playlist.
        source (ttk.Treeview) : tableau de la bibliothèque d'où l'on
            glisse les morceaux (None tant que activer_glisser n'a
            pas été appelée).
        label_compteur (tk.Label) : nombre de morceaux de la playlist.

    Prototypes des méthodes :
        activer_glisser(self, source)
        chemins(self)
        ajouter(self, chemins, index=None)
        deposer(self, elements, index=None)
        _fichiers_du_tableau(self, iids)
        deplacer(self, iids, index=None)
        ajouter_selection_source(self)
        retirer_selection(self)
        vider(self)
        enregistrer(self)
    """

    def __init__(self, parent):
        """
        Rôle :
            Construire le panneau (titre, liste, compteur et boutons).

        Arguments :
            parent (tkinter.Misc) :
                Conteneur dans lequel le panneau est placé.

        Valeur renvoyée :
            Aucune.
        """
        super().__init__(parent, bg=PANNEAU, width=270)
        self.pack_propagate(False)

        self.source = None
        self._chemins = {}
        self._compteur_iid = 0
        self._glisse = None
        self._fantome = None

        tk.Label(self, text="MA PLAYLIST", bg=PANNEAU, fg=SECONDAIRE,
                 font=("Segoe UI", 10, "bold")).pack(
            anchor="w", padx=14, pady=(14, 2))
        tk.Label(self, text="Glissez des morceaux ou un dossier ici",
                 bg=PANNEAU, fg=SECONDAIRE, font=("Segoe UI", 9),
                 wraplength=240, justify="left").pack(
            anchor="w", padx=14, pady=(0, 8))

        cadre = tk.Frame(self, bg=PANNEAU)
        cadre.pack(fill="both", expand=True, padx=10)
        self.arbre = ttk.Treeview(cadre, columns=("titre", "duree"),
                                  show="headings", selectmode="extended", height=4)
        self.arbre.heading("titre", text="Morceau")
        self.arbre.heading("duree", text="Durée")
        self.arbre.column("titre", width=170, minwidth=80)
        self.arbre.column("duree", width=50, minwidth=40, anchor="center")
        barre = ttk.Scrollbar(cadre, orient="vertical", command=self.arbre.yview)
        self.arbre.configure(yscrollcommand=barre.set)
        barre.pack(side="right", fill="y")
        self.arbre.pack(side="left", fill="both", expand=True)

        self.label_compteur = tk.Label(self, text="", bg=PANNEAU, fg=SECONDAIRE,
                                       font=("Segoe UI", 9))
        self.label_compteur.pack(anchor="w", padx=14, pady=(6, 2))

        self.bouton_ajouter = ttk.Button(self, text="Ajouter la sélection",
                                         command=self.ajouter_selection_source)
        self.bouton_ajouter.pack(fill="x", padx=12, pady=2)
        self.bouton_retirer = ttk.Button(self, text="Retirer",
                                         command=self.retirer_selection)
        self.bouton_retirer.pack(fill="x", padx=12, pady=2)
        self.bouton_vider = ttk.Button(self, text="Vider",
                                       command=self.vider)
        self.bouton_vider.pack(fill="x", padx=12, pady=2)
        self.bouton_enregistrer = ttk.Button(self, text="Enregistrer la playlist",
                                             style="Lecture.TButton",
                                             command=self.enregistrer)
        self.bouton_enregistrer.pack(fill="x", padx=12, pady=(2, 12))

        # Réorganisation dans la liste : glisser une ligne vers une autre place
        self.arbre.bind("<ButtonPress-1>", self._presser, add="+")
        self.arbre.bind("<B1-Motion>", self._bouger, add="+")
        self.arbre.bind("<ButtonRelease-1>", self._relacher, add="+")
        self.arbre.bind("<Delete>", lambda evenement: self.retirer_selection())

        self._maj_compteur()

    # ------------------------------------------------------------------
    # Contenu de la playlist
    # ------------------------------------------------------------------

    def activer_glisser(self, source):
        """
        Rôle :
            Relier le panneau au tableau de la bibliothèque : on pourra
            ensuite glisser ses lignes (morceaux ou dossiers) vers la
            liste de la playlist.

        Arguments :
            source (ttk.Treeview) :
                Tableau dont les identifiants de ligne sont les chemins
                des fichiers et des dossiers.

        Valeur renvoyée :
            Aucune.
        """
        self.source = source
        source.bind("<ButtonPress-1>", self._presser, add="+")
        source.bind("<B1-Motion>", self._bouger, add="+")
        source.bind("<ButtonRelease-1>", self._relacher, add="+")

    def chemins(self):
        """
        Rôle :
            Donner les chemins des morceaux de la playlist, dans l'ordre
            affiché.

        Arguments :
            Aucun.

        Valeur renvoyée :
            list[str] : chemins des fichiers audio.
        """
        return [self._chemins[iid] for iid in self.arbre.get_children()]

    def _infos_morceau(self, chemin):
        """
        Rôle :
            Préparer le texte affiché pour un morceau : « artiste - titre »
            et durée. Si le fichier est illisible, le nom du fichier est
            utilisé.

        Arguments :
            chemin (str) :
                Chemin du fichier audio.

        Valeur renvoyée :
            tuple[str, str] : (texte du morceau, durée « m:ss » ou "").
        """
        nom = os.path.basename(chemin)
        try:
            morceau = extract_metadata(chemin)
        except (ValueError, OSError):
            return nom, ""
        titre = morceau.title or nom
        if morceau.artist:
            titre = f"{morceau.artist} - {titre}"
        minutes = int(morceau.duration // 60)
        secondes = int(morceau.duration % 60)
        return titre, f"{minutes}:{secondes:02d}"

    def ajouter(self, chemins, index=None):
        """
        Rôle :
            Ajouter des fichiers audio à la playlist. Les éléments qui
            ne sont pas des fichiers MP3 ou FLAC existants sont ignorés.
            Un même morceau peut figurer plusieurs fois.

        Arguments :
            chemins (list[str]) :
                Chemins des fichiers à ajouter.
            index (int ou None) :
                Position d'insertion ; None pour ajouter à la fin.

        Valeur renvoyée :
            int : nombre de morceaux réellement ajoutés.
        """
        ajoutes = 0
        for chemin in chemins:
            extension = os.path.splitext(chemin)[1].lower()
            if extension not in EXTENSIONS_SUPPORTEES or not os.path.isfile(chemin):
                continue
            titre, duree = self._infos_morceau(chemin)
            iid = f"p{self._compteur_iid}"
            self._compteur_iid += 1
            self._chemins[iid] = chemin
            position = "end" if index is None else index + ajoutes
            self.arbre.insert("", position, iid=iid, values=(titre, duree))
            ajoutes += 1
        self._maj_compteur()
        return ajoutes

    def deposer(self, elements, index=None):
        """
        Rôle :
            Ajouter à la playlist des éléments glissés depuis la
            bibliothèque. Un fichier est ajouté tel quel ; un dossier
            est remplacé par tous les MP3 et FLAC qu'il contient
            (sous-dossiers compris).

        Arguments :
            elements (list[str]) :
                Chemins de fichiers ou de dossiers.
            index (int ou None) :
                Position d'insertion ; None pour ajouter à la fin.

        Valeur renvoyée :
            int : nombre de morceaux ajoutés.
        """
        fichiers = []
        for element in elements:
            if os.path.isdir(element):
                fichiers.extend(lister_fichiers_musicaux(element))
            else:
                fichiers.append(element)
        return self.ajouter(fichiers, index)

    def deplacer(self, iids, index=None):
        """
        Rôle :
            Changer l'ordre de la playlist : placer des lignes à une
            nouvelle position, en gardant leur ordre relatif.

        Arguments :
            iids (list[str]) :
                Identifiants des lignes de la playlist à déplacer.
            index (int ou None) :
                Position cible, comptée dans la liste avant le
                déplacement ; None pour placer à la fin.

        Valeur renvoyée :
            Aucune.
        """
        enfants = list(self.arbre.get_children())
        a_deplacer = [iid for iid in enfants if iid in iids]
        if not a_deplacer:
            return
        if index is None:
            index = len(enfants)
        # les lignes déplacées situées avant la cible ne comptent plus
        index -= sum(1 for iid in a_deplacer if enfants.index(iid) < index)
        restantes = [iid for iid in enfants if iid not in a_deplacer]
        nouvel_ordre = restantes[:index] + a_deplacer + restantes[index:]
        for position, iid in enumerate(nouvel_ordre):
            self.arbre.move(iid, "", position)

    def _fichiers_du_tableau(self, iids):
        """
        Rôle :
            Transformer des lignes du tableau de la bibliothèque en
            chemins de fichiers : une ligne de fichier donne son chemin,
            une ligne de dossier (qui a des lignes enfants) est remplacée
            par tous les fichiers qu'elle contient, sous-dossiers compris.

        Arguments :
            iids (list[str]) :
                Identifiants des lignes du tableau.

        Valeur renvoyée :
            list[str] : chemins des fichiers, dans l'ordre d'affichage.
        """
        fichiers = []
        for iid in iids:
            enfants = self.source.get_children(iid) if self.source.exists(iid) else ()
            if enfants:
                fichiers.extend(self._fichiers_du_tableau(enfants))
            else:
                fichiers.append(iid)
        return fichiers

    def ajouter_selection_source(self):
        """
        Rôle :
            Ajouter à la playlist les éléments sélectionnés dans le
            tableau de la bibliothèque (alternative au glisser-déposer).

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        selection = list(self.source.selection()) if self.source is not None else []
        if not selection:
            messagebox.showwarning(
                "Ma playlist",
                "Sélectionnez d'abord des morceaux dans la bibliothèque.")
            return
        self.deposer(self._fichiers_du_tableau(selection))

    def retirer_selection(self):
        """
        Rôle :
            Retirer de la playlist les morceaux sélectionnés dans la
            liste (les fichiers ne sont pas touchés).

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        for iid in self.arbre.selection():
            self._chemins.pop(iid, None)
            self.arbre.delete(iid)
        self._maj_compteur()

    def vider(self):
        """
        Rôle :
            Retirer tous les morceaux de la playlist.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        self.arbre.delete(*self.arbre.get_children())
        self._chemins.clear()
        self._maj_compteur()

    def _maj_compteur(self):
        """
        Rôle :
            Mettre à jour le texte indiquant le nombre de morceaux.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        nombre = len(self._chemins)
        mot = "morceaux" if nombre > 1 else "morceau"
        self.label_compteur.config(text=f"{nombre} {mot}")

    # ------------------------------------------------------------------
    # Enregistrement
    # ------------------------------------------------------------------

    def enregistrer(self):
        """
        Rôle :
            Enregistrer la playlist composée au format XSPF : demander
            l'emplacement, écrire le fichier avec les métadonnées de
            chaque morceau, puis afficher le résultat de la validation.

        Arguments :
            Aucun.

        Valeur renvoyée :
            str ou None : chemin du fichier créé, None si la playlist
            est vide, si l'enregistrement est annulé ou en cas d'erreur.
        """
        chemins = self.chemins()
        if not chemins:
            messagebox.showwarning(
                "Ma playlist",
                "La playlist est vide : glissez d'abord des morceaux dedans.")
            return None

        sortie = filedialog.asksaveasfilename(
            title="Enregistrer la playlist XSPF",
            defaultextension=".xspf",
            filetypes=[("Playlists XSPF", "*.xspf")],
            initialfile="ma_playlist.xspf")
        if not sortie:
            return None

        try:
            creer_playlist([piste_depuis_fichier(chemin) for chemin in chemins],
                           sortie)
            valide, erreurs = valider_playlist(sortie)
        except OSError as erreur:
            messagebox.showerror(
                "Erreur", f"Impossible d'enregistrer la playlist :\n{erreur}")
            return None

        message = (f"La playlist a été enregistrée :\n{os.path.abspath(sortie)}"
                   f"\n\n{len(chemins)} morceau(x).")
        if valide:
            message += "\nLe fichier est valide."
        else:
            message += "\nAttention, le fichier n'est pas valide :\n- "
            message += "\n- ".join(erreurs)
        messagebox.showinfo("Playlist enregistrée", message)
        return sortie

    # ------------------------------------------------------------------
    # Glisser-déposer (événements de la souris)
    # ------------------------------------------------------------------

    def _presser(self, evenement):
        """
        Rôle :
            Début d'un clic dans le tableau ou dans la liste : mémoriser
            d'où part un éventuel glissement.

            Si on appuie sur une ligne faisant partie d'une sélection
            multiple, la sélection est conservée pour pouvoir glisser
            tous les éléments d'un coup.

        Arguments :
            evenement (tkinter.Event) :
                Clic gauche enfoncé.

        Valeur renvoyée :
            str ou None : "break" pour garder la sélection multiple,
            None sinon.
        """
        widget = evenement.widget
        ligne = widget.identify_row(evenement.y)
        selection = list(widget.selection())
        multiple = bool(ligne) and ligne in selection and len(selection) > 1
        self._glisse = {
            "origine": widget,
            "x": evenement.x_root,
            "y": evenement.y_root,
            "ligne": ligne,
            "elements": selection if multiple else None,
            "actif": False,
            "abandon": False,
        }
        return "break" if multiple else None

    def _bouger(self, evenement):
        """
        Rôle :
            Souris déplacée bouton enfoncé : démarrer le glissement
            quand la souris s'est assez éloignée, puis faire suivre
            la petite étiquette qui accompagne le curseur.

        Arguments :
            evenement (tkinter.Event) :
                Déplacement de la souris, bouton gauche enfoncé.

        Valeur renvoyée :
            Aucune.
        """
        etat = self._glisse
        if etat is None or etat["origine"] is not evenement.widget:
            return
        if not etat["actif"]:
            deplacement = (abs(evenement.x_root - etat["x"])
                           + abs(evenement.y_root - etat["y"]))
            if deplacement < SEUIL_GLISSEMENT:
                return
            etat["actif"] = True
            if etat["elements"] is None:
                selection = list(evenement.widget.selection())
                if etat["ligne"] and etat["ligne"] not in selection:
                    selection = [etat["ligne"]]
                etat["elements"] = selection
            if not etat["elements"]:
                etat["abandon"] = True
                return
            self._creer_fantome(len(etat["elements"]))
        if self._fantome is not None:
            self._fantome.geometry(f"+{evenement.x_root + 14}+{evenement.y_root + 14}")

    def _relacher(self, evenement):
        """
        Rôle :
            Bouton relâché : si le glissement se termine au-dessus de la
            liste de la playlist, ajouter les éléments (glissement depuis
            la bibliothèque) ou les déplacer (glissement dans la liste).

        Arguments :
            evenement (tkinter.Event) :
                Bouton gauche relâché.

        Valeur renvoyée :
            Aucune.
        """
        etat = self._glisse
        if etat is None or etat["origine"] is not evenement.widget:
            return
        self._glisse = None
        if not etat["actif"]:
            return
        self._detruire_fantome()
        if etat["abandon"] or not self._sur_liste(evenement.x_root, evenement.y_root):
            return
        index = self._index_depot(evenement.y_root)
        if etat["origine"] is self.arbre:
            self.deplacer(etat["elements"], index)
        else:
            self.deposer(self._fichiers_du_tableau(etat["elements"]), index)

    def _creer_fantome(self, nombre):
        """
        Rôle :
            Créer la petite fenêtre sans bordure qui suit le curseur
            pendant le glissement.

        Arguments :
            nombre (int) :
                Nombre d'éléments glissés.

        Valeur renvoyée :
            Aucune.
        """
        self._detruire_fantome()
        fantome = tk.Toplevel(self)
        fantome.overrideredirect(True)
        fantome.attributes("-topmost", True)
        texte = "1 élément" if nombre == 1 else f"{nombre} éléments"
        tk.Label(fantome, text="♫  " + texte, bg=VIOLET, fg=TEXTE,
                 font=("Segoe UI", 10, "bold"), padx=10, pady=4).pack()
        self._fantome = fantome

    def _detruire_fantome(self):
        """
        Rôle :
            Supprimer l'étiquette qui suit le curseur, si elle existe.

        Arguments :
            Aucun.

        Valeur renvoyée :
            Aucune.
        """
        if self._fantome is not None:
            self._fantome.destroy()
            self._fantome = None

    def _sur_liste(self, x_root, y_root):
        """
        Rôle :
            Dire si un point de l'écran se trouve au-dessus de la liste
            de la playlist.

        Arguments :
            x_root (int) :
                Abscisse du point, dans l'écran.
            y_root (int) :
                Ordonnée du point, dans l'écran.

        Valeur renvoyée :
            bool : True si le point est dans la liste.
        """
        gauche = self.arbre.winfo_rootx()
        haut = self.arbre.winfo_rooty()
        return (gauche <= x_root < gauche + self.arbre.winfo_width()
                and haut <= y_root < haut + self.arbre.winfo_height())

    def _index_depot(self, y_root):
        """
        Rôle :
            Calculer la position d'insertion correspondant à la hauteur
            de la souris : avant la ligne survolée si on est dans sa
            moitié haute, après sinon, à la fin si on est sous la
            dernière ligne.

        Arguments :
            y_root (int) :
                Ordonnée de la souris, dans l'écran.

        Valeur renvoyée :
            int ou None : position d'insertion, None pour la fin.
        """
        y = y_root - self.arbre.winfo_rooty()
        ligne = self.arbre.identify_row(y)
        if not ligne:
            return None
        index = self.arbre.index(ligne)
        boite = self.arbre.bbox(ligne)
        if boite and y > boite[1] + boite[3] / 2:
            index += 1
        return index
