# Gestion de fichiers audio et de playlists en Python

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
| **Meriem SIMYA** | Classe `Track` (`track.py`), extraction des métadonnées MP3 (ID3) et FLAC (Vorbis) (`metadata.py`), mode console (`cli.py`) |
| **Ines LAIFAOUI** | Exploration récursive d'un dossier avec vérification de l'extension et du type MIME (`explorateur.py`), génération, lecture et validation de playlists XSPF (`playlist_xspf.py`) |
| **Salma ANOUD** | Interface graphique Tkinter (`gui.py`), lecture audio MP3 et FLAC et lecture des playlists (`lecteur_audio.py`), extraction, recherche, affichage et sauvegarde des pochettes d'albums (`pochette.py`) |

## Fonctionnalités

- Extraction des métadonnées d'un fichier MP3 ou FLAC : titre, artiste, album, durée
- Modification et enregistrement des tags (titre, artiste, album) en console et dans l'interface graphique
- Composition d'une playlist par glisser-déposer dans l'interface graphique
- Exploration récursive d'un dossier (seuls les MP3 et FLAC sont retenus)
- Génération, lecture et validation de playlists XSPF
- Mode console avec les options `-f`, `-d`, `-o` et `-h`, et des messages d'erreur clairs
- Interface graphique avec arborescence et affichage des métadonnées
- Lecture audio des fichiers MP3 et FLAC dans l'interface graphique
- Lecture successive des morceaux d'une playlist XSPF
- Arrêt de la lecture audio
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
```

- `-h` : affiche l'aide
- `-f` : affiche les métadonnées d'un fichier
- `--title`, `--artist`, `--album` : avec `-f`, enregistrent de nouveaux tags dans le fichier ; pour effacer un tag, écrire `--album=` (valeur vide). La forme `--album ""` fonctionne aussi, sauf sous Windows PowerShell 5.1 qui supprime les arguments vides
- `-d` : analyse un dossier, sous-dossiers compris
- `-o` : avec `-d`, génère aussi une playlist XSPF

Sans paramètre, le programme affiche un message d'erreur qui propose `-h`. Les options `-f` et `-d` sont exclusives.

### Mode graphique

Depuis le dossier `src/gui` :

```
python gui.py
```

L'interface graphique permet de :

- Sélectionner un fichier musical ou explorer un dossier.
- Consulter les métadonnées des morceaux.
- Générer une playlist XSPF.
- Lire un morceau sélectionné.
- Lire les morceaux d'une playlist successivement.
- Modifier les tags (titre, artiste, album) du morceau sélectionné avec le bouton « Modifier les tags ».
- Composer une playlist : glisser des morceaux (ou un dossier entier) du tableau vers le panneau « Ma playlist », réorganiser l'ordre en glissant les lignes, puis « Enregistrer la playlist » (format XSPF). Les boutons « Ajouter la sélection », « Retirer » et « Vider » font la même chose sans la souris.
- Arrêter la lecture audio.
- Régler le volume avec le curseur « Volume » (en bas à droite), pendant la lecture ou avant de lancer un morceau.
- Afficher la pochette intégrée au morceau sélectionné.
- Rechercher une pochette sur Internet si aucune pochette n'est affichée.
- Sauvegarder la pochette dans le dossier du morceau sous le nom `cover.jpg`, après confirmation.

Une connexion Internet est nécessaire pour la recherche de pochettes en ligne.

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
