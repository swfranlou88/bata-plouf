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
    AVANT_ALERTE = (6.0, 11.0)
    DUREE_ALERTE = 4.5

    def __init__(self, parent=None):
        super().__init__(parent)
        self.bases = [random.choice(BASES) for _ in range(400)]
        self.depart = 0
        self.alerte_a = random.uniform(*self.AVANT_ALERTE)
        self.alerte = None
        self.echantillon = (f"{random.choice('ABCDEFGH')}-"
                            f"{random.randint(100, 999)}")

    # --- l'état -----------------------------------------------------------

    def avancer(self) -> None:
        # La séquence défile sous la tête de lecture, deux bases par
        # seconde : sans cela l'hélice tournerait sur place.
        self.depart = int(self.temps * 2)
        if self.alerte is None and self.temps >= self.alerte_a:
            # Le fragment fautif est choisi dans ce qui est à l'écran.
            self.alerte = (random.randint(3, 9), random.randint(3, 5))
        elif self.alerte is not None and \
                self.temps >= self.alerte_a + self.DUREE_ALERTE:
            self.alerte = None
            self.alerte_a = self.temps + random.uniform(*self.AVANT_ALERTE)

    def _contaminee(self, rangee: int) -> bool:
        if self.alerte is None:
            return False
        debut, hauteur = self.alerte
        return debut <= rangee < debut + hauteur

    # --- l'image ----------------------------------------------------------

    def lignes(self, colonnes: int, rangees: int) -> list[list[tuple]]:
        image = [self._entete(colonnes)]
        hauteur_helice = max(6, rangees - 5)
        largeur_helice = min(40, max(14, colonnes - 40))
        # L'hélice respire un peu au lieu de se coller au bord gauche.
        marge = " " * max(2, (colonnes - largeur_helice - 34) // 3)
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
        etat = ("ANOMALIE" if self.alerte else "LECTURE")
        ligne = [(titre.ljust(max(0, colonnes - 36)), BLEU)]
        ligne.append((f"[{jauge}] ", BLEU_SOMBRE))
        ligne.append((f"{lu:3d}%  ", BLANC))
        ligne.append((etat, ROUGE if self.alerte else BLEU_VIF))
        return ligne

    def _rangee(self, rangee: int, largeur: int) -> list[tuple]:
        """Une tranche de l'hélice : deux brins, et la paire entre eux."""
        phase = rangee * 0.46 - self.temps * 2.1
        milieu = largeur / 2.0
        gauche = milieu + milieu * 0.92 * sin(phase)
        droite = milieu + milieu * 0.92 * sin(phase + pi)
        devant = cos(phase) >= 0  # quel brin passe devant l'autre

        base = self.bases[(self.depart + rangee) % len(self.bases)]
        rouge = self._contaminee(rangee)

        cases = [" "] * (largeur + 1)
        couleurs = [GRIS] * (largeur + 1)

        # Les barreaux : les deux bases, et le lien entre elles.
        a, b = sorted((int(round(gauche)), int(round(droite))))
        for x in range(a + 1, b):
            cases[x] = "·" if abs(b - a) > largeur * 0.55 else "-"
            couleurs[x] = ROUGE_SOMBRE if rouge else BLEU_SOMBRE
        if b - a > 2:
            cases[a] = base
            cases[b] = PAIRES[base]
            couleurs[a] = ROUGE if rouge else (BLEU_VIF if devant else BLEU)
            couleurs[b] = ROUGE if rouge else (BLEU if devant else BLEU_VIF)
        else:
            # Les brins se croisent : inutile d'écrire deux lettres l'une
            # sur l'autre, un signe suffit à dire le croisement — et rien
            # autour, sinon le barreau dépasse du croisement.
            for x in range(a, b + 1):
                cases[x] = " "
            cases[a] = "×"
            couleurs[a] = ROUGE if rouge else BLEU_VIF

        rangs = self._fusionner(cases, couleurs)
        rangs.append(("   ", GRIS))
        rangs.extend(self._marge(rangee, rouge))
        return rangs

    def _marge(self, rangee: int, rouge: bool) -> list[tuple]:
        """Ce que la machine écrit à droite de l'hélice."""
        if rouge:
            debut, hauteur = self.alerte
            if rangee == debut:
                return [("◄── FRAGMENT CONTAMINÉ", ROUGE)]
            if rangee == debut + 1:
                position = 12_000 + debut * 317 + int(self.temps) % 7
                return [(f"    paire {position:,}".replace(",", " "), ROUGE_SOMBRE)]
            if rangee == debut + 2:
                return [("    mise en quarantaine", ROUGE_SOMBRE)]
            return [("│", ROUGE_SOMBRE)]
        if rangee % 4 == 0:
            indice = (self.depart + rangee) * 37 % 9000 + 1000
            return [(f"  {indice:5d}  ", GRIS),
                    ("".join(self.bases[(self.depart + rangee + n) % len(self.bases)]
                             for n in range(6)), BLEU_SOMBRE)]
        return []

    def _pied(self, colonnes: int) -> list[tuple]:
        points = int(self.temps * 2) % 4
        if self.alerte:
            return [("  ⚠ ", ROUGE),
                    ("CONTAMINATION DÉTECTÉE — SÉQUENCE ISOLÉE" + "." * points,
                     ROUGE if int(self.temps * 2) % 2 else ROUGE_SOMBRE)]
        return [("  ", GRIS),
                (f"lecture en cours{'.' * points}".ljust(30), BLEU_SOMBRE)]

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
