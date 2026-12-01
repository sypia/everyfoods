#!/usr/bin/env python3
"""Régénère donnees/catalogue.js à partir des relevés du site Every (dossier source/).

Relevés faits sur https://everyfoods.ch/fr/collections/all-products et les pages produit :
- source/catalogue_brut_AAAA-MM-JJ.txt : « rubrique | nom | prix normal en CHF » (une ligne par
  produit et par rubrique) ;
- source/photos_brut_AAAA-MM-JJ.txt : « nom | adresse d'origine de la photo ». Les photos restent sur
  les serveurs d'Every (Shopify, Storyblok) : on ne stocke que leur adresse, réduite à 480 px ;
- source/avis_brut_AAAA-MM-JJ.txt : « nom | page produit | note moyenne des clients | nombre d'avis »
  (note vide et 0 avis quand la page dit qu'il n'y a pas encore d'avis). Les avis écrits ne sont pas
  copiés : le site renvoie vers la page produit ;
- source/descriptions_brut_AAAA-MM-JJ.txt : « nom | phrase courte du catalogue » (la ligne sous le nom
  sur la page catalogue ; le paragraphe publicitaire de la page produit n'est pas repris) ;
- source/ingredients_brut_AAAA-MM-JJ.json : liste [[nom, texte des ingrédients]], relevée dans la
  rubrique « Ingrédients » de chaque page produit (texte tel quel, allergènes en majuscules).
Le script prend le relevé le plus récent de chaque sorte.
Ne jamais éditer donnees/catalogue.js à la main : ajouter un relevé puis relancer ce script.
Usage : python3 outils/convertir.py
"""
import glob, json, os, re, unicodedata

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUBRIQUES = {   # nom sur le site -> identifiant stable (couleurs et ordre indexés par identifiant)
    'Pates & nouilles': 'pates',
    'Currys, dals et mijotée': 'currys',
    'Nos bowls signature': 'bowls',
    'Petit-déjeuner': 'dej',
    'Snacks sucrés': 'snacks',
    'Nos toppings': 'toppings',
}

def type_produit(p):
    """Type pour le filtre du site (pas une catégorie Every) :
    plats = rubriques pâtes, currys et bowls ; dans « Petit-déjeuner », les « Trio » et la Rainbow Collection sont
    des smoothies (page produit : « trois de nos smoothies »), les « Ritual Cubes » des shots, le reste du petit-déj ;
    « Snacks sucrés » = desserts ; « Toppings » = toppings."""
    r = p['rub'][0]
    if r in ('pates', 'currys', 'bowls'):
        return 'plat'
    if r == 'dej':
        if 'Trio' in p['nom'] or p['nom'] == 'Rainbow Collection':
            return 'smoothie'
        if 'Ritual Cubes' in p['nom']:
            return 'shot'
        return 'petitdej'
    return {'snacks': 'dessert', 'toppings': 'topping'}[r]

def propre(nom):
    return nom.replace('‘', "'").replace('’', "'").strip()

def slug(nom):
    s = unicodedata.normalize('NFKD', propre(nom)).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def dernier(sorte):
    fichiers = sorted(glob.glob(os.path.join(RACINE, 'source', sorte + '_brut_*.txt')))
    return fichiers[-1] if fichiers else None

def dernier_json(sorte):
    fichiers = sorted(glob.glob(os.path.join(RACINE, 'source', sorte + '_brut_*.json')))
    return fichiers[-1] if fichiers else None

def lignes(chemin, nb_champs):
    for n, ligne in enumerate(open(chemin, encoding='utf-8'), 1):
        if ligne.strip():
            parts = [p.strip() for p in ligne.split('|')]
            assert len(parts) == nb_champs, f'{os.path.basename(chemin)}, ligne {n} : {nb_champs} champs attendus'
            yield n, parts

def photo_reduite(u):
    """Demande une version de 480 px de large aux services d'images d'Every."""
    if 'a.storyblok.com' in u:
        return re.sub(r'/m/[^/]*$', '', u) + '/m/480x0'
    if 'cdn.shopify.com' in u:
        return u + ('&' if '?' in u else '?') + 'width=480'
    return u

def main():
    chemin = dernier('catalogue')
    produits, ordre = {}, []
    for n, (rub, nom, prix) in lignes(chemin, 3):
        assert rub in RUBRIQUES, f'catalogue, ligne {n} : rubrique inconnue « {rub} »'
        pid, prix = slug(nom), float(prix.replace(',', '.'))
        if pid in produits:   # même produit listé dans deux rubriques
            assert produits[pid]['prix'] == prix, f'catalogue, ligne {n} : prix différent pour {nom}'
            produits[pid]['rub'].append(RUBRIQUES[rub])
            continue
        produits[pid] = {'id': pid, 'nom': propre(nom), 'rub': [RUBRIQUES[rub]], 'prix': prix}
        ordre.append(pid)

    ch_photos = dernier('photos')
    if ch_photos:
        for n, (nom, url) in lignes(ch_photos, 2):
            assert slug(nom) in produits, f'photos, ligne {n} : produit inconnu « {nom} »'
            assert url.startswith('https://'), f'photos, ligne {n} : adresse invalide'
            produits[slug(nom)]['photo'] = photo_reduite(url)

    ch_avis = dernier('avis')
    if ch_avis:
        for n, (nom, url, note, nb) in lignes(ch_avis, 4):
            assert slug(nom) in produits, f'avis, ligne {n} : produit inconnu « {nom} »'
            assert url.startswith('https://everyfoods.ch/'), f'avis, ligne {n} : page invalide'
            p = produits[slug(nom)]
            p['page'] = url
            p['avis'] = int(nb)
            if note:
                p['noteEvery'] = float(note)

    ch_desc = dernier('descriptions')
    if ch_desc:
        for n, (nom, desc) in lignes(ch_desc, 2):
            assert slug(nom) in produits, f'descriptions, ligne {n} : produit inconnu « {nom} »'
            produits[slug(nom)]['desc'] = desc

    ch_ingr = dernier_json('ingredients')
    if ch_ingr:
        for nom, texte in json.load(open(ch_ingr, encoding='utf-8')):
            assert slug(nom) in produits, f'ingrédients : produit inconnu « {nom} »'
            produits[slug(nom)]['ingr'] = texte.strip()

    for p in produits.values():
        p['type'] = type_produit(p)

    def date(ch):
        m = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(ch or ''))
        return m.group(1) if m else ''
    sortie = {
        'releve': date(chemin),
        'releveAvis': date(ch_avis),
        'source': 'https://everyfoods.ch/fr/collections/all-products',
        'produits': [produits[p] for p in ordre],
    }
    with open(os.path.join(RACINE, 'donnees', 'catalogue.js'), 'w', encoding='utf-8') as f:
        f.write('// Généré par outils/convertir.py, ne pas éditer à la main.\n')
        f.write('// Relevé du catalogue Every (noms, rubriques, prix normaux, adresses des photos, notes des clients) : '
                + sortie['source'] + '\n')
        f.write('window.EF = Object.assign(window.EF || {}, { catalogue: ')
        f.write(json.dumps(sortie, ensure_ascii=False, indent=1))
        f.write(' });\n')
    manque = lambda k: [produits[p]['nom'] for p in ordre if k not in produits[p]]
    print(len(ordre), 'produits ·', len(ordre) - len(manque('photo')), 'photos ·',
          len(ordre) - len(manque('noteEvery')), 'notes Every ·', len(ordre) - len(manque('page')), 'pages produit ·',
          len(ordre) - len(manque('ingr')), 'listes d\'ingrédients ·', len(ordre) - len(manque('desc')), 'descriptions')
    from collections import Counter
    print('types :', dict(Counter(p['type'] for p in produits.values())))
    if manque('page'):
        print('Sans page produit :', ', '.join(manque('page')))

if __name__ == '__main__':
    main()
