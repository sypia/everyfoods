<?php
// Synchro du site Every (sypia/everyfoods) : un seul état partagé pour Séb et Laeti.
// À déposer par FTP dans un dossier du serveur, avec le dossier « donnees » protégé par son .htaccess.
// Le navigateur envoie tout son état en POST (text/plain) ; le serveur fusionne plat par plat
// (la modification la plus récente gagne, profil par profil) et renvoie l'état fusionné.

$ORIGINES = ['https://sypia.github.io'];
$PROFILS = ['seb', 'laeti'];

$origine = $_SERVER['HTTP_ORIGIN'] ?? '';
if (in_array($origine, $ORIGINES, true)) {
    header('Access-Control-Allow-Origin: ' . $origine);
    header('Vary: Origin');
}
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') { http_response_code(204); exit; }
if ($_SERVER['REQUEST_METHOD'] !== 'POST') { http_response_code(405); echo '{}'; exit; }

$dossier = __DIR__ . '/donnees';
if (!is_dir($dossier)) { mkdir($dossier, 0700, true); }
$fichier = $dossier . '/etat.json';

function entier($v, $min, $max) { $v = (int)$v; return max($min, min($max, $v)); }

// Ne garde que les champs attendus, avec des valeurs bornées.
function clean_plat($d) {
    if (!is_array($d)) return null;
    $t = isset($d['t']) ? (float)$d['t'] : 0;
    if ($t <= 0) return null;
    return [
        'note'  => max(0, min(5, round(((float)($d['note'] ?? 0)) * 2) / 2)),   // par demi-étoile
        'com'   => mb_substr((string)($d['com'] ?? ''), 0, 2000),
        'goute' => !empty($d['goute']),
        'fav'   => !empty($d['fav']),
        'rach'  => !empty($d['rach']),
        'stock' => entier($d['stock'] ?? 0, 0, 999),
        'mange' => entier($d['mange'] ?? 0, 0, 9999),
        'cmd'   => entier($d['cmd'] ?? 0, 0, 999),
        't'     => $t,
    ];
}

function clean_state($s, $profils) {
    $out = ['p' => []];
    foreach ($profils as $pr) {
        $out['p'][$pr] = [];
        $plats = $s['p'][$pr] ?? [];
        if (!is_array($plats)) continue;
        foreach ($plats as $id => $d) {
            if (!is_string($id) || !preg_match('/^[a-z0-9-]{1,80}$/', $id)) continue;
            $c = clean_plat($d);
            if ($c) $out['p'][$pr][$id] = $c;
        }
    }
    return $out;
}

function merge_state($a, $b, $profils) {
    $out = $a;
    foreach ($profils as $pr) {
        foreach ($b['p'][$pr] as $id => $d) {
            $cur = $out['p'][$pr][$id] ?? null;
            if (!$cur || $d['t'] > $cur['t']) $out['p'][$pr][$id] = $d;
        }
    }
    return $out;
}

$recu = json_decode(file_get_contents('php://input'), true);
$recu = clean_state(is_array($recu) ? $recu : [], $PROFILS);

$fp = fopen($fichier, 'c+');
if (!$fp) { http_response_code(500); echo '{}'; exit; }
flock($fp, LOCK_EX);
$actuel = json_decode(stream_get_contents($fp), true);
$actuel = clean_state(is_array($actuel) ? $actuel : [], $PROFILS);
$fusion = merge_state($actuel, $recu, $PROFILS);
$json = json_encode($fusion, JSON_UNESCAPED_UNICODE);
ftruncate($fp, 0);
rewind($fp);
fwrite($fp, $json);
fflush($fp);
flock($fp, LOCK_UN);
fclose($fp);
echo $json;
