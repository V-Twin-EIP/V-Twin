# La ligne de commande `vtwin`

**Suivi :** [#8](https://github.com/V-Twin-EIP/V-Twin/issues/8) (runner sans interface), [#24](https://github.com/V-Twin-EIP/V-Twin/issues/24) (comparaison et rapport). **Code :** [`src/vtwin/adapters/cli.py`](../src/vtwin/adapters/cli.py), [`src/vtwin/adapters/shell.py`](../src/vtwin/adapters/shell.py), [`src/vtwin/application/comparison.py`](../src/vtwin/application/comparison.py).

`vtwin` fait tout ce que fait le dashboard, sans navigateur : calculer un cas, relire un résultat, le rejouer, comparer deux runs, lancer le serveur. On l’utilise de deux façons :

- **en mode interactif** : `vtwin` tout seul ouvre un shell où l’on tape les commandes les unes après les autres ;
- **en mode direct** : `vtwin <commande>` exécute une commande et rend la main ; pratique dans un script ou en CI.

## Démarrer

Depuis la racine du dépôt, après `uv sync --locked --extra api` :

```sh
uv run --locked --extra api vtwin                        # shell interactif
uv run --locked --extra api vtwin shell --data-dir ~/vt  # shell sur un autre espace de travail
```

```
  V-Twin 0.1.0 · shell interactif
  Espace de travail : /home/divin/.local/share/vtwin
  Tapez help pour les commandes, /exit pour quitter. Ctrl+C pendant une commande : arrêter ou arrière-plan.

vtwin ›
```

L’**espace de travail** est le dossier où sont rangés les runs (un sous-dossier par run). Par défaut, c’est un dossier par utilisateur ; `--data-dir` ou la variable `VTWIN_DATA_DIR` le changent.

## Ce qu’on peut taper

Dans le shell, on tape les commandes **sans** `vtwin` devant (le mettre marche aussi). La touche **Tab** complète les noms de commandes, les chemins de fichiers et les identifiants de runs. **↑ / ↓** rappellent les commandes précédentes, même d’une session à l’autre.

### Commandes V-Twin

| Commande | Ce qu’elle fait |
| :--- | :--- |
| `run <cas.json>` | Vérifie le fichier de cas, calcule, enregistre le résultat. Un cas invalide est refusé avec le champ fautif. |
| `list [--limit N]` | Les derniers runs, du plus récent au plus ancien (20 par défaut). |
| `show <run>` | L’état d’un run et ses entrées figées, avec la source de chaque valeur. |
| `compare <A> <B> [--output rapport.md]` | Compare deux runs : entrées modifiées, écarts chiffrés, avertissements. Écrit le rapport en Markdown (`.md`) ou en JSON (toute autre extension). |
| `replay <run>` | Recalcule un run à partir de ses entrées figées et vérifie qu’on retrouve les mêmes valeurs. |
| `resume <run>` | Reprend un run interrompu depuis son dernier point de sauvegarde. |
| `export <run> --output f.json` | Écrit un run (entrées + séries) dans un seul fichier, importable dans le dashboard ou dans `compare`. |
| `serve` | Lance l’API locale et le dashboard. **Bloquant** : voir « Tâches de fond ». |
| `backup create\|restore <archive>` | Sauvegarde ou restaure les runs de l’espace de travail. |
| `check-numerics` | Vérifie le solveur numérique sur une solution analytique connue. |

`help <commande>` affiche toutes les options d’une commande.

**Désigner un run.** `<run>` accepte l’identifiant complet (`run-20261204T094859Z-63593b97`) ou ses **8 derniers caractères** (`63593b97`), ceux qu’affiche `list`. Pour `compare`, on peut aussi donner un fichier produit par `export`.

### Commandes du shell

| Commande | Ce qu’elle fait |
| :--- | :--- |
| `/new <commande>` | Lance la commande **en arrière-plan** et rend la main tout de suite. Ex. : `/new serve`. |
| `/back` | Liste les tâches de fond : numéro, état, durée. |
| `/back <n>` | Revient sur la tâche *n* : affiche ses derniers messages, puis la suit si elle tourne encore, ou affiche son résultat si elle est finie. |
| `/stop <n>` | Arrête la tâche *n*. |
| `/workspace [dossier]` | Affiche ou change l’espace de travail des commandes suivantes. |
| `/clear` | Efface l’écran. |
| `/help` | L’aide. |
| `/exit` | Quitte (aussi `exit`, `quit`, Ctrl+D). Demande confirmation si des tâches tournent encore. |

## Tâches de fond : `/new`, Ctrl+C, `/back`

Certaines commandes durent : `serve` tourne jusqu’à ce qu’on l’arrête, un gros calcul peut prendre du temps. Pour continuer à travailler pendant ce temps :

**Avant de lancer** : préfixer par `/new`.

```
vtwin › /new serve
[1] serve lancé en arrière-plan. /back 1 pour le suivre.
● Dashboard prêt : http://127.0.0.1:8000/#session=…
vtwin [1] › list
```

Le `[1]` dans l’invite rappelle qu’une tâche tourne.

**Après avoir lancé** : appuyer sur **Ctrl+C**. Le shell n’arrête pas la commande d’office, il demande :

```
^C
  ⏸ serve : [a] arrêter · [b] arrière-plan · [c] continuer ? b
  [1] serve continue en arrière-plan. /back 1 pour y revenir, /stop 1 pour l'arrêter.
```

**Pour revenir** : `/back 1` remet la tâche au premier plan ; Ctrl+C repose la même question. Quand une tâche de fond se termine, le shell l’annonce avant l’invite suivante :

```
✓ [2] run examples/cases/kinematics-var-4000rpm.json terminé (code 0, 0.7 s). /back 2 pour le résultat.
```

Seules les tâches passées en arrière-plan sont numérotées ; une commande qui s’est terminée normalement au premier plan n’apparaît pas dans `/back`.

**Un seul propriétaire par espace de travail.** Pendant que `serve` tourne, il « possède » l’espace de travail : un `run` dans le même dossier est refusé (`workspace_busy`) et le shell propose la solution :

```
✗ workspace_busy : The workspace is owned by another V-Twin process …
  serve [1] occupe cet espace : /stop 1, ou /workspace <autre dossier>.
```

Les commandes de lecture (`list`, `show`, `compare`, `export`) fonctionnent même pendant `serve`. Pour calculer pendant que le serveur tourne : passer par le dashboard, ou faire `/workspace` vers un autre dossier.

## Exemple complet : comparer deux régimes

```
vtwin › run examples/cases/kinematics-ref-2000rpm.json
✓ Run terminé  run-20261204T105303Z-a94ea5f2
  KIN-DEMO-REF · 721 échantillons · moteur 0,38 ms
  Suite : show a94ea5f2 · replay a94ea5f2 · compare a94ea5f2 <autre run>

vtwin › run examples/cases/kinematics-var-4000rpm.json
✓ Run terminé  run-20261204T105303Z-a248c990

vtwin › list
  Run       Cas           État       Échant.  Moteur   Créé (UTC)
  a248c990  KIN-DEMO-VAR  completed  721      0,27 ms  2026-12-04 10:53:03
  a94ea5f2  KIN-DEMO-REF  completed  721      0,38 ms  2026-12-04 10:53:03

vtwin › compare a94ea5f2 a248c990 --output rapport.md
Comparaison KIN-DEMO-REF / KIN-DEMO-VAR
  Entrées modifiées
    Régime : 2 000 → 4 000 tr/min  hypothèse de démo, régime à confirmer dans #3
  Résultats
    Grandeur                          A      B      Écart
    Course (mm)                       86,00  86,00  =
    Vitesse maximale du piston (m/s)  9,41   18,81  +100,0 %
    Durée d'un tour (ms)              30,00  15,00  -50,0 %
  ! Cas synthétique : les entrées contiennent des hypothèses de démo.
✓ Rapport écrit /home/divin/V-Twin/rapport.md

vtwin › replay a94ea5f2
✓ Rejeu conforme (identique bit à bit) · 721 échantillons
```

## La comparaison : ce qui est accepté, averti ou refusé

`compare` applique **les mêmes règles que le dashboard** :

| Refusé (code de sortie 2, `incompatible_comparison`) | Accepté avec un avertissement |
| :--- | :--- |
| Un run non terminé, ou une série manquante, non finie ou de longueur différente | Aucune entrée ne change : c’est un rejeu, pas une variante |
| Le même run en A et en B | Plusieurs entrées changent : l’effet n’est pas attribuable à une seule |
| Deux modèles différents, ou deux versions du même modèle | Cas synthétique (hypothèses de démo) |
| Une même grandeur dans deux unités différentes | |

Le rapport (`--output`) a le même format que les boutons **Rapport .md** et **Données .json** du dashboard (`vtwin.comparison-report@1.0.0`) : identifiants, modèle, hash du cas, provenance des entrées, écarts, statut « résultat simulé, non validé expérimentalement » et commandes `vtwin replay` pour reproduire.

## Mode direct, scripts et CI

Hors du shell, chaque commande imprime **un document JSON** sur la sortie standard et ses messages sur la sortie d’erreur. Le shell ne fait que mettre ce JSON en forme : les deux modes donnent exactement le même résultat.

```sh
vtwin run examples/cases/kinematics-ref-2000rpm.json --data-dir /tmp/vt | jq .run.run_id
vtwin compare a94ea5f2 a248c990 --data-dir /tmp/vt --output rapport.json
```

| Code de sortie | Sens |
| :--- | :--- |
| 0 | Succès |
| 1 | Calcul en échec, ou rejeu différent |
| 2 | Entrée invalide, modèle non pris en charge, comparaison refusée |
| 3 | Conflit : espace occupé, run inconnu, mauvais état |
| 4 | Erreur de stockage ou d’intégrité |
| 130 | Interrompu |

## Comment c’est construit

- **Chaque commande du shell tourne dans son propre processus** `python -m vtwin …`, exactement comme si on l’avait tapée dans un terminal. Le verrou de l’espace de travail, les codes de sortie et les journaux se comportent donc de la même façon, et un `serve` bloqué ne bloque jamais le shell.
- **Ctrl+C n’atteint que le shell** (la commande est lancée dans sa propre session) ; c’est le shell qui décide d’arrêter, de passer en fond ou de continuer.
- **Les sorties des tâches restent en mémoire** (les 400 dernières lignes) et ne sont jamais écrites sur disque : le lien de `serve` contient le jeton de session.
- **Les couleurs** sont désactivées si la sortie n’est pas un terminal ou si `NO_COLOR` est défini. L’historique est gardé dans `.vtwin_history`, à côté de l’espace de travail par défaut.
- **La comparaison** est dans `vtwin.application.comparison` : sans dépendance à l’interface, testée dans `tests/test_comparison.py`. Le shell est testé dans `tests/test_shell.py`.

## Limites actuelles

- Un seul modèle disponible : la cinématique bielle-manivelle. `compare` refusera tout autre modèle tant que son contrat n’existe pas (thermique #11, usure #13–#14).
- Pas de campagne de plusieurs cas en une commande (#21), ni de balayage de paramètre (#23).
- Pas de suppression de run.
- Sous Windows sans `readline`, le shell fonctionne, sans complétion ni historique.
