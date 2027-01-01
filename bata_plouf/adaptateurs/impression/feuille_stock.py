"""L'état du stock, sur une feuille à emporter.

Le même esprit que la feuille de chantier : noir et blanc, colonnes
serrées, rien qui ne serve au dépôt. On choisit avant d'imprimer ce qu'on
veut voir — les lignes comme les colonnes — parce qu'une liste de trente
articles dont on n'en cherche que six ne se lit pas.

Chaque section a son propre tableau, séparé du suivant par un blanc : on
lit une étagère d'un coup d'œil sans la confondre avec la voisine, et
l'on peut cocher sous le bon titre.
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


def _sections(lignes) -> list[tuple[str, list]]:
    """Découpe la feuille en rayons : (titre, lignes), dans l'ordre.

    Ce qui précède la première section n'a pas de titre : on ne lui en
    invente pas, le tableau commence simplement sans.
    """
    blocs: list[tuple[str, list]] = []
    courant: tuple[str, list] | None = None
    for ligne in lignes:
        if getattr(ligne, "est_section", False):
            courant = (ligne.designation or "", [])
            blocs.append(courant)
            continue
        if courant is None:
            courant = ("", [])
            blocs.append(courant)
        courant[1].append(ligne)
    return [bloc for bloc in blocs if bloc[1] or bloc[0]]


def _rang(depot, ligne, retenues) -> str:
    if getattr(ligne, "est_texte", False):
        # Une note traverse le tableau : lui donner une case par colonne
        # ferait une ligne d'article vide, avec une quantité manquante à
        # côté d'un texte qui n'en attend pas.
        return (f"<tr><td colspan='{len(retenues)}' "
                f"style='border-bottom:{FILET}; padding:4px;'>"
                f"<i>{echapper(ligne.designation or '')}</i></td></tr>")
    return "<tr>" + "".join(
        f"<td align='{_alignement(cle)}' "
        f"style='border-bottom:{FILET}; padding:4px;'>"
        f"{_valeur(depot, ligne, cle)}</td>"
        for cle, _, _, _ in retenues) + "</tr>"


def _tableau(depot, lignes, retenues) -> str:
    entetes = "".join(
        f"<th align='{_alignement(cle)}'{_largeur(cle)} "
        f"style='border-bottom:{FILET}; padding:3px 4px;'>{titre}</th>"
        for cle, titre, _, _ in retenues)
    rangs = "".join(_rang(depot, ligne, retenues) for ligne in lignes)
    return (f"<table width='100%' cellspacing='0' cellpadding='0' "
            f"style='font-size:10pt;'>"
            f"<thead><tr>{entetes}</tr></thead>{rangs}</table>")


def html_stock(depot, lignes, colonnes) -> str:
    """La feuille : l'en-tête, puis un tableau par section."""
    retenues = [c for c in COLONNES_STOCK if c[0] in colonnes] or COLONNES_STOCK[:1]
    societe = depot.societe
    comptees = [l for l in lignes if getattr(l, "est_article", True)]

    blocs = []
    for titre_section, contenu in _sections(lignes):
        # Un blanc avant chaque titre, et non après : c'est ce qui
        # rattache le titre au tableau qu'il annonce plutôt qu'à celui
        # d'au-dessus, quand la feuille se lit vite.
        if titre_section:
            blocs.append(
                f"<div style='font-size:11pt; font-weight:bold; "
                f"margin-top:16px; margin-bottom:3px;'>"
                f"{echapper(titre_section.upper())}</div>")
        elif blocs:
            blocs.append("<div style='margin-top:16px;'></div>")
        if contenu:
            blocs.append(_tableau(depot, contenu, retenues))
        else:
            blocs.append("<div style='font-size:9pt;'><i>Rien dans cette "
                         "section.</i></div>")
    if not blocs:
        blocs.append("<div style='padding:8px;'><i>Aucune ligne retenue.</i></div>")

    return (
        "<html><body>"
        f"<div style='font-size:8pt;'>{echapper(societe.nom)}</div>"
        f"<div style='font-size:15pt; font-weight:bold;'>État du stock</div>"
        f"<div style='font-size:9pt; margin-top:4px;'>"
        f"{len(comptees)} ligne(s) · imprimé le "
        f"{date_fr(date.today().isoformat())}</div>"
        + "".join(blocs) +
        "</body></html>"
    )
