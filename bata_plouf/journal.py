"""Ce que chaque version apporte, dit à celui qui s'en sert.

L'accueil le montre en premier, avant les chiffres : une nouveauté qu'on
ne découvre que par hasard, c'est une nouveauté qui n'existe pas. Le
texte est en français, comme le reste du logiciel, et parle de ce que
l'on voit à l'écran, jamais du code qui le produit.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Version:
    """Une version, et ce qu'elle change pour celui qui l'ouvre."""

    etiquette: str
    nouveautes: tuple[str, ...] = ()
    # Vide tant que la version n'est pas publiée.
    date: str = ""

    @property
    def quand(self) -> str:
        return self.date or "en préparation"


# La plus récente en tête. Le journal commence à la version 4 : ce qui
# précède est déjà installé depuis longtemps, et le relire n'apprendrait
# rien à personne.
JOURNAL: tuple[Version, ...] = (
    Version(
        etiquette="0.4.2",
        date="1er janvier 2027",
        nouveautes=(
            "Les devis et les factures reprennent les marges de "
            "l'ancien logiciel : le cadre du tableau fait de nouveau "
            "186 millimètres de large, et l'en-tête remonte vers le "
            "haut de la feuille. Posées côte à côte, les deux factures "
            "se ressemblent enfin.",
        ),
    ),
    Version(
        etiquette="0.4.1",
        date="1er janvier 2027",
        nouveautes=(
            "L'accueil s'ouvre sur les nouveautés au démarrage, comme "
            "avant. Mais quand on y revient depuis un autre écran, c'est "
            "un écran de veille qui s'affiche, tiré au sort — les "
            "nouveautés et les chiffres restent à un clic.",
            "Premier écran de veille : une double hélice d'ADN, la "
            "séquence qui monte, et de loin en loin un fragment qui vire "
            "au rouge. Il n'y a rien à y comprendre, c'est un décor. La "
            "barre de chiffres du bas de la fenêtre s'efface avec lui.",
            "Le bouton « Imprimer » est turquoise, partout dans le "
            "logiciel : sur une barre de six boutons, on le trouve sans "
            "lire. L'aperçu avant impression, lui, reste ordinaire.",
            "Sur le devis et la facture, les intitulés de colonnes — "
            "LIBELLE, QTE, P.U., TOTAL — se détachent sur un jaune pâle, "
            "et le nom de l'entreprise s'imprime en bordeaux.",
            "L'adresse du chantier passe à la ligne devant le code "
            "postal, comme sur une enveloppe, au lieu de s'étirer sur "
            "une seule ligne.",
            "Le stock accepte des lignes de simple texte : « reste deux "
            "palettes dehors », « commander chez Point P ». Ni quantité ni "
            "unité, juste une note posée entre deux articles, qui se lit "
            "aussi sur la feuille imprimée.",
            "Un nom se corrige à nouveau d'un double-clic : le nom d'une "
            "section, celui d'une ligne libre, le texte d'une note. Le "
            "glisser-déposer mangeait le double-clic, et l'on ne pouvait "
            "plus réécrire ce qu'on avait tapé une première fois.",
            "Le bouton « Modifier » du stock annonce ce qu'il ouvre : la "
            "quantité d'un article, le nom d'une section, le texte d'une "
            "note.",
        ),
    ),
    Version(
        etiquette="0.4.0",
        date="28 décembre 2026",
        nouveautes=(
            "Le stock se range en sections écrites à la main : on ouvre "
            "« PVC », on y pose ses lignes, et la suivante se range au "
            "bout de la section plutôt qu'en tête de liste.",
            "Les lignes du stock se déplacent à la souris, d'une place à "
            "l'autre ou d'une section à l'autre ; une section emporte "
            "avec elle tout ce qu'elle tient.",
            "La feuille du stock imprime un tableau par section, séparés "
            "par un blanc, chacun sous son titre.",
            "Les tableaux du devis, de la facture et du stock montrent "
            "quinze lignes quelle que soit la fenêtre — et toutes leurs "
            "lignes s'il y en a cinquante. C'est la page qui défile ; les "
            "boutons du bas, eux, restent sous la main.",
            "L'accueil s'ouvre sur les nouveautés. Les chiffres, les "
            "catégories et les raccourcis sont passés sur l'onglet "
            "« Tableau de bord », à côté.",
            "La fenêtre d'aperçu avant impression s'ouvre assez large pour "
            "montrer toute sa barre d'outils. Le bouton « Imprimer » est le "
            "dernier de la barre : c'était le seul que le chevron cachait.",
            "Le récapitulatif du devis à l'écran s'en tient au total hors "
            "taxes, à la TVA et au total TTC : l'acompte et le solde, deux "
            "montants de plus sous le total, se lisaient de travers. Le "
            "devis imprimé les garde.",
            "L'en-tête du devis et de la facture respire : les métiers ne "
            "touchent plus le trait, ni l'adresse qui le suit. Le courriel "
            "de l'entreprise s'y imprime dès qu'il est renseigné dans les "
            "Paramètres.",
            "Les chiffres de l'en-tête se posent enfin sur la même ligne : "
            "l'ancienne police faisait monter les 6 et descendre les 9, et "
            "un numéro de téléphone y dansait.",
            "L'enveloppe d'un client porte le téléphone de l'entreprise "
            "sous son adresse.",
            "L'aperçu avant impression d'une enveloppe ne reste plus "
            "blanc : il montre l'adresse telle qu'elle sera écrite.",
            "Sur le devis imprimé, le cadre du tableau ne se coupe plus à "
            "la ligne des mentions, et la phrase y revient à la ligne "
            "d'elle-même, quelle que soit sa longueur.",
        ),
    ),
)
