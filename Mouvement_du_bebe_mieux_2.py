# Imports go at the top
from microbit import *
import radio
import music

berceuse = ['C4:4', 'D4', 'E4', 'C4', 'C4', 'D4', 'E4', 'C4',
            'E4:4', 'F4', 'G4:8', 'E4:4', 'F4', 'G4:8']
radio.on()
radio.config(channel=7, address=0x12345678, group=200)

def construire_message(type_msg, contenu):
    longueur = len(contenu)
    return str(type_msg) + "|" + str(longueur) + "|" + contenu

x = accelerometer.get_x()
y = accelerometer.get_y()
z = accelerometer.get_z()
position_prec = (x, y, z)

votes = []   #la liste des états de chaque seconde

while True:
    somme_deltas = 0 #on repart de zéro à chaque seconde

    for i in range(10):  #répéter 10 fois
        x2 = accelerometer.get_x()
        y2 = accelerometer.get_y()
        z2 = accelerometer.get_z()

        if accelerometer.was_gesture("freefall"):
            display.scroll("SOS", wait=False)
            radio.send(construire_message(3, "tres_agite"))
            votes = []
            
        position_actuelle = (x2, y2, z2)
        delta_x = abs(position_prec[0] - position_actuelle[0])
        delta_y = abs(position_prec[1] - position_actuelle[1])
        delta_z = abs(position_prec[2] - position_actuelle[2])
        delta_total = delta_x + delta_y + delta_z

        somme_deltas += delta_total       #ajouter le delta à la somme
        position_prec = position_actuelle
        sleep(100) #un dixième de seconde

    delta_moyen = somme_deltas / 10 #les mouvements moyens de 1 seconde

    # L'état de cette seconde
    if delta_moyen < 300:
        etat_seconde = "endormi"
    elif delta_moyen < 1000:
        etat_seconde = "agite"
    else:
        etat_seconde = "tres_agite"

    votes.append(etat_seconde)   #on ajoute le vote de cette seconde

    # Au bout de 5 secondes, on fait le décompte
    if len(votes) == 5:
        nb_endormi = votes.count("endormi")
        nb_agite = votes.count("agite")
        nb_tres_agite = votes.count("tres_agite")

        max_votes = max(nb_endormi, nb_agite, nb_tres_agite)

        #En cas d'égalité, on choisit l'état le plus grave (sécurité)
        if nb_tres_agite == max_votes:
            etat_final = "tres_agite"
        elif nb_agite == max_votes:
            etat_final = "agite"
        else:
            etat_final = "endormi"

        if etat_final == "endormi":
            display.scroll("ZZZ", wait=False)
        elif etat_final == "agite":
            display.scroll("COUCOU", wait=False)
            music.play(berceuse, wait=False)
        else:
            display.scroll("DANGER", wait=False)
            music.play(berceuse, wait=False)
#Si waitla valeur est True, cette fonction se bloquera 
#jusqu'à la fin de l'animation ; sinon, l'animation se déroulera 
#en arrière-plan. (c'est dans les explications du microbit)
        radio.send(construire_message(3, etat_final))
        print(etat_final)
        votes = []   #on vide la liste pour les 5 secondes suivantes