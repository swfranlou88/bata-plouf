"""L'adresse du client, posée sur une enveloppe.

Rien à mettre en page : deux blocs de texte à des endroits convenus. On
peint donc à la main, en millimètres depuis le coin de l'enveloppe, plutôt
que de confier à un document le soin de placer six lignes.

Le format par défaut est le DL — 220 × 110 mm, l'enveloppe longue ordinaire.
L'aperçu permet d'en changer avant d'imprimer : la mise en place suit la
page, quelle qu'elle soit.

Les conventions postales tiennent en peu de chose : l'expéditeur en haut à
gauche, le destinataire dans le quart inférieur droit, la dernière ligne en
capitales — c'est elle que les machines de tri lisent.
"""

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QFont, QPageLayout, QPageSize

# Depuis le coin haut gauche de l'enveloppe, en millimètres.
EXPEDITEUR = (14.0, 12.0)
# Le bloc du destinataire : à droite, sous le milieu. La fenêtre d'une
# enveloppe à fenêtre tombe à peu près là.
DESTINATAIRE = (100.0, 48.0)
TAILLE_EXPEDITEUR = 8.5
TAILLE_DESTINATAIRE = 12.0
INTERLIGNE = 1.35


def lignes_destinataire(client) -> list[str]:
    """Le bloc d'adresse, dans l'ordre où La Poste le lit.

    La société d'abord quand il y en a une, puis la personne, puis la rue,
    puis le code postal et la ville en capitales.
    """
    lignes = []
    societe = (client.societe or "").strip()
    personne = " ".join(p for p in [client.civilite, client.prenom,
                                    client.nom] if p).strip()
    if societe:
        lignes.append(societe)
    if personne and personne != societe:
        lignes.append(personne)
    if not lignes:
        lignes.append(client.libelle)
    lignes += [l.strip() for l in (client.adresse or "").splitlines()
               if l.strip()]
    ville = f"{client.cp} {client.ville}".strip()
    if ville:
        lignes.append(ville.upper())
    return lignes


def lignes_expediteur(societe) -> list[str]:
    lignes = [societe.nom] if societe.nom else []
    lignes += [l.strip() for l in (societe.adresse or "").splitlines()
               if l.strip()]
    ville = f"{societe.cp} {societe.ville}".strip()
    if ville:
        lignes.append(ville)
    return [l for l in lignes if l]


class RenduEnveloppe:
    """Peint l'adresse sur l'enveloppe, pour l'aperçu comme pour le PDF."""

    def __init__(self, depot, client):
        self.depot = depot
        self.client = client

    def preparer(self, imprimante) -> None:
        imprimante.setPageSize(QPageSize(QPageSize.PageSizeId.DLE))
        imprimante.setPageOrientation(QPageLayout.Orientation.Landscape)
        imprimante.setPageMargins(QMarginsF(0, 0, 0, 0),
                                  QPageLayout.Unit.Millimeter)
        # Page entière : l'origine du peintre est alors le coin de
        # l'enveloppe, et les millimètres qu'on pose sont les vrais.
        imprimante.setFullPage(True)

    def peindre(self, imprimante) -> None:
        from PySide6.QtGui import QPainter

        dpi = imprimante.resolution()
        par_mm = dpi / 25.4
        peintre = QPainter(imprimante)
        peintre.setPen(peintre.pen())

        def bloc(lignes, depart, taille_pt) -> None:
            police = QFont("Helvetica")
            police.setPointSizeF(taille_pt)
            peintre.setFont(police)
            hauteur = peintre.fontMetrics().height() * INTERLIGNE
            x = depart[0] * par_mm
            y = depart[1] * par_mm + peintre.fontMetrics().ascent()
            for ligne in lignes:
                peintre.drawText(int(x), int(y), ligne)
                y += hauteur

        bloc(lignes_expediteur(self.depot.societe), EXPEDITEUR,
             TAILLE_EXPEDITEUR)
        bloc(lignes_destinataire(self.client), DESTINATAIRE,
             TAILLE_DESTINATAIRE)
        peintre.end()
