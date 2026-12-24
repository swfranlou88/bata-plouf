"""L'état du stock, sur une feuille à emporter.

Le même esprit que la feuille de chantier : noir et blanc, colonnes
serrées, rien qui ne serve au dépôt. On choisit avant d'imprimer ce qu'on
veut voir — les lignes comme les colonnes — parce qu'une liste de trente
articles dont on n'en cherche que six ne se lit pas.

Les lignes arrivent rangées par rayon : la feuille porte un titre à chaque
changement, et se parcourt comme on traverse le dépôt.
"""

from datetime import date

from ...domaine import date_fr, nombre
from .styles import echapper

FILET = "1px solid #000000"

# Ce qu'une feuille peut porter : la clé, le titre serré de la colonne
# imprimée, son nom en toutes lettres pour la fenêtre, et si elle est
# cochée d'emblée. La case à pointer sert au comptage, stylo en main.
COLONNES_STOCK = [
    ("article", "ARTICLE", "Article", True),
    ("quantite", "QTÉ", "Quantité", True),
    ("unite", "U.", "Unité", True),
    ("fournisseur", "FOURNISSEUR", "Fournisseur", False),
    ("case", "✓", "Case à cocher", False),
]


def _valeur(depot, ligne, cle: str) -> str:
    if cle == "article":
        return echapper(ligne.designation or "(sans nom)")
    if cle == "quantite":
        return f"<b>{nombre(ligne.quantite, 2)}</b>"
    if cle == "unite":
        return echapper(ligne.unite)
    if cle == "fournisseur":
        fiche = depot.article(ligne.article_id) if ligne.article_id else None
        return echapper(getattr(fiche, "fournisseur", "") or "")
    return "☐"


def _largeur(cle: str) -> str:
    return {"quantite": " width='12%'", "unite": " width='8%'",
            "fournisseur": " width='24%'", "case": " width='6%'"}.get(cle, "")


def _alignement(cle: str) -> str:
    return {"quantite": "right", "unite": "center", "case": "center"}.get(
        cle, "left")


def html_stock(depot, lignes, colonnes) -> str:
    """La feuille : l'en-tête, puis une ligne par article retenu."""
    retenues = [c for c in COLONNES_STOCK if c[0] in colonnes] or COLONNES_STOCK[:1]
    societe = depot.societe

    entetes = "".join(
        f"<th align='{_alignement(cle)}'{_largeur(cle)} "
        f"style='border-bottom:{FILET}; padding:3px 4px;'>{titre}</th>"
        for cle, titre, _, _ in retenues)

    rangs = []
    rayon_courant = None
    for ligne in lignes:
        rayon = (ligne.categorie or "").strip()
        if rayon != rayon_courant:
            # Un titre de rayon à chaque changement : la feuille se suit
            # étagère par étagère, comme on traverse le dépôt.
            rayon_courant = rayon
            rangs.append(
                f"<tr><td colspan='{len(retenues)}' "
                f"style='padding:9px 4px 3px 4px; font-weight:bold; "
                f"border-bottom:{FILET};'>"
                f"{echapper(rayon.upper() or 'SANS CATÉGORIE')}</td></tr>")
        cellules = "".join(
            f"<td align='{_alignement(cle)}' "
            f"style='border-bottom:{FILET}; padding:4px;'>"
            f"{_valeur(depot, ligne, cle)}</td>"
            for cle, _, _, _ in retenues)
        rangs.append(f"<tr>{cellules}</tr>")
    if not rangs:
        rangs.append(f"<tr><td colspan='{len(retenues)}' style='padding:8px;'>"
                     f"<i>Aucune ligne retenue.</i></td></tr>")

    return (
        "<html><body>"
        f"<div style='font-size:8pt;'>{echapper(societe.nom)}</div>"
        f"<div style='font-size:15pt; font-weight:bold;'>État du stock</div>"
        f"<div style='font-size:9pt; margin-top:4px;'>"
        f"{len(lignes)} ligne(s) · imprimé le "
        f"{date_fr(date.today().isoformat())}</div>"
        f"<table width='100%' cellspacing='0' cellpadding='0' "
        f"style='font-size:10pt; margin-top:10px;'>"
        f"<thead><tr>{entetes}</tr></thead>"
        + "".join(rangs) +
        "</table></body></html>"
    )
