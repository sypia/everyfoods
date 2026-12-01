#!/usr/bin/env python3
"""Régénère donnees/catalogue.js à partir du relevé brut du site Every.

Source : source/catalogue_brut_AAAA-MM-JJ.txt, relevé à la main sur
https://everyfoods.ch/fr/collections/all-products (une ligne par produit et par rubrique :
« rubrique | nom | prix normal en CHF »).
Ne jamais éditer donnees/catalogue.js à la main : modifier le relevé puis relancer ce script.
Usage : python3 outils/convertir.py source/catalogue_brut_2026-12-01.txt
"""
import json, re, sys, unicodedata, os

RUBRIQUES = {   # nom sur le site -> identifiant stable (couleurs et ordre indexés par identifiant)
    'Pates & nouilles': 'pates',
    'Currys, dals et mijotée': 'currys',
    'Nos bowls signature': 'bowls',
    'Petit-déjeuner': 'dej',
    'Snacks sucrés': 'snacks',
    'Nos toppings': 'toppings',
}

def slug(nom):
    s = unicodedata.normalize('NFKD', nom).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def main(chemin):
    produits, ordre = {}, []
    for n, ligne in enumerate(open(chemin, encoding='utf-8'), 1):
        ligne = ligne.strip()
        if not ligne:
            continue
        parts = [p.strip() for p in ligne.split('|')]
        assert len(parts) == 3, f'ligne {n} : 3 champs attendus'
        rub, nom, prix = parts
        assert rub in RUBRIQUES, f'ligne {n} : rubrique inconnue « {rub} »'
        nom = nom.replace('‘', "'").replace('’', "'")
        pid = slug(nom)
        prix = float(prix.replace(',', '.'))
        if pid in produits:   # même produit listé dans deux rubriques
            assert produits[pid]['prix'] == prix, f'ligne {n} : prix différent pour {nom}'
            produits[pid]['rub'].append(RUBRIQUES[rub])
            continue
        produits[pid] = {'id': pid, 'nom': nom, 'rub': [RUBRIQUES[rub]], 'prix': prix}
        ordre.append(pid)
    releve = re.search(r'(\d{4}-\d{2}-\d{2})', os.path.basename(chemin))
    sortie = {
        'releve': releve.group(1) if releve else '',
        'source': 'https://everyfoods.ch/fr/collections/all-products',
        'produits': [produits[p] for p in ordre],
    }
    racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(racine, 'donnees', 'catalogue.js'), 'w', encoding='utf-8') as f:
        f.write('// Généré par outils/convertir.py, ne pas éditer à la main.\n')
        f.write('// Relevé du catalogue Every (noms, rubriques, prix normaux) : ' + sortie['source'] + '\n')
        f.write('window.EF = Object.assign(window.EF || {}, { catalogue: ')
        f.write(json.dumps(sortie, ensure_ascii=False, indent=1))
        f.write(' });\n')
    print(len(ordre), 'produits,', sum(len(p['rub']) > 1 for p in produits.values()), 'dans deux rubriques')

if __name__ == '__main__':
    main(sys.argv[1])
