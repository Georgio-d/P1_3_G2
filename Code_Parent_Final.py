#programme parent
#Nour El Harrak, Georgio Daoud, Credo Luzayangamo

from microbit import *
import radio
import music
import random   # pour les nonces et le challenge de la sécurité

radio.on()
radio.config(group=2)   # le meme groupe que le microbit bebe

# Ce qui doit être PAREIL dans le parent et bebe

# les types de messages
TYPE_CONNEXION = 0x01     # pour la sécurité (connexion entre les 2 microbits)
TYPE_LAIT = 0x02          #  nombre de doses
TYPE_ETAT_EVEIL = 0x03    # état du bébé quand il est au lit (très agité = alarme)
TYPE_SON = 0x04           #  pleurs / bruit
TYPE_TEMPERATURE = 0x05   #  demande la température (contenu vide)
                          #  la température en degrés (la réponse quand on secoue,
                          #  ou l'alerte quand le bébé est levé : ça sonne une fois)
TYPE_CHUTE = 0x06         #  le bébé est tombé
TYPE_ALERTE_TEMP = 0x07   #  alerte quand le bébé est couché : trop froid ou trop chaud (ça sonne jusqu'à A et B)
TYPE_ETAT_LEVE = 0x08     #  état du bébé quand il est levé (pas d'alarme : s'il est très agité, il joue peut-être)

types = {0x01: "connexion", 0x02: "lait", 0x03: "etat_eveil",
         0x04: "son", 0x05: "temperature", 0x06: "chute", 0x07: "alerte_temperature", 0x08: "etat_leve"}

# les états : c'est la position dans la liste qui est envoyée
ETATS = ["endormi", "agite", "tres_agite"]
ETATS_SON = ["calme", "pleure", "trop_bruyant"]


# Réglages du parent


# un son différent pour chaque urgence:
alarme = ["A5:4", "E5:4", "A5:4", "E5:4"]                          # bébé tres agité
son_pleure = ["E5:2", "C5:4"]                                     # bébé qui pleure
son_bruit = ["G4:4", "G4:4"]                                      # trop de bruit
sirene_chute = ["C6:2", "G5:2", "C6:2", "G5:2", "C6:2", "G5:2", "C6:2", "G5:2"]  # chute

son_froid = ["C5:2", "A4:2", "F4:4"]                               # chambre trop froide
son_chaud = ["F4:2", "A4:2", "C5:4"]                               # chambre trop chaude

# la taille d'une dose de lait (en ml) qu'on regle au démarrage
TAILLE_DEPART = 25        # la taille proposer au départ
PAS_ML = 25               # A ajoute 25 ml, B enlève 25 ml
TAILLE_MIN = 25           # une dose ne peut pas etre = 0 ml

# température de la chambre
TEMP_FROID = 16           # 16 degrés ou moins : trop froid
TEMP_CHAUD_LEVE = 30      # 30 degrés ou plus : trop chaud même quand le bébé est levé
                          # (bébé couché : c'est l'enfant qui prévient dès 25 degrés, avec le type 7)

# si le parent ne fait rien pendant 3 secondes, on affiche l'état du bébé
DELAI_ETAT = 3000



# TLV meme chose que dans le microbit bébé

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


def respond_to_connexion_request(key):
    """
    pre :  key est le mot de passe P.
    post : si l'enfant a envoyé une demande de connexion (le challenge A),
           on calcule la réponse R et on renvoie Hr (le hash de R) à l'enfant, chiffré avec P.
           Renvoie R (la clé de session sera K = P + R), ou "" s'il n'y a pas de bonne demande.
    """
    msg = radio.receive()
    if msg == None:
        return ""
    resultat = receive_packet(msg, key)
    if resultat == None:
        return ""
    type_msg, challenge = resultat
    if type_msg != TYPE_CONNEXION or not challenge.isdigit():
        return ""

    r = calculate_challenge_response(challenge)
    send_packet(key, TYPE_CONNEXION, hashing(r))   # on confirme avec Hr
    return r

# partie avec lait

def envoyer_lait(nb_doses, cle_session):
    """Envoie le nombre de doses à l'enfant (chiffré avec la clé de session)."""
    send_packet(cle_session, TYPE_LAIT, str(nb_doses))


def ecrire(texte):
    """Fait défiler le texte sans bloquer.
    Renvoie l'heure où le texte aura fini de défiler
    (une lettre met à peu près 0,9 seconde à passer)."""
    display.scroll(texte, wait=False)
    return running_time() + len(texte) * 900
#Dans la documentation, display.scroll décale le texte d'une colonne toutes les 150 ms.
#Une lettre fait environ 5 colonnes + une colonne vide ,
#donc environ 6 colonnes, soit 6 fois 150 = 900

def afficher_etat_bebe(etat):
    """Fait défiler en boucle l'état du bébé."""
    if etat == "endormi":
        display.scroll("ZZZ", wait=False, loop=True)
    elif etat == "agite":
        display.show(Image.SURPRISED)     # réveiller mais rien de grave
    else:
        display.scroll("DANGER", wait=False, loop=True)   # très agité
#wait = false comme ça, le programme continue sans s'interrompre avec le texte

def afficher_taille(taille):
    """affiche en boucle la taille d'une dose, par exemple "25mL"""
    display.scroll(str(taille) + "mL", wait=False, loop=True)


def texte_doses(nb):
    """Renvoie "1 dose" ou "3 doses" (avec ou sans s)."""
    if nb <= 1:
        return str(nb) + " dose"
    else:
        return str(nb) + " doses"


def demander_temperature(cle_session):
    """Demande la température de la chambre à l'enfant (contenu vide, mais il y a quand même le nonce)."""
    send_packet(cle_session, TYPE_TEMPERATURE, "")

# les urgences

def oublier_appuis():
    """On efface les appuis faits pendant une urgence
    (sinon ça ajouterait ou supprimerait une dose par erreur)."""
    button_a.was_pressed()
    button_b.was_pressed()
#c'est dans la documentation : en gros ça retourne un booléen puis reset

def attendre_a_b_laches():
    """On attend que le parent lâche A et B, puis on efface les appuis.
    (sinon, au tour suivant, le programme croirait que A et B sont encore appuyés)"""
    while button_a.is_pressed() or button_b.is_pressed():
        sleep(100)
    oublier_appuis()


def signaler_urgence(texte, son):
    """Urgence : le son sonne et le texte défile en entier."""
    music.play(son, wait=False)
    display.scroll(texte)        # sans wait=False : on attendrait la fin du texte (c'est problématique)
    oublier_appuis()


def signaler_en_boucle(texte, son):
    """Chute, trop froid ou trop chaud : le son sonne en boucle et le texte défile en boucle
    tant que le parent n'appuie pas sur A et B (urgence reçue)."""
    display.scroll(texte, wait=False, loop=True)
    music.play(son, wait=False, loop=True)   # le son tourne en boucle

       # tant que les parents n'ont pas appuyé sur A et B, on attend
    while not (button_a.is_pressed() and button_b.is_pressed()):
        sleep(100)

    music.stop()                 # on arrête le son
    display.show(Image.YES)      # V :urgence reçu

    # on attend que le parent lâche A et B
    # sinon le programme croirait qu'il veut tout recommencer
    attendre_a_b_laches()
    sleep(500)
    display.clear()

# Messages de l'enfant

def interpreter_message(type_msg, contenu, fin_texte):
    """
    pre :  type_msg est un int et contenu est une str,
           fin_texte est l'heure où le texte qui défile sera fini.
    post : ça affiche ce que l'enfant a envoyé :
           True si c'est une urgence (sinon False),
           et fin_texte mis à jour si on a écrit un texte.
    """
    if type_msg not in types:
        print("Type inconnu")
        return False, fin_texte

    # chute :la plus grave des urgences !!!!!!
    if type_msg == TYPE_CHUTE:
        signaler_en_boucle("CHUTE", sirene_chute)
        return True, fin_texte

    # les autres messages contiennent un nombre :
    # pour l'état et le son :la position dans la liste
    # pour la température : les degres
    if not contenu.isdigit():
        return False, fin_texte
    numero = int(contenu)
    # int() pour convertir la cc en nombre 1

    if type_msg == TYPE_ETAT_EVEIL or type_msg == TYPE_ETAT_LEVE:
        if numero >= len(ETATS):
            return False, fin_texte
        etat = ETATS[numero]
        if etat == "endormi":
            fin_texte = ecrire("ZZZ")
        elif etat == "agite":
            display.show(Image.SURPRISED)  #réveiller mais rien de grave
        elif type_msg == TYPE_ETAT_LEVE:
            # très agité mais le bébé n'est pas au lit : il joue peut-être, donc pas d'alarme
            afficher_etat_bebe(etat)
        else:
            signaler_urgence("DANGER", alarme)
            return True, fin_texte

    elif type_msg == TYPE_SON:
        if numero >= len(ETATS_SON):
            return False, fin_texte
        son = ETATS_SON[numero]
        if son == "pleure":
            signaler_urgence("PLEURE", son_pleure)
            return True, fin_texte
        elif son == "trop_bruyant":
            signaler_urgence("BRUIT", son_bruit)
            return True, fin_texte

    elif type_msg == TYPE_TEMPERATURE:
        t = numero      # la température en degrés
        # la réponse quand on secoue, ou l'alerte quand le bébé est levé :
        # trop froid ou trop chaud, ça sonne une fois (pas besoin d'appuyer sur A et B)
        if t <= TEMP_FROID:
            signaler_urgence(str(t) + "C FROID", son_froid)   # urgence : trop froid
            return True, fin_texte
        elif t >= TEMP_CHAUD_LEVE:
            signaler_urgence(str(t) + "C CHAUD", son_chaud)   # urgence : trop chaud
            return True, fin_texte
        else:
            fin_texte = ecrire(str(t) + "C")                  # on affiche juste la température

    elif type_msg == TYPE_ALERTE_TEMP:
        t = numero
        # alerte quand le bébé est couché : comme la chute, ça sonne jusqu'à ce que le parent appuie sur A et B
        if t <= TEMP_FROID:
            signaler_en_boucle(str(t) + "C FROID", son_froid)   # urgence : trop froid
        else:
            signaler_en_boucle(str(t) + "C CHAUD", son_chaud)   # urgence : trop chaud
        return True, fin_texte

    return False, fin_texte

# programme principal
def main():

    display.show(Image.HOUSE)    # image de démarrage du parent
    sleep(1500)
    display.clear()

    # connexion : on attend la demande de l'enfant (le "?" reste affiché en attendant)
    cle_session = ""
    display.show("?")
    while cle_session == "":
        r = respond_to_connexion_request(key)
        if r != "":
            cle_session = key + r    # la clé de session K = P + R
        sleep(50)
    display.show(Image.YES)      # connexion établie
    sleep(1000)
    display.clear()

    #compteur de doses des parent
    nb_doses = 0
    taille_dose = TAILLE_DEPART  # taille d'une dose (en mL) qu'on regle au démarrage
    envoyer_lait(nb_doses, cle_session)

    etat_bebe = "endormi"              # le dernier état du bébé reçu
    derniere_action = running_time()   # heure de la dernière chose affiché
    #c'est très important et différent de sleep: En gros, running_time,
    #c'est un chrono qui démarre quand on allume le
    #microbit. Ca compte en millisecondes,
    #donc après 3 secondes il affiche 3000.

    etat_a_l_ecran = False             # True si l'état du bébé est deja à l'écran
    fin_texte = 0                      # heure ou le texte qui défile sera fini
                                       # et aussi ,l'état du bébé ne doit pas couper un texte

    # mode "reglage" : on règle la taille d'une dose : A = +25 ml, B = -25 ml, A et B en même temps = valider
    # mode "normal"  : on compte les doses
    # au démarrage, on commence par régler la taille donc le lait
    mode = "reglage"
    display.show(Image.YES)      # V : on est dans le réglage de la taille
    sleep(500)
    afficher_taille(taille_dose)
    oublier_appuis()

    while True:

        #mode normal : on compte les doses
        if mode == "normal":

            #tout recommencer : on remet a zéro et on re-regle la taille
            if button_a.is_pressed() and button_b.is_pressed():
                nb_doses = 0
                music.play(music.BA_DING, wait=False)
                envoyer_lait(nb_doses, cle_session)
                # on attend que A et B soient lacher,
                attendre_a_b_laches()

                mode = "reglage"
                display.show(Image.YES)
                sleep(500)
                afficher_taille(taille_dose)

            #ajoute une dose
            elif button_a.was_pressed():
                nb_doses += 1
                fin_texte = ecrire(texte_doses(nb_doses))   #Sans ça l'état du bébé couperait le texte au bout de 3 secondes(problème qu'on a eu).
    # fin_texte : heure où le texte aura fini de défiler sur l'écran. on la calcule
    # avec l'heure actuelle + le nombre de lettres x 900 ms, parce qu'une lettre met environ
    # 0,9 seconde à passer (voir doc)

                music.play(music.POWER_UP, wait=False)
                envoyer_lait(nb_doses, cle_session)
                derniere_action = running_time() #permet de savoir quand est ce que le texte sera fini
                etat_a_l_ecran = False

            #supprime une dose (si pas fait expres)
            elif button_b.was_pressed():
                if nb_doses > 0:
                    nb_doses -= 1
                    music.play(music.POWER_DOWN, wait=False)
                    envoyer_lait(nb_doses, cle_session)
                fin_texte = ecrire(texte_doses(nb_doses))
                derniere_action = running_time()
                etat_a_l_ecran = False

            #logo : total en mL
            #sur l'écran :juste le total, par exp "75mL"
            #dans le terminal : tout le détail par exp "3 doses = 75mL"
            elif pin_logo.is_touched():
                total_ml = nb_doses * taille_dose
                fin_texte = ecrire(str(total_ml) + "mL")
                print(texte_doses(nb_doses) + " = " + str(total_ml) + "mL")


                while pin_logo.is_touched():
                    sleep(100)
                derniere_action = running_time()
                etat_a_l_ecran = False
    # on attend que le doigt quitte le logo (sinon le texte va spam sur l'affichage (problème qu'on a eu))

    #secouer le microbit : on demande la température
            elif accelerometer.was_gesture("shake"):
                demander_temperature(cle_session)
                derniere_action = running_time()
                etat_a_l_ecran = False

            #le parent ne fait rien depuis 3sec et aussi il y'a aucun texte qui defile :on affiche l'état du bébé (1x sinon ca defile a chaque tour)
            elif running_time() - derniere_action >= DELAI_ETAT and running_time() >= fin_texte:
                #on calcule le temps passé depuis la dernière action du parent
                #Si c'est au moins depuis 3 secondes qu'il n'y a plus d'action
                #heure actuelle a dépassé l'heure de fin du texte, donc plus aucun texte n'est en train de défiler.
                if etat_a_l_ecran == False:
                    afficher_etat_bebe(etat_bebe)
                    etat_a_l_ecran = True

        #Mode reglage :on règle la taille d'une dose
        else:
            valider = False

            # A et B en même temps : on valide
            if button_a.is_pressed() and button_b.is_pressed():
                valider = True

            # A :+25 ml
            elif button_a.was_pressed():
                # on attend un peu : si B est appuyé aussi c'est A+B (valider)
                sleep(200)
                if button_b.is_pressed():
                    valider = True
                else:
                    taille_dose += PAS_ML
                    afficher_taille(taille_dose)

            # B :-25 ml (jamais en dessous de 25ml)
            elif button_b.was_pressed():
                # meme chose: si A est appuyé aussi c'est A+B (valider)
                sleep(200)
                if button_a.is_pressed():
                    valider = True
                else:
                    if taille_dose > TAILLE_MIN:
                        taille_dose -= PAS_ML
                    afficher_taille(taille_dose)

            if valider == True:
                mode = "normal"
                display.show(Image.YES)      # V : taille enregistrer
                # on attend que A et B soient lâcher sinon A+B remettrait tout de suite tout a 0
                attendre_a_b_laches()
                sleep(500)
                fin_texte = ecrire(str(taille_dose) + "mL")
                derniere_action = running_time()
                etat_a_l_ecran = False

        #Messages bebe
        message = radio.receive()
        if message:
            resultat = receive_packet(message, cle_session)
            if resultat != None:
                type_msg, contenu = resultat
                urgence, fin_texte = interpreter_message(type_msg, contenu, fin_texte)
                derniere_action = running_time()   #on laisse le message s'afficher
                etat_a_l_ecran = False

                # on retient le dernier état du bébé pour l'afficher plus tard
                if (type_msg == TYPE_ETAT_EVEIL or type_msg == TYPE_ETAT_LEVE) and contenu.isdigit():
                    numero = int(contenu)
                    if numero < len(ETATS):
                        etat_bebe = ETATS[numero]

                # une chute compte comme "très agité" petit detail (le cas le plus grave)
                if type_msg == TYPE_CHUTE:
                    etat_bebe = "tres_agite"

                # pendant le réglage : on réaffiche la taille car le message l'a remplacer à l'écran

                if mode == "reglage":
                    afficher_taille(taille_dose)

        sleep(100)


main()