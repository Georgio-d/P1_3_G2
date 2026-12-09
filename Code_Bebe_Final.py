#programme bebe
#Nour El Harrak, Georgio Daoud, Credo Luzayangamo
from microbit import *
import radio
import music
import random   # pour les nonces et le challenge de la sécurité

radio.on()
radio.config(group=2)   # la meme explication du microbit des parents
#Ce qui doit être PAREIL dans parent et bebe

# les types de messages
TYPE_CONNEXION = 0x01     # pour la sécurité (connexion entre les 2 microbits)
TYPE_LAIT = 0x02          #  nombre de doses
TYPE_ETAT_EVEIL = 0x03    # état du bébé quand il est au lit (très agité = alarme chez le parent)
TYPE_SON = 0x04           #  pleurs / bruit
TYPE_TEMPERATURE = 0x05   #  demande la température (contenu vide)
                          #  la température en degrés (ex : "21")
                          #  quand le parent la demande (en secouant son micro:bit)
                          #  ou l'alerte quand le bébé est levé (ça sonne une fois)
TYPE_CHUTE = 0x06         #  le bébé est tombé
TYPE_ALERTE_TEMP = 0x07   #  alerte quand le bébé est couché : trop froid ou trop chaud (ça sonne jusqu'à A et B)
TYPE_ETAT_LEVE = 0x08     #  état du bébé quand il est levé (pas d'alarme : s'il est très agité, il joue peut-être)

types = {0x01: "connexion", 0x02: "lait", 0x03: "etat_eveil",
         0x04: "son", 0x05: "temperature", 0x06: "chute", 0x07: "alerte_temperature", 0x08: "etat_leve"}

# les états : c'est la position dans la liste qui est envoyée
ETATS = ["endormi", "agite", "tres_agite"]
ETATS_SON = ["calme", "pleure", "trop_bruyant"]

# Réglages de l'enfant

berceuse = ['C4:4', 'D4', 'E4', 'C4', 'C4', 'D4', 'E4', 'C4',
            'E4:4', 'F4', 'G4:8', 'E4:4', 'F4', 'G4:8']
DUREE_BERCEUSE = 8000     # la berceuse dure environ 8 secondes

# seuils (choisis grâce à nos mesures)
SEUIL_AGITE = 300         # mouvement moyen ou le bebe devient agite lorsquil depasse 300
SEUIL_TRES_AGITE = 1000   # mouvement  moyen ou le bebe devient tres agite lorsquil depasse 1000
SEUIL_PLEURE = 25         # on mesure les decibelle dans la chambre du bebe
SEUIL_TROP_BRUYANT = 90   #lorsque les son en decibelle depasse 90 le son devient tres fort pour le bebe

# température de la chambre
TEMP_FROID = 16           # 16 degrés ou moins : trop froid (bébé couché ou levé)
TEMP_CHAUD = 25           # bébé couché (il dort) : 25 degrés ou plus c'est trop chaud
TEMP_CHAUD_LEVE = 30      # bébé levé (les parents sont à côté) : trop chaud seulement à 30 degrés ou plus


# TLV meme chose que dans le microbit des parents

def construire_message(type_msg, contenu):
    """
    pre :  type_msg est un int, contenu est une str sans "|".
    post : renvoie "type|longueur|contenu".
    """
    longueur = len(contenu)
    return str(type_msg) + "|" + str(longueur) + "|" + contenu


def unformat_message(message):
    """
    pre :  message est une str.
    post : renvoie type_msg, contenu si le message est correct.
           Sinon, renvoie None.
    """
    message_liste = message.split("|")
    # message_liste contient type, longueur, contenu

    # un message correct a 3 morceaux (sinon c'est peut-être un autre groupe)
    if len(message_liste) != 3:
        return None

    # le type et la longueur doivent être des chiffres
    if not message_liste[0].isdigit():
        return None
    if not message_liste[1].isdigit():
        return None

    type_msg = int(message_liste[0])
    longueur_annoncee = int(message_liste[1])
    contenu = message_liste[2]

    # on vérifie que le message n'est pas abimes
    if longueur_annoncee != len(contenu):
        return None

    return type_msg, contenu


# Sécurité (PAREIL dans parent et bebe)

key = "KEYWORD"          # le mot de passe partagé P (le même sur les deux micro:bit)
nonce_list = set()       # les nonces REÇUS (pour refuser un message rejoué)
emis = set()             # les nonces ÉMIS (pour ne jamais tirer deux fois le même)


def hashing(string):
    """
    Hachage d'une chaîne de caractères fournie en paramètre.
    Le résultat est une chaîne de caractères.
    Attention : cette technique de hachage n'est pas suffisante (hachage dit cryptographique) pour une utilisation en dehors du cours.

    :param (str) string: la chaîne de caractères à hacher
    :return (str): le résultat du hachage
    """
    def to_32(value):
        """
        Fonction interne utilisée par hashing.
        Convertit une valeur en un entier signé de 32 bits.
        Si 'value' est un entier plus grand que 2 ** 31, il sera tronqué.

        :param (int) value: valeur du caractère transformé par la valeur de hachage de cette itération
        :return (int): entier signé de 32 bits représentant 'value'
        """
        value = value % (2 ** 32)
        if value >= 2**31:
            value = value - 2 ** 32
        value = int(value)
        return value

    if string:
        x = ord(string[0]) << 7
        m = 1000003
        for c in string:
            x = to_32((x*m) ^ ord(c))
        x ^= len(string)
        if x == -1:
            x = -2
        return str(x)
    return ""


def vigenere(message, key, decryption=False):
    text = ""
    key_length = len(key)
    key_as_int = [ord(k) for k in key]

    for i, char in enumerate(str(message)):
        # Letters encryption/decryption
        if char.isalpha():
            key_index = i % key_length
            if decryption:
                modified_char = chr((ord(char.upper()) - key_as_int[key_index] + 26) % 26 + ord('A'))
            else:
                modified_char = chr((ord(char.upper()) + key_as_int[key_index] - 26) % 26 + ord('A'))
            # Put back in lower case if it was
            if char.islower():
                modified_char = modified_char.lower()
            text += modified_char
        # Digits encryption/decryption
        elif char.isdigit():
            key_index = i % key_length
            if decryption:
                modified_char = str((int(char) - key_as_int[key_index]) % 10)
            else:
                modified_char = str((int(char) + key_as_int[key_index]) % 10)
            text += modified_char
        else:
            text += char
    return text


def nouveau_nonce():
    """
    Tire un nonce (un nombre à 4 chiffres, sous forme de str) qui n'a jamais été émis.
    Il est mémorisé dans emis avant d'être renvoyé.
    """
    n = str(random.randint(1000, 9999))
    while n in emis:
        n = str(random.randint(1000, 9999))
    emis.add(n)
    return n


def send_packet(key, type_msg, contenu):
    """
    pre :  key est la clé, type_msg est un int, contenu est une str sans "|" ni ":".
    post : envoie le message "type|longueur|nonce:contenu", chiffré en entier avec key.
    Un nouveau nonce est mis devant le contenu de CHAQUE message.
    """
    contenu = nouveau_nonce() + ":" + contenu
    radio.send(vigenere(construire_message(type_msg, contenu), key))


def receive_packet(message, key):
    """
    pre :  message est une str reçue par radio, key est la clé.
    post : renvoie type_msg, contenu (sans le nonce) si le message est correct.
           Sinon (mauvaise clé, message abîmé ou nonce déjà reçu), renvoie None.
    """
    resultat = unformat_message(vigenere(message, key, True))   # True = on déchiffre
    if resultat == None:
        return None
    type_msg, contenu = resultat

    # le contenu est "nonce:message" : on le coupe en 2 au niveau du ":" (comme pour le TLV)
    morceaux = contenu.split(":")
    if len(morceaux) != 2 or not morceaux[0].isdigit():
        return None
    nonce = morceaux[0]
    contenu = morceaux[1]

    # un nonce déjà reçu : quelqu'un rejoue un ancien message, on rejette
    if nonce in nonce_list:
        return None
    nonce_list.add(nonce)

    return type_msg, contenu


def calculate_challenge_response(challenge):
    """
    Calcule la réponse au challenge de connexion.
    Les deux micro:bit font le même calcul : avec la même graine (seed),
    random donne le même nombre sur les deux.
    """
    random.seed(int(challenge))
    return str(random.randint(1000, 9999))


def request_connexion(key):
    """
    pre :  key est le mot de passe P.
    post : envoie la demande de connexion (le challenge A) et attend la confirmation du parent.
           Renvoie R (la clé de session sera K = P + R),
           ou "" si le parent n'a pas le bon mot de passe ou ne répond pas en 2 secondes.
    """
    a = str(random.randint(1000, 9999))     # le challenge A
    send_packet(key, TYPE_CONNEXION, a)

    # on calcule la réponse de notre côté
    r = calculate_challenge_response(a)
    hs = hashing(r)

    # on attend la confirmation Hr du parent (2 secondes maximum)
    debut = running_time()
    while running_time() - debut < 2000:
        msg = radio.receive()
        if msg:
            resultat = receive_packet(msg, key)
            if resultat != None:
                type_msg, hr = resultat
                if type_msg == TYPE_CONNEXION:
                    if hr == hs:
                        return r     # même résultat : le parent a le bon mot de passe
                    return ""        # pas le même : mauvais mot de passe
        sleep(50)
    return ""


def position(liste, element):
    """Renvoie la position de element dans liste.
    Exemple : position(ETATS, "agite") renvoie 1."""
    for i in range(len(liste)):
        if liste[i] == element:
            return i


def envoyer_etat(type_msg, liste, etat, cle_session):
    """Envoie un état au parent : on envoie sa position dans la liste.
    Exemple : envoyer_etat(TYPE_ETAT_EVEIL, ETATS, "agite") envoie "3|1|1"."""
    numero = position(liste, etat)
    send_packet(cle_session, type_msg, str(numero))   # chiffré avec la clé de session
    # dans cette definition le microbit envoi e au parent l'etat du microbit si il est agite tres agite ou normal par le nombre du la list par exemple 1  designe agite 2 tres agite
# mesure

def mesurer_mouvement(position_prec):
    """Une mesure (tous les 1/10 de seconde).
    Renvoie : le delta avec la mesure d'avant, la nouvelle position,
    et s'il y a eu une chute."""
    chute_bebe = False
    if accelerometer.was_gesture("freefall"):
        chute_bebe = True

    x2 = accelerometer.get_x()
    y2 = accelerometer.get_y()
    z2 = accelerometer.get_z()
    position_actuelle = (x2, y2, z2)

    delta_x = abs(position_prec[0] - position_actuelle[0])
    delta_y = abs(position_prec[1] - position_actuelle[1])
    delta_z = abs(position_prec[2] - position_actuelle[2])
    delta = delta_x + delta_y + delta_z

    return delta, position_actuelle, chute_bebe
 # le microbit fait une mesure tous les 1/10 de seconde on compare avec la mesure d'avant pour que on donne la vcaleur exacte au parents
    # Renvoie delta (le mouvement) la nouvelle position et True/False s'il y a eu une chuten et si il ya une chute du bebe le programme envoie touyt de suite aux parents un son d'urgences

def etat_de_la_seconde(somme_deltas):
    """État des mouvements sur 1 seconde (10 mesures)."""
    delta_moyen = somme_deltas / 10
    print(delta_moyen)
    if delta_moyen < SEUIL_AGITE:
        return "endormi"
    elif delta_moyen < SEUIL_TRES_AGITE:
        return "agite"
    else:
        return "tres_agite"
# on calcule la moyenne et on la compare aux seuils SEUIL_AGITE et SEUIL_TRES_AGITE comme on l'a deja defini et ces valeur la ne sont pas choisie au hasard ils osnt choisir suite a des experiences
    # Renvoie "endormi" "agite" ou "tres_agite" selon la valeur trouvé


def son_de_la_seconde(somme_niveaux):
    """État du son sur 1 seconde (10 mesures)."""
    niveau_moyen = somme_niveaux / 10
    if niveau_moyen < SEUIL_PLEURE:
        return "calme"
    elif niveau_moyen < SEUIL_TROP_BRUYANT:
        return "pleure"
    else:
        return "trop_bruyant"
# dans cette definition ici on clcule les decibelle de loa chambres pour voir si le bebe pleure ou il est endormi ou il ya bcp de bruie


# Décompte des votes (toutes les 5 secondes)

def decompte_et_etat(votes):
    """Renvoie l'état qui a le plus de votes.
    En cas d'égalité, on prend le plus grave (sécurité)."""
    nb_endormi = votes.count("endormi")
    nb_agite = votes.count("agite")
    nb_tres_agite = votes.count("tres_agite")

    max_votes = max(nb_endormi, nb_agite, nb_tres_agite)

    if nb_tres_agite == max_votes:
        return "tres_agite"
    elif nb_agite == max_votes:
        return "agite"
    else:
        return "endormi"
# dans cette definition dans notre programme lorsqu'il calcule l'etat du bebe il met des votes et l'etat qui obtient au prmier 5 vote c'est l'etat du bebe si les votes sont egales alors il prend l'etat le plus grave
def decompte_son(votes_son):
    """Pareil pour le son."""
    nb_calme = votes_son.count("calme")
    nb_pleure = votes_son.count("pleure")
    nb_trop_bruyant = votes_son.count("trop_bruyant")

    max_votes = max(nb_calme, nb_pleure, nb_trop_bruyant)

    if nb_trop_bruyant == max_votes:
        return "trop_bruyant"
    elif nb_pleure == max_votes:
        return "pleure"
    else:
        return "calme"
# meme chose pour le son que pour l'etat si les votes d'un son est de 5 il affiche tout de suite si il est bruyant ou il est calme
def etat_temperature(t, bebe_couche):
    """Renvoie "froid", "chaud" ou "ok" selon la température t (en degrés).
    Trop froid : 16 ou moins, que le bébé soit couché ou levé.
    Trop chaud : 25 ou plus si le bébé est couché, 30 ou plus s'il est levé."""
    if t <= TEMP_FROID:
        return "froid"
    elif bebe_couche == True and t >= TEMP_CHAUD:
        return "chaud"
    elif bebe_couche == False and t >= TEMP_CHAUD_LEVE:
        return "chaud"
    else:
        return "ok"


# Lait (reçu du parent)
def lire_radio(total_doses, cle_session):
    """Lit les messages du parent et renvoie le nombre de doses à jour.
    Si le parent demande la température, on lui répond."""
    msg = radio.receive()
    while msg:                       # on lit tous les messages
        resultat = receive_packet(msg, cle_session)   # déchiffre et vérifie le nonce
        if resultat != None:
            type_msg, contenu = resultat
            if type_msg == TYPE_LAIT:
                if contenu.isdigit():
                    total_doses = int(contenu)
            # Quand le parent secoue le microbit, il demande la température
            elif type_msg == TYPE_TEMPERATURE:
                t = temperature()
                send_packet(cle_session, TYPE_TEMPERATURE, str(t))
        msg = radio.receive()        # le message suivant (None s'il n'y en a plus)
    return total_doses

# total_doses le nombre de doses qu'on connaît actuellement
# si le parent demande la température on la lui envoie
# Renvoie le nombre de doses à jour

# Programme principal
def main():
    display.show(Image.HAPPY)    # image de démarrage de l'enfant juste histoire de reconnaitre
    sleep(1000)
    display.clear()

    # connexion : on demande au parent jusqu'à ce qu'il réponde avec le bon mot de passe
    cle_session = ""
    while cle_session == "":
        display.show("?")
        r = request_connexion(key)
        if r != "":
            cle_session = key + r        # la clé de session K = P + R
        else:
            display.show(Image.NO)       # pas de réponse : on réessaie
            sleep(500)
    display.show(Image.YES)              # connexion établie
    sleep(1000)
    display.clear()

    #les variables de base
    position_prec = (accelerometer.get_x(), accelerometer.get_y(), accelerometer.get_z())
    somme_deltas = 0
    somme_niveaux = 0
    nb_mesures = 0
    votes = []
    votes_son = []
    total_doses = 0
    dernier_etat = ""        # dernier état envoyé au parent
    dernier_son = ""         # dernier son envoyé au parent
    fin_berceuse = 0         # l'heure où la berceuse sera finie
    bebe_couche = False      # False = le bébé est levé, True = les parents l'ont mis au lit (bouton B)
    derniere_temp = "ok"     # dernier état de la température ("ok", "froid" ou "chaud")

    while True:
        delta, position_prec, chute_bebe = mesurer_mouvement(position_prec)

        if chute_bebe:
            # si le bebe est en etat de chuite  on prévient tout de suite le parent
            display.scroll("SOS", wait=False)
            send_packet(cle_session, TYPE_CHUTE, "1")
            #bebe tombe et ça remet les décompte à zéro
            votes = []
            votes_son = []
            somme_deltas = 0
            somme_niveaux = 0
            nb_mesures = 0
            dernier_etat = "tres_agite"    # une chute compte comme "très agité"
        else:
            somme_deltas += delta
            somme_niveaux += microphone.sound_level()
            nb_mesures += 1

        # toutes les secondes (10 mesures) un vote
        if nb_mesures == 10:
            votes.append(etat_de_la_seconde(somme_deltas))  #on ajoute le vote de ces secondes
            # pendant la berceuse on n'écoute pas le son (le micro entendrait la berceuse)
            if running_time() > fin_berceuse:
                votes_son.append(son_de_la_seconde(somme_niveaux))
            somme_deltas = 0
            somme_niveaux = 0
            nb_mesures = 0

            # température : le bébé la mesure aussi chaque seconde
            t = temperature()
            etat_temp = etat_temperature(t, bebe_couche)
            # trop froid ou trop chaud : on prévient le parent tout de suite, tout seul (sans qu'il secoue)
            # seulement quand ça change (sinon il recevrait la même alerte chaque seconde)
            if etat_temp != derniere_temp:
                if etat_temp != "ok":
                    if bebe_couche == True:
                        send_packet(cle_session, TYPE_ALERTE_TEMP, str(t))    # bébé au lit : ça sonne jusqu'à A et B
                    else:
                        send_packet(cle_session, TYPE_TEMPERATURE, str(t))    # bébé levé : ça sonne une fois
                derniere_temp = etat_temp

        # toutes les 5 secondes (5 votes) et on prend la majorité
        if len(votes) == 5:

            #etat du bebe
            etat_final = decompte_et_etat(votes)
            print(etat_final)
            # on prévient le parent seulement si l'état a changé si non les parents reçoit rien
            if etat_final != dernier_etat:
                if bebe_couche == True:
                    envoyer_etat(TYPE_ETAT_EVEIL, ETATS, etat_final, cle_session)   # au lit : très agité = alarme
                else:
                    envoyer_etat(TYPE_ETAT_LEVE, ETATS, etat_final, cle_session)    # levé : juste l'état, pas d'alarme
                dernier_etat = etat_final

            #rassurer le beb
            if etat_final == "endormi":
                display.show(Image.ASLEEP)
            else:
                display.show(Image.HEART)
                # la berceuse seulement si le bébé est au lit (levé, il joue peut-être, pas besoin de berceuse)
                # et on la relance seulement si la précédente est finie
                if bebe_couche == True and running_time() > fin_berceuse:
                    music.play(berceuse, wait=False)
                    fin_berceuse = running_time() + DUREE_BERCEUSE

            votes = []   #on vide la liste pour les 5 secondes suivantes

            # son
            if len(votes_son) > 0:
                son_final = decompte_son(votes_son)
                # si le bébé n'est pas au lit, les parents peuvent être à côté et parler
                # on est pas capable de distinguer pleures et les gens qui parlent
                # donc on n'envoie pas d'urgence pour les pleurs, seulement si c'est vraiment trop bruyant
                if son_final == "pleure" and bebe_couche == False:
                    son_final = "calme"
                if son_final != dernier_son:
                    envoyer_etat(TYPE_SON, ETATS_SON, son_final, cle_session)
                    dernier_son = son_final
            votes_son = []

        #la quantite reçu des on peut les voir en appuiyant le bouttons A
        total_doses = lire_radio(total_doses, cle_session)

        if button_a.was_pressed():
            if total_doses <= 1:
                display.scroll("Lait:" + str(total_doses) + " dose", wait=False)
            else:
                display.scroll("Lait:" + str(total_doses) + " doses", wait=False)

        # bouton B : les parents mettent le bébé au lit, ou le reprennent
        # bébé au lit : la pièce doit être calme, donc là on surveille aussi les pleurs,
        # la température est trop chaude dès 25 degrés (au lieu de 30),
        # il y a la berceuse quand il est agité et l'alarme quand il est très agité
        if button_b.was_pressed():
            if bebe_couche == False:
                bebe_couche = True
                display.show(Image.YES)    # V : le bébé est au lit, on surveille les pleurs
            else:
                bebe_couche = False
                display.show(Image.NO)     # croix : le bébé est levé, on ne surveille plus les pleurs
            derniere_temp = "ok"   # on revérifie la température tout de suite avec les nouveaux seuils
            dernier_etat = ""      # et on renvoie l'état au parent (au lit, très agité devient une alarme)

        sleep(100)


main()