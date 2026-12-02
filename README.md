# PyTunes : gestion de fichiers audio et de playlists en Python

Projet de la mineure Python, L3 Informatique, CY Cergy Paris Université (semestre 5, 2026-2027).

Application de gestion de fichiers audio **MP3** et **FLAC**, permettant l'extraction des métadonnées, la génération de playlists au format **XSPF**, la lecture audio et la gestion des pochettes d'albums, en mode console (CLI) et en mode graphique (GUI), selon les fonctionnalités disponibles dans chaque mode.

## Équipe

Groupe : Groupe projet 03

| Nom | Prénom |
|---|---|
| ANOUD | Salma |
| LAIFAOUI | Ines |
| SIMYA | Meriem |

## Répartition du travail

| Membre | Travail réalisé |
|---|---|
| **Meriem SIMYA** | Classe `Track` (`track.py`), extraction des métadonnées MP3 (ID3) et FLAC (Vorbis) (`metadata.py`), mode console (`cli.py`), modification des tags en console et dans l'interface graphique (`editeur_tags.py`), composition d'une playlist par glisser-déposer (`composeur_playlist.py`), réglage du volume, outils de test (`outils_audio.py`), harmonisation de la documentation |
| **Ines LAIFAOUI** | Exploration récursive d'un dossier (`explorateur.py`), génération, lecture et validation de playlists XSPF (`playlist_xspf.py`), informations d'album et paroles par Internet (`api_web.py`, `fenetre_infos_album.py`), option `-p`, bouton « Ouvrir une playlist » et barre de lecture (pause, suivant, précédent, progression) |
| **Salma ANOUD** | Interface graphique Tkinter (`gui.py`), lecture audio MP3 et FLAC et lecture des playlists (`lecteur_audio.py`), extraction, recherche, affichage et sauvegarde des pochettes d'albums (`pochette.py`) |

## Fonctionnalités

- Extraction des métadonnées d'un fichier MP3 ou FLAC : titre, artiste, album, durée
- Modification et enregistrement des tags (titre, artiste, album) en console et dans l'interface graphique
- Composition d'une playlist par glisser-déposer dans l'interface graphique
- Exploration récursive d'un dossier (seuls les MP3 et FLAC sont retenus)
- Génération, lecture et validation de playlists XSPF
- Mode console avec les options `-f`, `-d`, `-p`, `-o`, `-i` et `-h`, et des messages d'erreur clairs
- Lecture d'un morceau ou d'une playlist en console (`-p`)
- Informations de l'album et paroles par Internet (MusicBrainz et lyrics.ovh), en console (`-i`) et dans l'interface graphique
- Interface graphique avec arborescence et affichage des métadonnées
- Lecture audio des fichiers MP3 et FLAC dans l'interface graphique
- Lecture successive des morceaux d'une playlist XSPF, avec pause, morceau suivant et précédent, barre de progression et temps écoulé
- Réglage du volume dans l'interface graphique (curseur « Volume » en bas à droite)
- Extraction et affichage des pochettes intégrées aux fichiers MP3 et FLAC
- Recherche de pochettes sur Internet avec MusicBrainz et Cover Art Archive
- Sauvegarde des pochettes au format JPEG après confirmation de l'utilisateur

## Installation

Le projet est écrit en Python 3 et utilise notamment les bibliothèques suivantes :

- `mutagen` : extraction des métadonnées et des pochettes intégrées
- `pygame-ce` : lecture des fichiers audio MP3 et FLAC
- `Pillow` : traitement, affichage et sauvegarde des images
- `tkinter` : interface graphique, fourni avec les installations standard de Python sous Windows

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
python cli.py -d ./musique
python cli.py -d ./musique -o playlist.xspf
python cli.py -p morceau.mp3
python cli.py -f morceau.mp3 -i
```

- `-h` : affiche l'aide
- `-f` : affiche les métadonnées d'un fichier
- `--title`, `--artist`, `--album` : avec `-f`, enregistrent de nouveaux tags dans le fichier ; pour effacer un tag, écrire `--album=` (valeur vide). La forme `--album ""` fonctionne aussi, sauf sous Windows PowerShell 5.1 qui supprime les arguments vides
- `-d` : analyse un dossier, sous-dossiers compris
- `-p` : joue un fichier MP3 ou FLAC, ou une playlist `.xspf` (Ctrl+C pour arrêter)
- `-o` : avec `-d`, génère aussi une playlist XSPF
- `-i` : avec `-f`, affiche aussi les informations de l'album et les paroles (Internet requis)

Sans paramètre, le programme affiche un message d'erreur qui propose `-h`. Les options `-f`, `-d` et `-p` sont exclusives.

### Mode graphique

Depuis le dossier `src/gui` :

```
python gui.py
```

L'interface graphique permet de :

- Sélectionner un fichier musical ou explorer un dossier.
- Consulter les métadonnées des morceaux.
- Générer une playlist XSPF.
- Ouvrir une playlist XSPF avec « Ouvrir une playlist » : elle s'affiche dans le tableau, la lecture démarre avec le bouton « Lire ».
- Lire un morceau sélectionné avec le bouton « Lire » (qui devient « Pause » puis « Reprendre »).
- Lire les morceaux d'une playlist successivement avec « Lire une playlist » : la lecture démarre tout de suite, les boutons `<<` et `>>` passent au morceau précédent ou suivant, la barre de progression permet de se déplacer dans le morceau (temps écoulé et durée affichés), et un clic sur un autre morceau le lit directement.
- Afficher les informations de l'album et les paroles avec « Infos de l'album » (Internet requis).
- Modifier les tags (titre, artiste, album) du morceau sélectionné avec le bouton « Modifier les tags ».
- Composer une playlist : glisser des morceaux (ou un dossier entier) du tableau vers le panneau « Ma playlist », réorganiser l'ordre en glissant les lignes, puis « Enregistrer la playlist » (format XSPF). Les boutons « Ajouter la sélection », « Retirer » et « Vider » font la même chose sans la souris.
- Régler le volume avec le curseur « Volume » (en bas à droite), pendant la lecture ou avant de lancer un morceau.
- Afficher la pochette intégrée au morceau sélectionné.
- Rechercher une pochette sur Internet si aucune pochette n'est affichée.
- Sauvegarder la pochette dans le dossier du morceau sous le nom `cover.jpg`, après confirmation.

Une connexion Internet est nécessaire pour la recherche de pochettes en ligne, pour les informations d'album et pour les paroles.

## Tests automatiques

Depuis la racine du projet, exécuter :

```
python -m unittest discover -s src/tests-auto -v
```

Les tests vérifient notamment l'exploration des dossiers, les métadonnées, les playlists, le mode console, l'interface graphique, la lecture audio et la gestion des pochettes.

## Organisation du dépôt

```
doc/          documentation, rapport, diaporama, démonstration
src/
  library/    modules de gestion des fichiers musicaux
  cli/        mode console
  gui/        interface graphique (Tkinter)
  tests-auto/ tests automatiques
README.md
```
