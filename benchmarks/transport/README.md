# Benchmark de transport : MQTT contre HTTP/REST

**Ticket :** [#42 — TW.8](https://github.com/V-Twin-EIP/V-Twin/issues/42). **Auteur :** Slakkos. **Date :** 4 décembre 2026, essai à deux consommateurs le 18 décembre 2026.
**Suite de :** [POC MQTT #35](../../poc/mqtt-telemetry/README.md) et [étude #31](../../docs/research/etudes-comparaison/02_protocoles_reseau_mqtt_vs_websocket.md).

**Question :** sur la même machine et la même charge, MQTT apporte-t-il un avantage mesurable sur HTTP/REST pour faire passer la télémétrie V-Twin, et lequel ?

**Réponse courte :** pas sur la performance. En local, les deux transportent tout, sans perte ni doublon, jusqu'à 2 000 messages par seconde. HTTP est même un peu plus rapide et consomme moins de CPU, parce qu'il n'y a pas de broker au milieu. L'intérêt de MQTT est ailleurs : où les messages attendent pendant une panne, et combien de consommateurs peuvent les lire. Ce premier essai ne suffit donc pas à adopter MQTT. Il faut un test sur un réseau dégradé, avec plusieurs consommateurs. Le [premier essai à deux consommateurs](#essai-à-deux-consommateurs-18-décembre) montre où le broker commence à compter : avec MQTT, le producteur publie une seule fois quel que soit le nombre de consommateurs ; avec HTTP, il envoie tout à chacun, et le dernier servi attend les autres.

Les données sont **synthétiques et déclarées**, il n'y a ni réseau ni véhicule. WebSocket et SSE ne sont pas encore testés.

## Montage

Les deux chemins utilisent **le même générateur, le même message et le même contrôle à la réception** que le POC #35 : contrat `vtwin.telemetry-sample` 0.1.0, environ 435 octets en JSON, numéro de séquence et horodatage de la source. Le consommateur vérifie chaque message, compte les pertes, les doublons et le désordre, et mesure la latence.

| | MQTT | HTTP/REST |
| :--- | :--- | :--- |
| Chemin | Producteur → broker Mosquitto local → abonné | Producteur → `POST /api/v1/telemetry` sur un serveur local |
| Garantie | QoS 1 : au moins une fois, accusé de réception par le broker | Au moins une fois : le producteur attend le `204` et renvoie le même message tant qu'il n'est pas acquitté |
| Connexion | MQTT v5, session persistante (`clean_start=False`, expiration 3 600 s) | HTTP/1.1 keep-alive, une connexion TCP, une requête par message |
| Pendant une panne | Le **broker** garde les messages pour l'abonné ; le client garde ce qu'il n'a pas pu envoyer | Le **producteur** garde tout dans sa mémoire et réessaie |
| Versions | Mosquitto 2.1.2, paho-mqtt 2.1.0 | `http.server` et `http.client` de Python 3.13.16 |

**Mesures :**
- **Latence :** heure de réception moins `source_ts_ns`, sur la même horloge, puisque tout tourne sur la même machine.
- **CPU :** temps utilisateur et système de tous les processus impliqués (le banc, plus le broker pour MQTT), sur les scénarios de charge.
- **Machine :** MacBook Pro M4 (10 cœurs), macOS 26.6.2. Campagne lancée depuis le commit `127b533` (branche du POC), avec le script de ce dossier.
- **Ordre :** 3 répétitions par scénario, en alternant MQTT et HTTP pour répartir le bruit de la machine.

## Scénarios

| Scénario | Débit | Durée | Ce qui est testé |
| :--- | ---: | ---: | :--- |
| `load_500hz` | 500 Hz | 10 s | Charge fixe, haut de la plage CAN de l'étude #30 |
| `load_2000hz` | 2 000 Hz | 10 s | Marge, comme le stress du POC |
| `receiver_restart` | 50 Hz | 20 s | Le récepteur tombe 3 s puis revient : le broker pour MQTT (arrêt propre), le serveur HTTP pour REST, avec ses connexions ouvertes coupées |
| `two_consumers_500hz` | 500 Hz | 10 s | Le même flux lu par deux consommateurs (par exemple le dashboard et le stockage). Ajouté le 18 décembre, voir plus bas |

## Résultats

| Scénario | Transport | Envoyés (par essai) | Perdus (3 essais) | Doublons | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | CPU total (s) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `load_500hz` | MQTT | 5000 | 0 / 0 / 0 | 0 | 0.29–0.38 | 0.62–0.62 | 0.87–1.01 | 3.7 | 2.33–2.84 |
| `load_500hz` | HTTP | 5000 | 0 / 0 / 0 | 0 | 0.22–0.27 | 0.48–0.52 | 0.71–0.83 | 8.5 | 2.00–2.28 |
| `load_2000hz` | MQTT | 20000 | 0 / 0 / 0 | 0 | 0.15–0.18 | 0.25–0.42 | 0.39–2.38 | 43.6 | 4.51–4.81 |
| `load_2000hz` | HTTP | 20000 | 0 / 0 / 0 | 0 | 0.10–0.10 | 0.21–0.23 | 0.35–0.40 | 7.4 | 3.89–3.98 |
| `receiver_restart` | MQTT | 1000 | 0 / 0 / 0 | 0 | 0.60–0.67 | 2535–2558 | 3329–3355 | 3553 | — |
| `receiver_restart` | HTTP | 1000 | 0 / 0 / 0 | 0 | 0.48–0.55 | 2023–2033 | 2821–2825 | 3025 | — |

Plages = minimum–maximum sur les 3 essais. Aucun désordre ni message invalide. Les deux producteurs ont tenu le débit demandé à chaque essai. Données brutes : [`../reports/transport-mqtt-http-2026-12-04.json`](../reports/transport-mqtt-http-2026-12-04.json).

### Lecture

- **Fiabilité :** égalité. Aucune perte ni doublon sur les 18 essais, pour les deux transports.
- **Latence en charge :** HTTP est un peu plus rapide. À 2 000 Hz, la médiane est de 0,10 ms contre 0,15–0,18 ms, et le p99 reste sous 0,4 ms alors que MQTT a des pics jusqu'à 2,4 ms. MQTT fait un saut de plus : producteur → broker → abonné.
- **CPU :** HTTP consomme 15 à 20 % de moins (3,9–4,0 s contre 4,5–4,8 s pour 20 000 messages), pour la même raison : le broker est un processus de plus.
- **Panne du récepteur :** zéro perte des deux côtés, mais **pas au même endroit**. Avec MQTT, le broker garde les messages de l'abonné. Avec HTTP, c'est le producteur qui accumule tout dans sa mémoire. Si le boîtier redémarre pendant la panne, ces messages sont perdus. Le retour est plus rapide avec HTTP (p95 2,0 s contre 2,5 s), parce que le producteur réessaie à chaque nouveau message, alors que le client MQTT attend jusqu'à 1 s entre deux reconnexions.

## Essai à deux consommateurs (18 décembre)

**Question :** quand le même flux doit servir deux consommateurs, que coûte chaque transport, et le second consommateur est-il servi aussi bien que le premier ?

**Montage :** même générateur, même message et même contrôle à la réception que plus haut, à 500 Hz pendant 10 s, 3 répétitions par transport, en alternant. Chaque consommateur a son propre compteur de pertes, de doublons, de désordre et de latence.

| | MQTT | HTTP/REST |
| :--- | :--- | :--- |
| Qui distribue | Le **broker** : deux abonnés sur le même sujet, le producteur publie une fois | Le **producteur** : un `POST` par message et par récepteur, l'un après l'autre, sur deux serveurs (ports 18831 et 18832) |
| Ce que le producteur doit connaître | Le broker seulement | L'adresse de chaque consommateur |
| Pendant une panne d'un consommateur | Le broker garde les messages de celui-ci (session persistante) | Le producteur garde une file par consommateur dans sa mémoire |

Ce n'est pas une comparaison à l'identique, et c'est voulu : HTTP n'a pas de broker, donc la distribution retombe sur le producteur. L'essai mesure ce coût.

| Transport | Envoyés (par essai) | Reçus par consommateur (3 essais) | Perdus | Doublons | p50 consommateur 1 (ms) | p50 consommateur 2 (ms) | p95 global (ms) | p99 global (ms) | CPU total (s) |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MQTT | 5000 | 5000 et 5000, à chaque essai | 0 | 0 | 0.33–0.43 | 0.29–0.52 | 1.8–6.5 | 4.8–40.1 | 2.40–3.14 |
| HTTP | 5000 | 5000 et 5000, à chaque essai | 0 | 0 | 0.21–0.28 | 0.46–0.64 | 1.1–1.2 | 2.4–2.9 | 2.69–3.51 |

Plages = minimum–maximum sur les 3 essais. Aucun désordre ni message invalide, aucune nouvelle tentative HTTP. Les deux producteurs ont tenu 500 Hz. Données brutes : [`../reports/transport-two-consumers-2026-12-18.json`](../reports/transport-two-consumers-2026-12-18.json), lancées depuis le commit `a0e70a9`, même machine que plus haut.

**Lecture :**
- **Fiabilité :** égalité. Les deux consommateurs reçoivent les 5 000 messages, sans perte ni doublon, sur les 6 essais.
- **Équité entre consommateurs :** avec MQTT, les deux consommateurs sont servis de la même façon, à 0,1 ms près, parce que le broker les sert en parallèle. Avec HTTP, le second attend que le premier ait répondu : sa médiane est environ deux fois plus haute (0,46–0,64 ms contre 0,21–0,28 ms). Chaque consommateur ajouté rallonge l'attente du dernier.
- **CPU :** HTTP passe devant MQTT. Avec un seul consommateur, il consommait moins (2,00–2,28 s contre 2,33–2,84 s à 500 Hz) ; avec deux, il consomme autant ou plus (2,69–3,51 s contre 2,40–3,14 s), car le producteur fait deux fois le travail d'envoi. Les plages se recouvrent : c'est une tendance, pas un écart net.
- **Pics de latence :** les p95 et p99 de MQTT sont plus élevés et plus variables (jusqu'à 101 ms au maximum sur un essai). La machine n'était pas au repos pendant cette campagne (navigateur et visioconférence ouverts) ; ces pics sont donc à refaire sur une machine au repos avant d'en tirer quoi que ce soit.

**Conclusion sur l'intérêt du broker :** à deux consommateurs, la latence ne départage toujours pas les deux transports, tout reste sous la milliseconde en médiane. Ce qui change, c'est **qui porte la distribution**. Avec MQTT, le producteur (le futur boîtier embarqué) publie une fois et ne connaît que le broker ; ajouter un consommateur ne lui coûte rien, et un consommateur en panne n'est pas son problème. Avec HTTP, le producteur doit connaître chaque consommateur, envoyer tout à chacun et garder une file par consommateur pendant les pannes : son travail grandit avec chaque consommateur. Pour un produit où le même flux doit nourrir le dashboard, le stockage et le calcul, c'est un argument d'architecture en faveur du broker, pas un argument de vitesse. **MQTT reste candidat, pas adopté** : l'essai sur réseau dégradé doit encore dire si cet avantage tient quand le lien est mauvais.

## Conclusion

1. **La performance brute ne justifie pas MQTT.** Sur un seul saut local, HTTP/REST fait aussi bien, voire un peu mieux, en latence et en CPU.
2. **Plusieurs consommateurs : premier signal mesuré (18 décembre).** Avec deux consommateurs, MQTT garde le producteur simple et sert les deux à égalité ; HTTP double le travail du producteur et fait attendre le second consommateur. Aucune perte d'un côté ni de l'autre.
3. **Ce qui pourrait encore le justifier n'est pas mesuré :**
   - un réseau dégradé (latence, pertes, coupures), comme celui d'un véhicule ;
   - une panne longue du côté du boîtier, où un producteur HTTP doit tout garder en mémoire.
4. **Décision :** MQTT reste candidat pour le futur jumeau, pas adopté. HTTP/REST reste un candidat sérieux pour un flux simple, à un seul consommateur.

**Ce qui pourrait changer la décision :** si, sur réseau dégradé, HTTP perd des messages ou décroche nettement plus que MQTT, ou si le produit doit servir plusieurs consommateurs, MQTT prend l'avantage. Sinon, HTTP est plus simple à exploiter, sans broker à faire tourner.

**Limites :**
- une seule machine, sans réseau (boucle locale) ;
- données synthétiques ;
- serveur HTTP de la bibliothèque standard, pas un serveur de production ;
- pas de mesure des octets réellement transmis (en-têtes HTTP contre en-têtes MQTT) ;
- WebSocket et SSE ne sont pas testés.

**Prochains essais du lot #42 :**
1. Réseau dégradé simulé (latence et pertes).
2. ~~Deux consommateurs~~ : fait le 18 décembre, voir plus haut. Reste à refaire sur une machine au repos pour les pics de latence.
3. WebSocket.
4. Octets transmis par message.

## Reproduire

Prérequis : Mosquitto installé (voir le [POC](../../poc/mqtt-telemetry/README.md#reproduire)) et `uv`. Les ports 18830, 18831 et 18832 doivent être libres. Depuis la racine du dépôt :

```sh
uv run --no-project --with paho-mqtt==2.1.0 --with psutil==7.1.3 \
  python benchmarks/transport/bench_transport.py --repeat 3 \
  --output benchmarks/reports/transport-mqtt-http-2026-12-04.json
```

Essai à deux consommateurs seul (environ 1 minute) :

```sh
uv run --no-project --with paho-mqtt==2.1.0 --with psutil==7.1.3 \
  python benchmarks/transport/bench_transport.py --repeat 3 --only two_consumers_500hz \
  --output benchmarks/reports/transport-two-consumers-2026-12-18.json
```

Options : `--only <scénario…>` et `--transports mqtt http`. La campagne complète dure environ 6 minutes. Les ports 18830, 18831 et 18832 doivent être libres.
