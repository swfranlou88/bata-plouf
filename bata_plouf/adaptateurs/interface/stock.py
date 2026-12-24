"""L'écran du stock : ce qu'on a en magasin, et rien de plus.

Pas d'entrées, pas de sorties, pas d'historique : un pense-bête. On prend
le nom dans la bibliothèque pour n'avoir pas à le retaper, on écrit la
quantité à côté, et on corrige quand ça change. La feuille s'imprime pour
aller au dépôt, en ne gardant que les lignes et les colonnes voulues.
"""

from PySide6.QtCore import QMarginsF, Qt
from PySide6.QtGui import QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrintPreviewDialog, QPrinter
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QStyledItemDelegate,
    QVBoxLayout, QWidget,
)

from ...domaine import LigneStock, UNITES, nombre
from ..impression import COLONNES_STOCK, html_stock
from .commun import (
    CENTRE, Colonne, DROITE, annoncer, barre, bouton, cle_texte, discret,
    liste_deroulante, titre,
)
from .devis import DelegueChoix, DelegueNombre, DialogueChoixArticle
from .vues import VueListe


class DelegueCategorie(QStyledItemDelegate):
    """Une liste déroulante qui accepte aussi ce qu'on tape.

    Les rayons s'inventent au fil du dépôt : on propose ceux qui servent
    déjà — pour écrire « Vis » de la même façon partout — sans interdire le
    suivant.
    """

    def __init__(self, parent, categories):
        super().__init__(parent)
        self.categories = categories

    def createEditor(self, parent, option, index):
        boite = QComboBox(parent)
        boite.setEditable(True)
        boite.addItem("")
        for categorie in self.categories():
            boite.addItem(categorie)
        return boite

    def setEditorData(self, editeur, index):
        editeur.setCurrentText(index.data(Qt.ItemDataRole.EditRole) or "")

    def setModelData(self, editeur, modele, index):
        modele.setData(index, editeur.currentText().strip(),
                       Qt.ItemDataRole.EditRole)


class VueStock(VueListe):
    """La liste du magasin : un nom, une quantité, une unité."""

    nom = "Stock"
    mot_element = "ligne"
    libelle_nouveau = "Bibliothèque…"
    libelle_modifier = "Modifier la quantité"
    indication_recherche = "Nom de l'article…"
    # La recherche ne mord que sur le nom : c'est la seule colonne en texte.
    colonnes_cherchees = (0,)

    def __init__(self, depot, parent=None):
        self.categorie = liste_deroulante(
            ["Toutes les catégories"] + depot.categories_stock())
        super().__init__(depot, parent)
        self.categorie.currentIndexChanged.connect(self.rafraichir)
        # Le filtre des rayons mange la place : sans cette largeur, le champ
        # de recherche se réduit à trois lettres.
        self.recherche.setMinimumWidth(210)
        # La quantité et l'unité se tapent dans le tableau : corriger « 3 »
        # en « 2 » ne vaut pas l'ouverture d'une fiche.
        self.tableau.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.tableau.setItemDelegateForColumn(
            1, DelegueNombre(self, decimales=2, maximum=999_999))
        self.tableau.setItemDelegateForColumn(2, DelegueChoix(UNITES, self))
        self.tableau.setItemDelegateForColumn(
            3, DelegueCategorie(self, self.depot.categories_stock))

    # --- la liste ---------------------------------------------------------

    def colonnes(self):
        return [
            Colonne("Article", lambda l: l.designation or "(sans nom)",
                    gras=True, poser=self._poser_nom),
            Colonne("Quantité", lambda l: nombre(l.quantite, 2), largeur=130,
                    alignement=DROITE, cle=lambda l: l.quantite,
                    poser=self._poser_quantite, brut=lambda l: l.quantite),
            Colonne("Unité", lambda l: l.unite, largeur=120,
                    alignement=CENTRE, poser=self._poser_unite,
                    brut=lambda l: l.unite),
            Colonne("Catégorie", lambda l: l.categorie or "—", largeur=190,
                    poser=self._poser_categorie,
                    brut=lambda l: l.categorie),
        ]

    def charger(self):
        categorie = self.categorie.currentText()
        return self.depot.stock(
            self.recherche.text().strip(),
            categorie="" if categorie.startswith("Toutes") else categorie,
            supprimes=self.archives)

    def filtres(self):
        return [self.categorie]

    def rafraichir(self) -> None:
        # Un rayon inventé à l'instant doit pouvoir servir de filtre tout de
        # suite : la liste déroulante se refait à chaque passage.
        connues = self.depot.categories_stock()
        choisie = self.categorie.currentText()
        if [self.categorie.itemText(i)
                for i in range(1, self.categorie.count())] != connues:
            self.categorie.blockSignals(True)
            self.categorie.clear()
            self.categorie.addItems(["Toutes les catégories"] + connues)
            self.categorie.setCurrentIndex(
                max(0, self.categorie.findText(choisie)))
            self.categorie.blockSignals(False)
        super().rafraichir()

    def libelle(self, ligne):
        return ligne.designation or "(sans nom)"

    def actions(self):
        return [bouton("+ Ligne libre", self.ligne_libre),
                bouton("Imprimer…", self.imprimer)]

    # --- ce qui se tape dans le tableau -----------------------------------

    def _poser_nom(self, ligne, valeur) -> None:
        ligne.designation = str(valeur).strip()
        # Un nom tapé à la main ne vient plus d'une fiche : le lien tomberait
        # faux, et l'impression irait chercher le fournisseur d'un autre.
        ligne.article_id = ""
        self.depot.enregistrer_ligne_stock(ligne)

    def _poser_quantite(self, ligne, valeur) -> None:
        ligne.quantite = float(valeur)
        self.depot.enregistrer_ligne_stock(ligne)

    def _poser_unite(self, ligne, valeur) -> None:
        ligne.unite = str(valeur)
        self.depot.enregistrer_ligne_stock(ligne)

    def _poser_categorie(self, ligne, valeur) -> None:
        ligne.categorie = self._rayon_connu(str(valeur).strip())
        self.depot.enregistrer_ligne_stock(ligne)
        # Le rayon décide de la place de la ligne : on la laisse rejoindre
        # les siennes plutôt que de la garder où elle était.
        self._signaler()

    def _rayon_connu(self, rayon: str) -> str:
        """Reprend l'orthographe déjà employée pour ce rayon, s'il existe.

        « vis » tapé un jour et « Vis » le lendemain feraient deux étagères
        pour la même boîte : on adopte celle qui existe plutôt que d'en
        ouvrir une seconde.
        """
        for connu in self.depot.categories_stock():
            if cle_texte(connu) == cle_texte(rayon):
                return connu
        return rayon

    # --- ajouter, modifier, supprimer -------------------------------------

    def nouveau(self) -> None:
        """Prendre dans la bibliothèque : le nom et l'unité suivent."""
        # Rendre la main au tableau ferme l'éditeur resté ouvert sur une
        # case : rafraîchir la liste sous lui le laisserait en l'air.
        self.tableau.setFocus()
        dialogue = DialogueChoixArticle(self, self.depot, "Articles")
        if dialogue.exec() != QDialog.DialogCode.Accepted:
            return
        deja_la = {l.article_id: l for l in self.depot.stock() if l.article_id}
        ajoutees, connues, derniere = 0, 0, None
        for article in dialogue.articles():
            if article.id in deja_la:
                # Deux lignes pour le même article, ce sont deux comptes à
                # tenir : on garde celle qui existe.
                connues += 1
                derniere = deja_la[article.id]
                continue
            derniere = self.depot.enregistrer_ligne_stock(LigneStock(
                article_id=article.id, designation=article.designation,
                unite=article.unite))
            ajoutees += 1
        if derniere is None:
            return
        self._signaler()
        self._editer(derniere, colonne=1)
        if ajoutees and connues:
            annoncer(self, f"{ajoutees} ligne(s) ajoutée(s), {connues} déjà "
                           "au stock")
        elif ajoutees:
            annoncer(self, f"{ajoutees} ligne(s) ajoutée(s) au stock")
        else:
            annoncer(self, "Déjà au stock")

    def ligne_libre(self) -> None:
        """Une ligne pour ce qui n'est pas en bibliothèque."""
        self.tableau.setFocus()
        ligne = self.depot.enregistrer_ligne_stock(LigneStock())
        self._signaler()
        self._editer(ligne, colonne=0)

    def modifier(self) -> None:
        ligne = self.selection()
        if ligne is not None:
            self._editer(ligne, colonne=1)

    def _editer(self, ligne, colonne: int) -> None:
        """Pose le curseur dans la case et ouvre l'éditeur."""
        for rang in range(self.modele.rowCount()):
            if self.modele.element(rang) is ligne:
                index = self.modele.index(rang, colonne)
                self.tableau.setCurrentIndex(index)
                self.tableau.scrollTo(index)
                self.tableau.edit(index)
                return

    def archiver(self, ligne, definitif) -> None:
        self.depot.supprimer_ligne_stock(ligne.id, definitif=definitif)

    def desarchiver(self, ligne) -> None:
        self.depot.restaurer_ligne_stock(ligne.id)

    # --- impression -------------------------------------------------------

    def imprimer(self) -> None:
        lignes = self.depot.stock()
        if not lignes:
            annoncer(self, "Le stock est vide : rien à imprimer")
            return
        dialogue = DialogueImpressionStock(self, lignes)
        if dialogue.exec() != QDialog.DialogCode.Accepted:
            return
        retenues = dialogue.lignes_retenues()
        if not retenues:
            annoncer(self, "Aucune ligne retenue : rien à imprimer")
            return

        texte = QTextDocument()
        texte.setDefaultStyleSheet("body, td, th { color: #000000; }")
        texte.setHtml(html_stock(self.depot, retenues,
                                 dialogue.colonnes_retenues()))
        imprimante = QPrinter(QPrinter.PrinterMode.HighResolution)
        imprimante.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        imprimante.setPageMargins(QMarginsF(15, 12, 15, 12),
                                  QPageLayout.Unit.Millimeter)
        apercu = QPrintPreviewDialog(imprimante, self)
        apercu.setWindowTitle("État du stock")
        apercu.resize(900, 1000)
        apercu.paintRequested.connect(texte.print_)
        apercu.exec()


class DialogueImpressionStock(QDialog):
    """Ce qu'on emporte sur la feuille : quelles lignes, quelles colonnes.

    Le dépôt ne se visite pas en entier à chaque fois. On coche les lignes
    utiles — la recherche aide à les retrouver quand il y en a trente — et
    on retire les colonnes dont on n'a que faire ce jour-là.
    """

    def __init__(self, parent, lignes):
        super().__init__(parent)
        self.setWindowTitle("Imprimer le stock")
        self.resize(560, 620)

        self.cases_colonnes = {}
        rangee = []
        for cle, _, intitule, par_defaut in COLONNES_STOCK:
            case = QCheckBox(intitule)
            case.setChecked(par_defaut)
            self.cases_colonnes[cle] = case
            rangee.append(case)

        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText("Filtrer les lignes…")
        self.recherche.setClearButtonEnabled(True)
        self.recherche.textChanged.connect(self._filtrer)

        self.liste = QListWidget()
        for ligne in lignes:
            element = QListWidgetItem(
                f"{ligne.designation or '(sans nom)'}"
                f"   —   {nombre(ligne.quantite, 2)} {ligne.unite}")
            element.setFlags(element.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            element.setCheckState(Qt.CheckState.Checked)
            element.setData(Qt.ItemDataRole.UserRole, ligne)
            self.liste.addItem(element)
        self.liste.itemChanged.connect(lambda _: self._compter())

        self.compte = discret("")
        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Ok).setText("Aperçu…")
        boutons.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)

        disposition = QVBoxLayout(self)
        disposition.addWidget(discret("Colonnes à imprimer"))
        disposition.addWidget(barre(*rangee, "-"))
        disposition.addWidget(discret("Lignes à imprimer"))
        disposition.addWidget(barre(
            self.recherche, bouton("Tout cocher", lambda: self._cocher(True)),
            bouton("Tout décocher", lambda: self._cocher(False))))
        disposition.addWidget(self.liste, 1)
        disposition.addWidget(self.compte)
        disposition.addWidget(boutons)
        self._compter()

    # --- filtrer et cocher ------------------------------------------------

    def _elements(self):
        return [self.liste.item(rang) for rang in range(self.liste.count())]

    def _filtrer(self, texte: str) -> None:
        cherche = texte.strip().lower()
        for element in self._elements():
            element.setHidden(bool(cherche)
                              and cherche not in element.text().lower())

    def _cocher(self, coche: bool) -> None:
        """N'agit que sur ce qui est à l'écran : c'est à cela que sert le
        filtre — ne garder que les vis, les cocher, puis passer à autre
        chose sans défaire le reste."""
        etat = Qt.CheckState.Checked if coche else Qt.CheckState.Unchecked
        for element in self._elements():
            if not element.isHidden():
                element.setCheckState(etat)

    def _compter(self) -> None:
        retenues = len(self.lignes_retenues())
        self.compte.setText(f"{retenues} ligne(s) sur {self.liste.count()} "
                            "seront imprimées")

    # --- ce qu'on en retient ----------------------------------------------

    def lignes_retenues(self) -> list:
        return [element.data(Qt.ItemDataRole.UserRole)
                for element in self._elements()
                if element.checkState() == Qt.CheckState.Checked]

    def colonnes_retenues(self) -> list[str]:
        return [cle for cle, case in self.cases_colonnes.items()
                if case.isChecked()]
