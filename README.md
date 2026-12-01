# every · nous

Petit site perso pour suivre nos plats Every : notes, avis, stock au congélo et commande groupée, avec un profil par personne.

- Catalogue : relevés à la main sur everyfoods.ch (voir `source/`) : noms, rubriques, prix normaux, adresses des photos, note moyenne et nombre d'avis des clients, page de chaque produit, liste d'ingrédients. Les photos ne sont pas copiées dans ce dépôt (le site les affiche depuis les serveurs d'Every) et les avis écrits ne sont pas repris (lien vers la page produit). Pour mettre à jour : ajouter des relevés datés dans `source/`, puis `python3 outils/convertir.py` (il prend les plus récents).
- Synchro : `synchro/sync.php` et `synchro/donnees/.htaccess` sont à déposer par FTP sur le serveur (dossier attendu par `SYNC_URL` dans `index.html`). Un seul état partagé, fusionné plat par plat (la modification la plus récente gagne).
- Publication : `./commit.sh "message"`.
- Police : [Inter](https://rsms.me/inter/), licence SIL OFL 1.1 (voir `polices/LICENSE-inter.txt`).
