# be:bi'

Projet de Nour El Harrak, Georgio Daoud, Credo Luzayangamo et Wafa Lamrini

Le projet est un be:bi construit avec deux micro:bit. Le micro:bit du bébé reste dans sa chambre (programme baptisé « bébé »), le micro:bit des parents reste avec eux (programme baptisé « parent »). Le micro:bit du bébé surveille les mouvements, le bruit, la température, les chutes, joue une berceuse pour calmer le bébé, et avertit le parent lorsqu'un problème se produit. Le micro:bit des parents peut quant à lui compter les doses de lait, demander la température de la chambre, et recevoir les alertes.

Les deux programmes partagent une grande partie de leur code. Cette partie commune est expliquée une seule fois juste ci-dessous ; après cela, chaque programme est détaillé avec ses éléments propres.

## Ce qui est pareil dans les deux programmes

### La radio

Les deux micro:bit communiquent via la radio sur le groupe 2. Si un autre groupe de la classe utilise le même numéro, les messages de ce groupe arriveront chez nous. C'est pourquoi nous vérifions que chaque message est correctement formaté avant de l'accepter.

### Les types de messages

Chaque message a un type, écrit dans le code :
- 0x01 connexion : sert à la sécurité, quand les deux micro:bit se reconnaissent
- 0x02 lait : le nombre de doses données, envoyé par le parent
- 0x03 état d'éveil : l'état du bébé quand il est couché (très agité = alarme chez le parent)
- 0x04 son : le bébé est calme, pleure ou il y a trop de bruit
- 0x05 température : le parent la demande (contenu vide), le bébé répond avec la valeur en degrés. Le bébé utilise aussi ce type pour prévenir tout seul quand la chambre est trop froide ou trop chaude alors qu'il est levé (ça sonne une fois)
- 0x06 chute : le bébé est tombé
- 0x07 alerte température : le bébé est couché et il fait trop froid ou trop chaud (ça sonne jusqu'à A et B)
- 0x08 état d'éveil quand le bébé est levé : le parent affiche l'état sans sonner

Pour l'état et le son, nous n'en envoyons pas le mot lui-même mais sa position dans la liste. Les listes sont ETATS = ["endormi", "agite", "tres_agite"] et ETATS_SON = ["calme", "pleure", "trop_bruyant"]. Ainsi, le mot « agite » est transmis sous la forme du chiffre 1. Le dictionnaire types permet au micro:bit des parents de vérifier que le type reçu existe.

### Le format des messages (TLV)

Un message est construit sous la forme type|longueur|contenu. La fonction construire_message crée le message et la fonction unformat_message le décompose. Cette dernière renvoie la valeur None si le message ne contient pas exactement trois parties, si le type ou la longueur ne sont pas des chiffres, ou si la longueur indiquée ne correspond pas à la longueur réelle du contenu (message abîmé).

### La sécurité

Elle repose sur quatre choses.

Le mot de passe partagé, appelé key, doit être exactement identique sur les deux micro:bit. Chaque message est chiffré dans son intégralité avec un chiffrement de Vigenère (fonction vigenere). D'abord, le mot de passe est utilisé ; ensuite, la clé de session est appliquée une fois la connexion établie.

Les nonces servent à empêcher la rejouabilité d'un ancien message. Chaque message envoyé commence par un nombre à quatre chiffres tiré au hasard (nouveau_nonce), placé devant le contenu sous la forme nonce:contenu. L'ensemble emis conserve les nonces déjà envoyés afin d'éviter d'en réutiliser un. L'ensemble nonce_list conserve les nonces reçus. Si un nonce reçu figure déjà dans cet ensemble, le message est rejeté.

Les fonctions send_packet et receive_packet regroupent ces opérations : send_packet ajoute le nonce, construit le message et le chiffre ; receive_packet déchiffre, vérifie le format, sépare le nonce du contenu, et refuse les nonces déjà vus. Si une anomalie est détectée (clé incorrecte, message abîmé, nonce réutilisé), la fonction renvoie la valeur None.

La connexion par challenge, au démarrage. Au démarrage, la connexion se fait par challenge. Le micro:bit du bébé génère un nombre aléatoire A et l'envoie au micro:bit des parents. Chacun calcule ensuite la même réponse R : la fonction calculate_challenge_response utilise A comme graine pour le générateur aléatoire, de sorte que les deux micro:bit obtiennent le même nombre. Le micro:bit des parents renvoie le hash de R (fonction hashing) ; le micro:bit du bébé compare ce hash avec le sien. Si les deux hash correspondent, cela prouve que le parent connaît le bon mot de passe. La clé de session devient alors K = P + R (le mot de passe suivi de R) et sert à chiffrer le reste des échanges. Comme R varie à chaque connexion, la clé de session varie également.

La fonction hashing fournie en cours n'est pas un véritable hachage cryptographique ; elle n'est pas adaptée pour une utilisation en dehors du cadre pédagogique.

## Le programme bébé

C'est le micro:bit qui repose dans la chambre. Au démarrage, le micro:bit affiche un visage content. Ensuite, le micro:bit envoie sa demande de connexion en boucle. Le micro:bit affiche un « ? » pendant qu'il attend. Le micro:bit affiche une croix si le parent n'a pas répondu dans les deux secondes ou si le mot de passe est incorrect. Le micro:bit affiche un V lorsque la connexion est établie.

### Bébé couché ou bébé levé

Le micro:bit du bébé a deux modes, qui changent avec le bouton B. Au démarrage, le bébé est levé. Quand les parents le mettent au lit, ils appuient sur B (V affiché) ; quand ils le reprennent, ils rappuient sur B (croix affichée). Ce mode change plusieurs choses. Quand le bébé est couché, la pièce doit être calme : on surveille aussi les pleurs, la chambre est trop chaude dès 25 degrés, la berceuse est jouée quand le bébé est agité, et un bébé très agité déclenche l'alarme chez le parent. Quand le bébé est levé, les parents sont à côté et le bébé joue peut-être : les pleurs ne sont pas surveillés, la chambre est trop chaude seulement à 30 degrés, il n'y a pas de berceuse, et pas d'alarme si le bébé est très agité. À chaque appui sur B, la température est revérifiée tout de suite avec les nouveaux seuils et l'état est renvoyé au parent.

### Les mesures

Dix fois par seconde, mesurer_mouvement lit l'accéléromètre et compare la valeur avec la mesure précédente. Le mouvement correspond à la somme des écarts sur x, y et z. Cette fonction détecte aussi la chute libre (freefall). En même temps, le niveau sonore est lu avec le micro.

### La température

Chaque seconde, le micro:bit mesure aussi la température. Trop froid : 16 degrés ou moins. Trop chaud : 25 degrés ou plus si le bébé est couché, 30 degrés ou plus s'il est levé. Quand elle devient anormale, il prévient le parent tout seul, une fois : type 7 si le bébé est couché, type 5 s'il est levé.

### Le système de votes

Toutes les secondes (dix mesures), on fait la moyenne puis un vote : etat_de_la_seconde donne « endormi », « agite » ou « tres_agite », et son_de_la_seconde donne « calme », « pleure » ou « trop_bruyant ». Toutes les cinq secondes (cinq votes), decompte_et_etat et decompte_son prennent le résultat majoritaire. En cas d'égalité, le système garde le plus grave, par sécurité.

Les seuils ont été choisis grâce aux mesures : agité lorsque le mouvement moyen atteint 300, très agité lorsque le mouvement moyen atteint 1000, pleurs lorsque le niveau sonore atteint 25, trop bruyant lorsque le niveau sonore atteint 90.

Le parent n'est prévenu que si l'état a changé depuis le dernier envoi, sinon le parent ne reçoit rien (variables dernier_etat et dernier_son). L'envoi se fait avec envoyer_etat.

### La berceuse

Si le bébé n'est pas endormi, le micro:bit affiche un cœur. S'il a été mis au lit (bouton B), il joue aussi une berceuse d'environ huit secondes. La berceuse ne se relance que lorsque la précédente est terminée. Pendant que la berceuse joue, le micro:bit n'écoute pas le son, sinon le micro entendrait la berceuse et croirait que le bébé pleure. Quand le bébé dort, le micro:bit affiche une image de sommeil.

### La chute

Si une chute est détectée, le micro:bit affiche « SOS », le message de chute est envoyé immédiatement sans attendre les cinq secondes, les décomptes sont remis à zéro et l'état est considéré comme « très agité ».

### Les boutons

Le bouton A fait défiler le nombre de doses de lait reçu du parent. Le bouton B sert à indiquer que le bébé est couché (V) ou qu'il a été repris (croix). Le micro:bit ne peut pas distinguer les pleurs de personnes qui parlent à côté du bébé, donc tant que le bébé n'est pas couché, un son « pleure » est ramené à « calme ». Le son « trop bruyant » est envoyé dans tous les cas. Quand le bébé est couché, l'état est envoyé avec le type 3 (très agité = alarme), sinon avec le type 8 (pas d'alarme).

### Les messages reçus

lire_radio lit tous les messages du parent. Elle met à jour le nombre de doses lorsque le parent en envoie, et lorsqu'un parent demande la température, elle répond avec celle du micro:bit.

## Le programme parent

C'est le micro:bit que les parents gardent avec eux.

Au démarrage, le micro:bit affiche une maison, puis un « ? » en attendant la demande de connexion du bébé. Une fois la connexion établie, le micro:bit affiche un V.

### Le réglage de la dose

Avant de compter quoi que ce soit, le micro:bit règle la taille d'une dose en millilitres. Le micro:bit part de 25 mL. Le bouton A ajoute 25 mL, le bouton B enlève 25 mL (jamais en dessous de 25 mL), et A et B ensemble valident la configuration. Si le parent appuie sur le bouton A ou le bouton B, le micro:bit attend 200 ms pour voir si l'autre bouton suit, afin de ne pas confondre un appui simple avec A + B.

### Le mode normal

Le bouton A ajoute une dose et le bouton B enlève une dose (si ce n'est pas déjà zéro). À chaque changement, le micro:bit envoie le nouveau total au bébé. Toucher le logo affiche le total en millilitres, et le détail s'affiche dans le terminal, par exemple « 3 doses = 75 mL ». Le bouton A et le bouton B ensemble remettent tout à zéro et ramènent le micro:bit au réglage de la taille. Secouer le micro:bit demande la température de la chambre au bébé.

### L'affichage de l'état du bébé

Si le parent ne fait rien pendant trois secondes et qu'aucun texte n'est en train de défiler, le micro:bit affiche l'état du bébé : ZZZ si le bébé dort, un visage surpris si le bébé est agité, DANGER si le bébé est très agité. Le micro:bit retient le dernier état reçu (type 0x03 ou 0x08), et une chute compte comme « très agité ». Pour savoir quand un texte aura fini de défiler, la fonction ecrire calcule l'heure de fin avec running_time() (environ 0,9 seconde par lettre). Sans cette fonction, l'état du bébé couperait les textes en cours.

### Les urgences

Chaque urgence possède un son distinct. Pour un bébé très agité (et couché), une alarme retentit et « DANGER » défile. Si le bébé est levé et très agité, « DANGER » s'affiche seulement, sans alarme. Lorsqu'un bébé pleure, un autre son se déclenche. Un son différent s'active si le bruit est trop fort. Si la chambre est trop froide, une mélodie descendante alerte, et si la chambre est trop chaude, c'est une mélodie montante qui retentit. Quand on secoue le micro:bit, la température s'affiche (par exemple « 21C ») et une alerte sonne une fois si elle est de 16 degrés ou moins ou de 30 degrés ou plus. Les alertes de type 7 sonnent en boucle, comme la chute, jusqu'à ce que le parent appuie sur A et B.

Ces urgences (très agité, pleurs, bruit, et température quand le bébé est levé) sonnent une seule fois et le texte défile en entier (fonction signaler_urgence).

La chute et l'alerte de température quand le bébé est couché sont gérées séparément, car elles sont les plus graves. La sirène (ou la mélodie de froid ou de chaud) se répète sans arrêt et le mot « CHUTE » (ou « 14C FROID », « 26C CHAUD ») défile en boucle jusqu'à ce que le parent appuie simultanément sur les boutons A et B pour confirmer qu'il a vu l'alerte (fonction signaler_en_boucle). Toutes les pressions effectuées pendant une urgence sont effacées grâce aux fonctions oublier_appuis et attendre_a_b_laches, afin d'éviter qu'une dose ne soit ajoutée ou retirée par erreur.

## Pour l'utiliser

Pour l'utiliser, installez le programme bébé sur un micro:bit et le programme parent sur l'autre micro:bit, en conservant le même mot de passe dans les deux. Vous pouvez allumer les deux micro:bits dans n'importe quel ordre : le micro:bit bébé attend et se reconnecte tant que le micro:bit parent ne répond pas. Dès que les deux micro:bits sont connectés, le parent fixe la taille d'une dose, et le système fonctionne alors tout seul. Quand les parents couchent le bébé, ils appuient sur B sur le micro:bit du bébé ; ils rappuient sur B quand ils le reprennent.
