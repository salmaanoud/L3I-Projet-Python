# Conclusion du projet PyTunes (Groupe 03)

Groupe : LAIFAOUI Ines, SIMYA Meriem, ANOUD Salma

## Ce qui est fonctionnel

- Extraction des métadonnées MP3 et FLAC : titre, artiste, album, durée.
- Modification et sauvegarde des tags, en console et dans l'interface graphique.
- Exploration récursive d'un dossier, avec vérification de l'extension et du type MIME lu dans le contenu du fichier.
- Génération, lecture et validation de playlists XSPF ; réouverture d'une playlist enregistrée dans l'interface.
- Composition d'une playlist par glisser-déposer dans l'interface graphique.
- Mode console : options `-f`, `-d`, `-p`, `-o`, `-i`, `--title`, `--artist`, `--album` et `-h`, avec des messages d'erreur clairs.
- Lecture audio MP3 et FLAC en console (`-p`) et dans l'interface, avec pause, reprise, arrêt, morceau suivant et précédent, barre de progression et volume.
- Contrôle de la lecture en console au clavier : `p` pause, `r` reprise, `s` arrêt.
- Informations d'album et paroles par Internet, en console et dans l'interface graphique.
- Extraction, recherche sur Internet et sauvegarde des pochettes d'albums.
- Tests automatiques (unittest) de tous les modules : plus de 330 tests.
- Documentation du code générée avec Doxygen.

## Difficultés surmontées

- Contrôle du type MIME : au départ on ne regardait que l'extension, ce qui acceptait un faux MP3. On lit maintenant les premiers octets du fichier (signature `fLaC`, `ID3` ou trame MPEG) et on les compare à l'extension.
- Fichiers corrompus : l'erreur de lecture n'était pas rattrapée et faisait planter la génération de la playlist. Elle est maintenant gérée et le morceau garde son nom de fichier comme titre.
- Imports du package `library` : il faut lancer le code comme un module depuis `src`, ou passer par `cli.py`, qui ajoute `src` au chemin de recherche.
- Installation des dépendances : `pip` et `python3` ne désignaient pas le même interpréteur ; réglé avec `python3 -m pip install`.
- Pause de la lecture : pygame indique que la musique n'est plus en lecture quand elle est en pause. Sans précaution, le programme croyait le morceau terminé ; la boucle de contrôle n'interroge donc pas le lecteur pendant la pause.
- Arrêt de la lecture en console : Ctrl+C a été remplacé par des commandes au clavier (`p`, `r`, `s`).
- Intégration de l'interface graphique : fusion du travail de trois personnes dans `gui.py` (copies en double, menu de gauche à corriger).
- Services web : gestion des erreurs réseau et des indisponibilités ponctuelles des services (MusicBrainz, Cover Art Archive, lyrics.ovh).
- Glisser-déposer : réalisé avec les événements souris de Tkinter, sans bibliothèque supplémentaire.

## Pistes d'amélioration

- Prise en charge d'autres formats audio.
- Recherche de morceaux dans toute la bibliothèque.
- Lecture contrôlée par un menu plus complet en console.
