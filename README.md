# every · nous

Petit site perso pour suivre nos plats Every : notes, avis, stock au congélo et commande groupée, avec un profil par personne.

- Catalogue : noms, rubriques et prix normaux relevés à la main sur la page catalogue d'everyfoods.ch (voir `source/`). Ni photos ni textes du site. Pour le mettre à jour : modifier ou ajouter un relevé dans `source/`, puis `python3 outils/convertir.py source/catalogue_brut_AAAA-MM-JJ.txt`.
- Synchro : `synchro/sync.php` et `synchro/donnees/.htaccess` sont à déposer par FTP sur le serveur (dossier attendu par `SYNC_URL` dans `index.html`). Un seul état partagé, fusionné plat par plat (la modification la plus récente gagne).
- Publication : `./commit.sh "message"`.
- Police : [Inter](https://rsms.me/inter/), licence SIL OFL 1.1 (voir `polices/LICENSE-inter.txt`).
