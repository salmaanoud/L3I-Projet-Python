# PyTunes : gestion de fichiers audio et de playlists en Python

Projet de la mineure Python, L3 Informatique, CY Cergy Paris Université (semestre 5, 2026-2027).

Application de gestion de fichiers audio **MP3** et **FLAC** : extraction et modification des métadonnées, génération et lecture de playlists au format **XSPF**, lecture audio, gestion des pochettes d'albums, informations d'album et paroles par Internet. Elle s'utilise en mode console (CLI) et en mode graphique (GUI), selon les fonctionnalités disponibles dans chaque mode.

## Équipe

Groupe projet 03, encadré par Jean-Luc BOURDON :

- ANOUD Salma
- LAIFAOUI Ines
- SIMYA Meriem

## Répartition du travail

**Meriem SIMYA** : classe `Track` (`track.py`), extraction et écriture des métadonnées MP3 (ID3) et FLAC (Vorbis) (`metadata.py`), mode console avec les options `-f`, `-d`, `-o` et `-h` (`cli.py`), modification des tags en console et dans l'interface graphique (`editeur_tags.py`), composition d'une playlist par glisser-déposer (`composeur_playlist.py`), réglage du volume, pause, reprise et arrêt au clavier en console, outils de test (`outils_audio.py`), dépôt Moodle.

**Ines LAIFAOUI** : exploration récursive d'un dossier avec filtre sur l'extension et le type MIME (`explorateur.py`), génération, lecture et validation de playlists XSPF (`playlist_xspf.py`), informations d'album et paroles par Internet en console et dans l'interface graphique (`api_web.py`, `fenetre_infos_album.py`), barre de lecture avec morceau suivant et précédent.

**Salma ANOUD** : interface graphique Tkinter (`gui.py`) : fenêtre, arborescence et affichage des métadonnées, lecture audio MP3 et FLAC (`lecteur_audio.py`), option `-p` en console et lecture dans l'interface graphique, réouverture d'une playlist enregistrée, extraction, recherche, affichage et sauvegarde des pochettes d'albums (`pochette.py`).

La documentation du code, les tests automatiques (chacun teste son propre code), le README et le rapport ont été faits ensemble.

## Fonctionnalités

- Extraction des métadonnées d'un fichier MP3 ou FLAC : titre, artiste, album, durée
- Modification et enregistrement des tags (titre, artiste, album) en console et dans l'interface graphique
- Exploration récursive d'un dossier : un fichier n'est retenu que si son extension et son type MIME (lu dans le contenu du fichier) correspondent à un MP3 ou un FLAC
- Génération, lecture et validation de playlists XSPF
- Composition d'une playlist par glisser-déposer dans l'interface graphique
- Mode console avec les options `-f`, `-d`, `-p`, `-o`, `-i`, `--title`, `--artist`, `--album` et `-h`, et des messages d'erreur clairs
- Lecture d'un morceau ou d'une playlist en console (`-p`), pilotée au clavier : `p` pause, `r` reprise, `s` arrêt
- Informations de l'album et paroles par Internet (MusicBrainz et lyrics.ovh), en console (`-i`) et dans l'interface graphique
- Interface graphique avec arborescence, tableau des morceaux et affichage des métadonnées
- Lecture audio des fichiers MP3 et FLAC dans l'interface graphique, avec réglage du volume
- Lecture successive des morceaux d'une playlist XSPF, avec pause, morceau suivant et précédent, barre de progression et temps écoulé
- Extraction et affichage des pochettes intégrées aux fichiers MP3 et FLAC
- Recherche de pochettes sur Internet avec MusicBrainz et Cover Art Archive
- Sauvegarde des pochettes au format JPEG après confirmation de l'utilisateur

## Installation

Le projet est écrit en Python 3 et utilise les bibliothèques suivantes :

- `mutagen` : lecture et écriture des métadonnées, extraction des pochettes intégrées
- `pygame-ce` : lecture des fichiers audio MP3 et FLAC
- `Pillow` : traitement, affichage et sauvegarde des images
- `tkinter` : interface graphique, fourni avec les installations standard de Python sous Windows

Les accès à Internet (MusicBrainz, Cover Art Archive, lyrics.ovh) se font avec la bibliothèque standard, sans clé d'API.

1. Récupérer le projet :

```
git clone https://github.com/salmaanoud/L3I-Projet-Python.git
cd L3I-Projet-Python
```

2. Créer un environnement virtuel et l'activer (sous Linux ou macOS, remplacer la dernière ligne par `source venv/bin/activate`) :

```
python -m venv venv
venv\Scripts\activate
```

3. Installer les bibliothèques :

```
pip install mutagen pygame-ce Pillow
```

Sous certaines distributions Linux, Tkinter doit être installé séparément.

## Utilisation

### Mode console

Depuis le dossier `src/cli` :

```
python cli.py -h
python cli.py -f morceau.mp3
python cli.py -f morceau.mp3 --title "Nouveau titre" --artist "Artiste"
python cli.py -f morceau.mp3 --album=
python cli.py -f morceau.mp3 -i
python cli.py -d ./musique
python cli.py -d ./musique -o playlist.xspf
python cli.py -p morceau.mp3
python cli.py -p playlist.xspf
```

- `-h` : affiche l'aide
- `-f` : affiche les métadonnées d'un fichier
- `--title`, `--artist`, `--album` : avec `-f`, enregistrent de nouveaux tags dans le fichier ; pour effacer un tag, écrire `--album=` (valeur vide). La forme `--album ""` fonctionne aussi, sauf sous Windows PowerShell 5.1 qui supprime les arguments vides
- `-i` : avec `-f`, affiche aussi les informations de l'album et les paroles (Internet requis). Elle ne se combine pas avec `--title`, `--artist` ni `--album`
- `-d` : analyse un dossier, sous-dossiers compris
- `-o` : avec `-d`, génère aussi une playlist XSPF
- `-p` : joue un fichier MP3 ou FLAC, ou toutes les pistes d'une playlist `.xspf`

Pendant la lecture avec `-p`, on pilote le morceau au clavier : `p` met en pause, `r` reprend, `s` arrête la lecture. Sous Windows la touche est prise en compte tout de suite ; sous Linux et macOS, il faut la valider avec Entrée.

Sans paramètre, le programme affiche un message d'erreur qui propose `-h`. Les options `-f`, `-d` et `-p` sont exclusives.

### Mode graphique

Depuis le dossier `src/gui` :

```
python gui.py
```

Le menu de gauche est organisé en trois parties : Bibliothèque, Playlists et Internet. L'interface graphique permet de :

- Choisir un dossier (exploré récursivement) ou un morceau avec « Choisir un dossier » et « Choisir un morceau ».
- Consulter les métadonnées des morceaux dans le tableau et le panneau « Informations du morceau ».
- Modifier les tags (titre, artiste, album) du morceau sélectionné avec « Modifier les tags » (Entrée pour enregistrer, Échap pour annuler).
- Générer une playlist XSPF avec « Générer la playlist ».
- Ouvrir une playlist XSPF avec « Ouvrir une playlist » : elle s'affiche dans le tableau.
- Lire un morceau avec le bouton « Lire » (qui devient « Pause » puis « Reprendre »), ou en double-cliquant sur sa ligne. Les morceaux suivants s'enchaînent.
- Lire les morceaux d'une playlist successivement avec « Lire une playlist » : la lecture démarre tout de suite, les boutons « précédent » et « suivant » (les deux flèches de chaque côté du bouton « Lire ») passent au morceau précédent ou suivant, la barre de progression permet de se déplacer dans le morceau (temps écoulé et durée affichés), et un clic sur un autre morceau le lit directement.
- Régler le volume avec le curseur « Volume », pendant la lecture ou avant de lancer un morceau.
- Composer une playlist : glisser des morceaux (ou un dossier entier) du tableau vers le panneau « Ma playlist », réorganiser l'ordre en glissant les lignes, puis « Enregistrer la playlist » (format XSPF). Les boutons « Ajouter la sélection », « Retirer » et « Vider » font la même chose sans la souris, et la touche Suppr retire la ligne sélectionnée.
- Afficher les informations de l'album et les paroles avec « Infos de l'album » (Internet requis).
- Afficher la pochette intégrée au morceau sélectionné.
- Rechercher une pochette sur Internet avec « Chercher une pochette » si aucune pochette n'est affichée.
- Sauvegarder la pochette dans le dossier du morceau sous le nom `cover.jpg`, après confirmation.

Une connexion Internet est nécessaire pour la recherche de pochettes en ligne, pour les informations d'album et pour les paroles.

## Tests automatiques

Depuis la racine du projet, exécuter :

```
python -m unittest discover -s src/tests-auto -v
```

Les tests vérifient notamment l'exploration des dossiers, les métadonnées et l'écriture des tags, les playlists, le mode console (options, lecture et touches), l'interface graphique, la lecture audio, le volume et la gestion des pochettes. Les tests de l'interface graphique demandent que Tkinter soit installé.

## Documentation

La documentation du code est générée avec Doxygen à partir des docstrings. Elle se trouve déjà dans le dépôt : ouvrir `doc/documentation/html/index.html` dans un navigateur.

Pour la régénérer (Doxygen doit être installé), depuis la racine du projet :

```
doxygen doc/Doxyfile
```

## Organisation du dépôt

```
doc/
  Doxyfile        configuration de Doxygen
  documentation/  documentation générée (html/index.html)
  rapport/        rapport du projet
  diaporama/      diaporama de la soutenance
  demonstration/  vidéo de démonstration
src/
  library/        modules de gestion des fichiers musicaux
  cli/            mode console
  gui/            interface graphique (Tkinter)
  tests-auto/     tests automatiques
README.md
```
