# Répartition du travail — Groupe projet 03

## 1. Membres du groupe

- Salma ANOUD
- Ines LAIFAOUI
- Meriem SIMYA

## 2. Travail réalisé (état final du projet)

### Meriem SIMYA
- Création de la classe `Track` (`track.py`).
- Extraction et écriture des métadonnées MP3 (ID3) et FLAC (Vorbis) (`metadata.py`).
- Développement de l'interface en ligne de commande (`cli.py`) : options `-f`, `-d`, `-o` et `-h`, gestion des erreurs, modification des tags en console (`--title`, `--artist`, `--album`).
- Pause, reprise et arrêt de la lecture au clavier en console (touches `p`, `r` et `s`), à la place de Ctrl+C.
- Modification et sauvegarde des tags dans l'interface graphique (`editeur_tags.py`).
- Composition d'une playlist par glisser-déposer dans l'interface graphique (`composeur_playlist.py`).
- Réglage du volume dans l'interface graphique.
- Corrections de l'interface graphique (menu de gauche, doublons dans `gui.py`).
- Outils de test (`outils_audio.py`) et tests automatiques de ses modules.
- Harmonisation de la documentation du code (en-têtes et docstrings).
- Diagramme de classes, maquettes de l'interface et diagramme de Gantt mis à jour pour le rapport ; dépôt Moodle.

### Ines LAIFAOUI
- Exploration récursive des dossiers avec vérification de l'extension et du type MIME (`explorateur.py`).
- Génération, lecture et validation des playlists XSPF (`playlist_xspf.py`).
- Informations d'album et paroles par Internet, en console (`-i`) et dans l'interface graphique (`api_web.py`, `fenetre_infos_album.py`).
- Barre de lecture de l'interface graphique : morceau suivant et précédent, barre de progression.
- Tests automatiques de ses modules.
- Documentation générée avec Doxygen et mise à jour du README.

### Salma ANOUD
- Interface graphique avec Tkinter (`gui.py`) : fenêtre, sélection des dossiers et des fichiers, arborescence, tableau et affichage des métadonnées.
- Intégration de la génération des playlists XSPF dans l'interface.
- Lecture audio des fichiers MP3 et FLAC et lecture des playlists (`lecteur_audio.py`).
- Lecture d'un morceau ou d'une playlist en console (option `-p`).
- Réouverture d'une playlist enregistrée : bouton « Ouvrir une playlist » de l'interface graphique.
- Extraction, recherche sur Internet, affichage et sauvegarde des pochettes d'albums (`pochette.py`).
- Tests automatiques de ses modules.
- Première rédaction du rapport.

### Travail commun
- Dépôt GitHub partagé, Pull Requests et intégration des modules.
- Conception de l'architecture et des classes.
- Tests automatiques : chacun a écrit les tests de ses propres modules (plus de 330 tests au total).
- README, rapport, diaporama et vidéo de démonstration.

## 3. Organisation du groupe

Le projet est réalisé en mode hybride, avec une organisation combinant le travail en présentiel et à distance.

Chaque membre est responsable des fonctionnalités qui lui ont été attribuées, conformément au diagramme de Gantt.

Le dépôt GitHub commun permet de partager le code source, de suivre les modifications et d'intégrer progressivement les différents modules du projet, par branches et Pull Requests.

Les membres du groupe collaborent pour assurer la cohérence entre les différentes fonctionnalités de l'application.

### Chef de projet (roulement mensuel)

Suite à la consigne donnée lors du premier point d'avancement, un chef de projet est nommé pour chaque mois du projet, avec un roulement entre les trois membres du groupe. Le chef de projet du mois organise le travail, veille au respect des échéances et à la cohérence entre les modules, et sert de point de contact pour le groupe.

| Période | Chef de projet |
|---|---|
| Octobre 2026 | Salma ANOUD |
| Novembre 2026 | Ines LAIFAOUI |
| Décembre 2026 | Meriem SIMYA |

## 4. Travaux restants

- Nettoyage du code.
- Rapport, diaporama et vidéo de démonstration.
- Dépôt de l'archive sur Moodle et partage par lien Smash.
