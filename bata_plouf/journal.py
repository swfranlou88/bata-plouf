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
        etiquette="0.4.0",
        nouveautes=(
            "L'accueil s'ouvre sur les nouveautés. Les chiffres, les "
            "catégories et les raccourcis sont passés sur l'onglet "
            "« Tableau de bord », à côté.",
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
