from microbit import *

while True:
    somme_niveaux = 0       #on repart de zéro à chaque fenêtre de 3 secondes

    for i in range(30):  #30 mesures, une tous les 1/10 de seconde
        niveau = microphone.sound_level()  #niveau sonore
        somme_niveaux += niveau
        sleep(100)

    niveau_moyen = somme_niveaux / 30 # le niveau moyen sur 3 secondes
    print(niveau_moyen)

    if niveau_moyen < 2:
        display.scroll("...", wait=False)
        print("No sound")
    elif niveau_moyen < 7:
        display.scroll(":D", wait=False)
        print("Petits chuchotements")
    elif niveau_moyen < 15:
        display.scroll("Blablabla", wait=False)
        print("Parle")
    elif niveau_moyen < 25:
        display.scroll("Bruit", wait=False)
        print("Bruyant")
    elif niveau_moyen < 60:
        display.scroll("PLEURE", wait=False)
        print("Le bébé pleure ou rigole")
    elif niveau_moyen < 90:
        display.scroll("CRIE", wait=False)
        print("C'est très bruyant")
    else:
        display.scroll("SOS", wait=False)
        print("Environnement non adapté pour le bébé")