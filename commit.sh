#!/bin/sh
# Publie une nouvelle version : numéro de version, cache des données, pied de page, commit et push.
# Usage : ./commit.sh "message du commit"
set -e
cd "$(dirname "$0")"
[ -n "$1" ] || { echo 'Usage : ./commit.sh "message"'; exit 1; }

VERSION=$(date +%Y%m%d%H%M%S)
N=$(( $(git rev-list --count HEAD 2>/dev/null || echo 0) + 1 ))
PIED="bêta 1.$N · $(date +%d.%m.%y)"

echo "$VERSION" > version.txt
python3 - "$VERSION" "$PIED" << 'EOF'
import re, sys
v, pied = sys.argv[1], sys.argv[2]
p = 'index.html'
s = open(p, encoding='utf-8').read()
s, n1 = re.subn(r'(<meta name="everyfoods-version" content=")[^"]*(")', r'\g<1>' + v + r'\2', s)
s, n2 = re.subn(r'(<meta name="everyfoods-pied" content=")[^"]*(")', r'\g<1>' + pied + r'\2', s)
s, n3 = re.subn(r'((?:src|href)="(?:donnees|lib)/[^"?]+)(?:\?v=[^"]*)?(")', r'\1?v=' + v + r'\2', s)
assert n1 == 1 and n2 == 1 and n3 >= 1, (n1, n2, n3)
open(p, 'w', encoding='utf-8').write(s)
EOF

git add -A
git commit -m "$1"
git push origin HEAD
echo "Publié : $PIED ($VERSION)"
