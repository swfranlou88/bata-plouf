"""Les écrans de veille de l'accueil : ce qu'on regarde sans rien y lire.

Au démarrage, l'accueil montre les nouveautés. Mais on revient à l'accueil
vingt fois par jour, et relire vingt fois la même liste ne sert à rien :
au retour, c'est un écran de veille qui s'affiche, tiré au sort.

Un écran de veille ne dit rien du logiciel — ni chiffres, ni nouveautés :
c'est un décor. Il s'anime pendant qu'on le regarde et s'arrête dès qu'on
le quitte, pour ne pas faire tourner le ventilateur dans le vide.

Pour en ajouter un : une classe qui hérite d'EcranVeille, le décorateur
« @ecran », et rien d'autre. Le registre fait le reste, et le tirage au
sort le prendra en compte.
"""

import random
from math import cos, pi, sin

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QPainter
from PySide6.QtWidgets import QWidget

# Les écrans connus, dans l'ordre où ils se sont déclarés.
ECRANS: list[type] = []


def ecran(classe):
    """Inscrit un écran au registre des veilles."""
    ECRANS.append(classe)
    return classe


def ecran_au_hasard(parent=None, sauf=None):
    """Un écran tiré au sort, de préférence pas le même que la dernière fois.

    « sauf » est la classe qu'on vient de montrer : tant qu'il y a le
    choix, on en prend une autre, sinon deux passages d'affilée sur
    l'accueil donneraient deux fois le même décor.
    """
    if not ECRANS:
        return None
    choix = [c for c in ECRANS if c is not sauf] or list(ECRANS)
    return random.choice(choix)(parent)


class EcranVeille(QWidget):
    """Un décor animé, qui ne tourne que lorsqu'on le regarde.

    La cadence est volontairement basse : ces écrans tournent sur le
    portable d'un artisan, pas sur une machine de jeu, et vingt images par
    seconde suffisent largement à une animation de texte.
    """

    # Millisecondes entre deux images.
    cadence = 60
    # Le fond est toujours sombre, clair ou sombre le thème du système :
    # c'est un écran, pas une page du logiciel.
    fond = "#05080d"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.temps = 0.0
        self.setAutoFillBackground(False)
        self.setMinimumHeight(260)
        police = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        police.setPointSizeF(max(10.0, police.pointSizeF()))
        police.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(police)
        self._horloge = QTimer(self)
        self._horloge.timeout.connect(self._avancer)

    # --- le moteur --------------------------------------------------------

    def _avancer(self) -> None:
        self.temps += self.cadence / 1000.0
        self.avancer()
        self.update()

    def avancer(self) -> None:
        """Appelée à chaque image, avant le dessin. À garnir si besoin."""

    def showEvent(self, evenement):
        super().showEvent(evenement)
        self._horloge.start(self.cadence)

    def hideEvent(self, evenement):
        # Un écran caché qui continue de calculer, c'est une batterie qui
        # se vide pour un décor que personne ne voit.
        self._horloge.stop()
        super().hideEvent(evenement)

    # --- le dessin --------------------------------------------------------

    def lignes(self, colonnes: int, rangees: int) -> list[list[tuple]]:
        """L'image du moment : une liste de rangées de (texte, couleur)."""
        raise NotImplementedError

    def paintEvent(self, _evenement) -> None:
        peintre = QPainter(self)
        peintre.fillRect(self.rect(), QColor(self.fond))
        mesures = QFontMetricsF(self.font())
        largeur = mesures.horizontalAdvance("M")
        hauteur = mesures.height()
        if largeur <= 0 or hauteur <= 0:
            return
        colonnes = max(20, int((self.width() - 24) / largeur))
        rangees = max(6, int((self.height() - 20) / hauteur))
        peintre.setFont(self.font())
        y = 10 + mesures.ascent()
        for rangee in self.lignes(colonnes, rangees):
            x = 12.0
            for texte, couleur in rangee:
                if texte.strip():
                    peintre.setPen(QColor(couleur))
                    peintre.drawText(QRectF(x, y - mesures.ascent(),
                                            largeur * len(texte), hauteur),
                                     int(Qt.AlignmentFlag.AlignLeft
                                         | Qt.AlignmentFlag.AlignVCenter),
                                     texte)
                x += largeur * len(texte)
            y += hauteur
        peintre.end()


# --- l'hélice ------------------------------------------------------------

# Les bases vont par paires : une adénine en face d'une thymine, une
# guanine en face d'une cytosine. Le détail ne sert à rien ici, sinon à ce
# que les lettres de l'écran ne soient pas posées au hasard.
PAIRES = {"A": "T", "T": "A", "G": "C", "C": "G"}
BASES = "ATGC"

BLEU_VIF = "#66e0ff"
BLEU = "#2f9fd0"
BLEU_SOMBRE = "#1b5f80"
ROUGE = "#ff4d4d"
ROUGE_SOMBRE = "#8c1f1f"
GRIS = "#4a5a66"
BLANC = "#d9eef7"


@ecran
class EcranAdn(EcranVeille):
    """Une double hélice qui tourne, et une anomalie qui s'allume en rouge.

    Le séquençage d'un prélèvement, tel qu'on se l'imagine : l'hélice
    défile, la machine annonce ce qu'elle lit, et de loin en loin un
    fragment vire au rouge — contaminé. L'alerte tient quelques secondes,
    puis la machine reprend sa lecture ailleurs.

    Tout est faux, bien sûr. C'est un fond d'écran.
    """

    cadence = 60
    # Secondes de lecture tranquille avant qu'un fragment ne se signale,
    # puis durée de l'alerte.
    # Un tour d'hélice tous les seize crans, une paire de bases tous les
    # trois : entre deux paires, on voit le ruban plutôt qu'une échelle.
    PAS = 0.40
    PAS_BARREAU = 3
    # Rangées par seconde : le ruban glisse, il ne file pas.
    VITESSE = 1.5
    AVANT_ALERTE = (6.0, 11.0)
    DUREE_ALERTE = 5.0
    # Le rouge ne s'allume ni ne s'éteint d'un coup : il monte et
    # redescend en une seconde. Un basculement sec faisait sursauter.
    FONDU = 1.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bases = [random.choice(BASES) for _ in range(400)]
        self.depart = 0
        self.alerte_a = random.uniform(*self.AVANT_ALERTE)
        self.alerte = None
        # Ce que la dernière image a réellement affiché : c'est là-dedans
        # qu'on choisit le fragment fautif, sinon il tomberait toujours
        # dans le haut de l'écran.
        self.rangees_vues = 14
        self.echantillon = (f"{random.choice('ABCDEFGH')}-"
                            f"{random.randint(100, 999)}")

    # --- l'état -----------------------------------------------------------

    def glissement(self) -> int:
        """De combien de crans le ruban a monté depuis le début."""
        return int(self.temps * self.VITESSE)

    def avancer(self) -> None:
        self.depart = self.glissement()
        if self.alerte is None and self.temps >= self.alerte_a:
            hauteur = random.randint(2, 5)
            # Le fragment se marque dans le bas de l'écran : il montera
            # avec le ruban pendant toute l'alerte, sous les yeux.
            bas = max(1, self.rangees_vues - hauteur - 1)
            ecran = random.randint(max(1, bas - 3), bas)
            # On le retient par sa place dans le ruban, et non par sa
            # rangée d'écran : marqué une fois, il suit son brin.
            self.alerte = (ecran + self.depart, hauteur)
        elif self.alerte is not None and \
                self.temps >= self.alerte_a + self.DUREE_ALERTE:
            self.alerte = None
            self.alerte_a = self.temps + random.uniform(*self.AVANT_ALERTE)

    def _ardeur(self, rangee: int) -> float:
        """De 0 à 1 : à quel point cette rangée est rouge, en ce moment."""
        if self.alerte is None:
            return 0.0
        debut, hauteur = self.alerte
        if not debut <= rangee + self.glissement() < debut + hauteur:
            return 0.0
        depuis = self.temps - self.alerte_a
        reste = self.DUREE_ALERTE - depuis
        return max(0.0, min(1.0, depuis / self.FONDU, reste / self.FONDU))

    def _intensite(self) -> float:
        """L'ardeur de l'alerte en cours, où qu'elle soit sur l'écran."""
        if self.alerte is None:
            return 0.0
        depuis = self.temps - self.alerte_a
        reste = self.DUREE_ALERTE - depuis
        return max(0.0, min(1.0, depuis / self.FONDU, reste / self.FONDU))

    # --- l'image ----------------------------------------------------------

    def lignes(self, colonnes: int, rangees: int) -> list[list[tuple]]:
        image = [self._entete(colonnes)]
        hauteur_helice = max(6, rangees - 5)
        largeur_helice = min(40, max(14, colonnes - 40))
        # L'hélice respire un peu au lieu de se coller au bord gauche.
        marge = " " * max(2, (colonnes - largeur_helice - 34) // 3)
        # C'est dans cette hauteur-là que le prochain fragment fautif
        # sera tiré : l'écran n'a pas toujours la même taille.
        self.rangees_vues = hauteur_helice
        for rangee in range(hauteur_helice):
            image.append([(marge, GRIS)]
                         + self._rangee(rangee, largeur_helice))
        image.append([])
        image.append(self._pied(colonnes))
        return image

    def _entete(self, colonnes: int) -> list[tuple]:
        lu = int((self.temps * 7.3) % 100)
        titre = f"  SÉQUENÇAGE — ÉCHANTILLON {self.echantillon}"
        jauge = "█" * (lu // 5) + "░" * (20 - lu // 5)
        k = self._ardeur(self.alerte[0]) if self.alerte else 0.0
        # 37 : ce que prennent la jauge, le pourcentage et l'état, à
        # droite. L'en-tête doit tenir dans la largeur comme le reste.
        ligne = [(titre.ljust(max(0, colonnes - 37)), BLEU)]
        ligne.append((f"[{jauge}] ", BLEU_SOMBRE))
        ligne.append((f"{lu:3d}%  ", BLANC))
        ligne.append(("ANOMALIE" if k > 0.45 else "LECTURE ",
                      self._teinte(BLEU_VIF, ROUGE, k)))
        return ligne

    def _rangee(self, rangee: int, largeur: int) -> list[tuple]:
        """Une ligne du ruban : les deux brins, et parfois une paire.

        Les brins sont des traits continus — « \\ », « | », « / » selon
        la pente —, et tous les trois crans seulement vient une paire de
        bases reliée par ses pointillés. Ce qui donne l'air du ruban,
        c'est le vide entre les paires, pas leur accumulation.
        """
        # L'hélice est dessinée une fois pour toutes : sa forme ne
        # dépend que de la rangée d'écran, jamais du temps. Ce qui monte,
        # c'est la séquence — les paires de bases et ce qu'on en dit.
        # Faire tourner la forme en plus donnait le mal de mer.
        rang_ruban = rangee + self.glissement()
        phase = rangee * self.PAS

        milieu = largeur / 2.0
        ampleur = milieu * 0.94
        gauche = milieu + ampleur * sin(phase)
        droite = milieu - ampleur * sin(phase)
        pente = cos(phase)          # la direction du brin gauche
        devant = pente >= 0         # quel brin passe devant l'autre

        barreau = rang_ruban % self.PAS_BARREAU == 0
        base = self.bases[(rang_ruban // self.PAS_BARREAU) % len(self.bases)]
        k = self._ardeur(rangee)

        cases = [" "] * (largeur + 1)
        couleurs = [GRIS] * (largeur + 1)
        a, b = sorted((int(round(gauche)), int(round(droite))))

        if b - a <= 1:
            # Les brins se croisent : une seule marque, sinon on écrirait
            # deux caractères dans la même case.
            cases[a] = "X"
            couleurs[a] = self._teinte(BLEU_VIF, ROUGE, k)
            return (self._fusionner(cases, couleurs) + [("   ", GRIS)]
                    + self._marge(rangee, k))

        if barreau:
            # La paire : ses deux lettres, et le lien qui les tient. Les
            # points se touchent : espacés d'une case sur deux, la
            # liaison se lisait comme une suite de trous.
            for x in range(a + 1, b):
                cases[x] = "·"
                couleurs[x] = self._teinte(BLEU_SOMBRE, ROUGE_SOMBRE, k)
            cases[a], cases[b] = base, PAIRES[base]
            couleurs[a] = self._teinte(BLEU_VIF if devant else BLEU, ROUGE, k)
            couleurs[b] = self._teinte(BLEU if devant else BLEU_VIF, ROUGE, k)
        else:
            # Entre deux paires, on ne voit que les brins : un trait dont
            # l'inclinaison suit la courbe.
            trait = self._trait(pente)
            cases[a] = trait if gauche < droite else self._trait(-pente)
            cases[b] = self._trait(-pente) if gauche < droite else trait
            couleurs[a] = self._teinte(BLEU if devant else BLEU_SOMBRE, ROUGE, k)
            couleurs[b] = self._teinte(BLEU_SOMBRE if devant else BLEU, ROUGE, k)

        return (self._fusionner(cases, couleurs) + [("   ", GRIS)]
                + self._marge(rangee, k))

    @staticmethod
    def _trait(pente: float) -> str:
        """Le caractère qui suit la pente du brin à cet endroit."""
        if pente > 0.45:
            return "\\"
        if pente < -0.45:
            return "/"
        return "|"

    @staticmethod
    def _teinte(froide: str, chaude: str, k: float) -> str:
        """Le mélange des deux couleurs, k valant 0 pour la première."""
        if k <= 0.0:
            return froide
        if k >= 1.0:
            return chaude
        a, b = QColor(froide), QColor(chaude)
        return QColor(
            round(a.red() + (b.red() - a.red()) * k),
            round(a.green() + (b.green() - a.green()) * k),
            round(a.blue() + (b.blue() - a.blue()) * k)).name()

    def _marge(self, rangee: int, k: float) -> list[tuple]:
        """Ce que la machine écrit à droite de l'hélice."""
        if k > 0.0:
            debut, _hauteur = self.alerte
            # La légende est accrochée au fragment : elle monte avec lui.
            rang = rangee + self.glissement() - debut
            vif = self._teinte(BLEU_SOMBRE, ROUGE, k)
            pale = self._teinte(BLEU_SOMBRE, ROUGE_SOMBRE, k)
            # Le texte n'apparaît qu'une fois le rouge installé : des
            # mots qui s'allument à moitié se lisent mal.
            if k < 0.45:
                return [("◄──", vif)] if rang == 0 else []
            if rang == 0:
                return [("◄── FRAGMENT CONTAMINÉ", vif)]
            if rang == 1:
                position = 12_000 + debut * 317
                return [(f"    paire {position:,}".replace(",", " "), pale)]
            if rang == 2:
                return [("    mise en quarantaine", pale)]
            return [("│", pale)]
        if rangee % 4 == 0:
            indice = (self.depart + rangee) * 37 % 9000 + 1000
            return [(f"  {indice:5d}  ", GRIS),
                    ("".join(self.bases[(self.depart + rangee + n) % len(self.bases)]
                             for n in range(6)), BLEU_SOMBRE)]
        return []

    def _pied(self, colonnes: int) -> list[tuple]:
        points = int(self.temps * 2) % 4
        k = self._intensite()
        if k > 0.45:
            # Le clignotement ne commence qu'une fois l'alerte installée,
            # et s'éteint avec elle.
            fort = ROUGE if int(self.temps * 2) % 2 else ROUGE_SOMBRE
            return [("  ⚠ ", self._teinte(BLEU_SOMBRE, ROUGE, k)),
                    ("CONTAMINATION DÉTECTÉE — SÉQUENCE ISOLÉE" + "." * points,
                     self._teinte(BLEU_SOMBRE, fort, k))]
        return [("  ", GRIS),
                (f"lecture en cours{'.' * points}".ljust(30),
                 self._teinte(BLEU_SOMBRE, ROUGE_SOMBRE, k))]

    @staticmethod
    def _fusionner(cases, couleurs) -> list[tuple]:
        """Regroupe les caractères voisins de même couleur.

        Un appel de dessin par caractère ferait trente mille appels par
        seconde ; par tronçon de même couleur, il en reste une poignée.
        """
        morceaux, debut = [], 0
        for index in range(1, len(cases) + 1):
            if index == len(cases) or couleurs[index] != couleurs[debut]:
                morceaux.append(("".join(cases[debut:index]), couleurs[debut]))
                debut = index
        return morceaux
