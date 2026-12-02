#programme parent
#Nour El Harrak, Georgio Daoud, Credo Luzayangamo

from microbit import *
import radio
import music

radio.on()
radio.config(group=2)   # le meme groupe que le microbit bebe

# Ce qui doit être PAREIL dans le parent et bebe

# les types de messages
TYPE_CONNEXION = 0x01     # pour la sécurité (plus tard)
TYPE_LAIT = 0x02          #  nombre de doses
TYPE_ETAT_EVEIL = 0x03    # état du bébé
TYPE_SON = 0x04           #  pleurs / bruit
TYPE_TEMPERATURE = 0x05   #  demande la température (contenu vide)
                          #  la température en degrés
TYPE_CHUTE = 0x06         #  le bébé est tombé

types = {0x01: "connexion", 0x02: "lait", 0x03: "etat_eveil",
         0x04: "son", 0x05: "temperature", 0x06: "chute"}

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
TEMP_FROID = 16           # en dessous : trop froid
TEMP_CHAUD = 25           # au-dessus : trop chaud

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

# partie avec lait

def envoyer_lait(nb_doses):
    """Envoie le nombre de doses à l'enfant."""
    radio.send(construire_message(TYPE_LAIT, str(nb_doses)))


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


def demander_temperature():
    """Demande la température de la chambre à l'enfant (contenu vide)."""
    radio.send(construire_message(TYPE_TEMPERATURE, ""))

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


def signaler_chute():
    """Chute : la sirène sonne en boucle
    tant que le parent n'appuie pas sur A et B (urgence reçue)."""
    display.scroll("CHUTE", wait=False, loop=True)
    music.play(sirene_chute, wait=False, loop=True)   # la sirène tourne en boucle

       # tant que les parents n'ont pas appuyé sur A et B, on attend
    while not (button_a.is_pressed() and button_b.is_pressed()):
        sleep(100)

    music.stop()                 # on arrête la sirene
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
        signaler_chute()
        return True, fin_texte

    # les autres messages contiennent un nombre :
    # pour l'état et le son :la position dans la liste
    # pour la température : les degres
    if not contenu.isdigit():
        return False, fin_texte
    numero = int(contenu)
    # int() pour convertir la cc en nombre 1

    if type_msg == TYPE_ETAT_EVEIL:
        if numero >= len(ETATS):
            return False, fin_texte
        etat = ETATS[numero]
        if etat == "endormi":
            fin_texte = ecrire("ZZZ")
        elif etat == "agite":
            display.show(Image.SURPRISED)  #réveiller mais rien de grave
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
        if t <= TEMP_FROID:
            signaler_urgence(str(t) + "C FROID", son_froid)   # urgence : trop froid
            return True, fin_texte
        elif t >= TEMP_CHAUD:
            signaler_urgence(str(t) + "C CHAUD", son_chaud)   # urgence : trop chaud
            return True, fin_texte
        else:
            fin_texte = ecrire(str(t) + "C OK")               # tout va bien

    return False, fin_texte

# programme principal

display.show(Image.HOUSE)    # image de démarrage du parent
sleep(1500)
display.clear()

#compteur de doses des parent
nb_doses = 0
taille_dose = TAILLE_DEPART  # taille d'une dose (en mL) qu'on regle au démarrage
envoyer_lait(nb_doses)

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
            envoyer_lait(nb_doses)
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
            envoyer_lait(nb_doses)
            derniere_action = running_time() #permet de savoir quand est ce que le texte sera fini
            etat_a_l_ecran = False

        #supprime une dose (si pas fait expres)
        elif button_b.was_pressed():
            if nb_doses > 0:
                nb_doses -= 1
                music.play(music.POWER_DOWN, wait=False)
                envoyer_lait(nb_doses)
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
            demander_temperature()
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
        resultat = unformat_message(message)
        if resultat != None:
            type_msg, contenu = resultat
            urgence, fin_texte = interpreter_message(type_msg, contenu, fin_texte)
            derniere_action = running_time()   #on laisse le message s'afficher
            etat_a_l_ecran = False

            # on retient le dernier état du bébé pour l'afficher plus tard
            if type_msg == TYPE_ETAT_EVEIL and contenu.isdigit():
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