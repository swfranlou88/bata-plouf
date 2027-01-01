"""L'écran du stock : ce qu'on a en magasin, et rien de plus.

Pas d'entrées, pas de sorties, pas d'historique : un pense-bête. On prend
le nom dans la bibliothèque pour n'avoir pas à le retaper, on écrit la
quantité à côté, et on corrige quand ça change.

La feuille se range en sections — « PVC », « Vis » — écrites à la main,
dans l'ordre des étagères. Rien ne se trie tout seul : les lignes se
déplacent à la souris, et c'est cet ordre-là qui s'imprime.
"""

from PySide6.QtCore import QMarginsF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrintPreviewDialog, QPrinter
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QLineEdit,
    QListWidget, QListWidgetItem, QTableView, QVBoxLayout,
)

from ...domaine import LigneStock, UNITES, nombre
from ..impression import COLONNES_STOCK, html_stock
from .commun import (
    CENTRE, Colonne, DROITE, ModeleListe, annoncer, barre, bouton,
    dimensionner_apercu, discret, montrer_la_ligne,
)
from .devis import DelegueChoix, DelegueNombre, DialogueChoixArticle
from .vues import VueListe

class ModeleStock(ModeleListe):
    """Le tableau du magasin : des sections, et des lignes qui se déplacent."""

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        ligne = self.element(index.row())
        if ligne is not None and not ligne.est_article:
            if role == Qt.ItemDataRole.FontRole:
                police = QFont()
                # Le rayon s'annonce en gras ; la note, elle, reste du
                # texte ordinaire, car elle ne commande rien.
                police.setBold(ligne.est_section)
                return police
            if role == Qt.ItemDataRole.BackgroundRole:
                return QBrush(QColor(0, 0, 0, 28)) if ligne.est_section else None
            # Ni une section ni une note n'ont de quantité : leurs cases
            # restent vides plutôt que d'afficher le zéro d'une ligne qui
            # n'en est pas une.
            if index.column() != 0 and role in (Qt.ItemDataRole.DisplayRole,
                                                Qt.ItemDataRole.EditRole):
                return None
        return super().data(index, role)

    def flags(self, index):
        if not index.isValid():
            # Déposer sous la dernière ligne, dans le vide du tableau.
            return Qt.ItemFlag.ItemIsDropEnabled
        drapeaux = super().flags(index)
        drapeaux |= (Qt.ItemFlag.ItemIsDragEnabled
                     | Qt.ItemFlag.ItemIsDropEnabled)
        ligne = self.element(index.row())
        if ligne is not None and not ligne.est_article and index.column() != 0:
            drapeaux &= ~Qt.ItemFlag.ItemIsEditable
        return drapeaux

    def supportedDropActions(self):
        return Qt.DropAction.MoveAction


class TableauRangeable(QTableView):
    """Un tableau dont on déplace les lignes à la souris."""

    deplacee = Signal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragDropOverwriteMode(False)
        self.setDropIndicatorShown(True)
        self.setDragEnabled(True)
        self.viewport().setAcceptDrops(True)

    def mouseDoubleClickEvent(self, evenement) -> None:
        """Ouvre la case sous le curseur, sans laisser le glissement gagner.

        La vue sait déplacer ses lignes à la souris, et c'est elle qui
        reçoit le clic d'abord : le second clic d'un double-clic partait
        dans un début de glissement, et l'éditeur ne s'ouvrait jamais. On
        écrivait donc une ligne libre à sa création, puis plus jamais.
        """
        index = self.indexAt(evenement.position().toPoint())
        if index.isValid() and index.flags() & Qt.ItemFlag.ItemIsEditable:
            self.setCurrentIndex(index)
            self.edit(index)
            evenement.accept()
            return
        super().mouseDoubleClickEvent(evenement)

    def dropEvent(self, evenement) -> None:
        """Dit d'où à où, et laisse la vue ranger ses données.

        Qt sait déplacer les lignes d'un modèle, mais à sa façon : il les
        retire pour les réinsérer, et un modèle qui n'est qu'une fenêtre
        sur une liste du dépôt n'y survivrait pas. On se contente donc de
        rapporter le geste.
        """
        depart = self.currentIndex().row()
        index = self.indexAt(evenement.position().toPoint())
        dessous = QAbstractItemView.DropIndicatorPosition.BelowItem
        if index.isValid():
            arrivee = index.row() + (1 if self.dropIndicatorPosition() == dessous
                                     else 0)
        else:
            arrivee = self.model().rowCount()
        evenement.accept()
        if 0 <= depart < self.model().rowCount():
            self.deplacee.emit(depart, arrivee)


class VueStock(VueListe):
    """La liste du magasin : un nom, une quantité, une unité."""

    nom = "Stock"
    mot_element = "ligne"
    libelle_nouveau = "Bibliothèque…"
    # Ce que « Modifier » ouvre dépend de la ligne choisie : la quantité
    # d'un article, le nom d'une section ou d'une note. Le bouton le dit.
    libelle_modifier = "Modifier"
    indication_recherche = "Nom de l'article…"
    # La recherche ne mord que sur le nom : c'est la seule colonne en texte.
    colonnes_cherchees = (0,)
    # Quinze lignes sous les yeux au moins, toutes si elles sont plus
    # nombreuses : on lit un rayon d'un coup, et c'est la page qui défile.
    hauteur_adaptative = True

    def __init__(self, depot, parent=None):
        super().__init__(depot, parent)
        # La quantité et l'unité se tapent dans le tableau : corriger « 3 »
        # en « 2 » ne vaut pas l'ouverture d'une fiche.
        self.tableau.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.tableau.setItemDelegateForColumn(
            1, DelegueNombre(self, decimales=2, maximum=999_999))
        self.tableau.setItemDelegateForColumn(2, DelegueChoix(UNITES, self))
        # Pas de tri par en-tête ici : l'ordre est celui du dépôt, décidé à
        # la main. Un clic qui le remplacerait par un ordre alphabétique
        # ferait perdre le rangement sans pouvoir le rendre.
        entetes = self.tableau.horizontalHeader()
        entetes.setSectionsClickable(False)
        entetes.setSortIndicatorShown(False)
        entetes.setToolTip("")
        self.modele.tri = None
        self.tableau.selectionModel().selectionChanged.connect(
            lambda *_: self._nommer_bouton())
        self._nommer_bouton()

    def fabriquer_modele(self):
        return ModeleStock(self.colonnes())

    def fabriquer_tableau(self) -> QTableView:
        tableau = TableauRangeable()
        tableau.deplacee.connect(self._deplacer)
        return tableau

    # --- la liste ---------------------------------------------------------

    def colonnes(self):
        return [
            Colonne("Article", self._nom_affiche, gras=True,
                    poser=self._poser_nom),
            Colonne("Quantité", lambda l: nombre(l.quantite, 2), largeur=130,
                    alignement=DROITE, poser=self._poser_quantite,
                    brut=lambda l: l.quantite),
            Colonne("Unité", lambda l: l.unite, largeur=120,
                    alignement=CENTRE, poser=self._poser_unite,
                    brut=lambda l: l.unite),
        ]

    @staticmethod
    def _nom_affiche(ligne) -> str:
        if ligne.designation:
            return ligne.designation
        if ligne.est_section:
            return "(section sans nom)"
        return "(texte vide)" if ligne.est_texte else "(sans nom)"

    def charger(self):
        return self.depot.stock(self.recherche.text().strip(),
                                supprimes=self.archives)

    def rafraichir(self) -> None:
        super().rafraichir()
        # On ne déplace que dans la feuille entière : réordonner une liste
        # filtrée reviendrait à ranger les lignes qu'on ne voit pas.
        libre = self._ordre_libre()
        self.tableau.setDragEnabled(libre)
        self.tableau.setToolTip(
            "" if libre else "Videz la recherche pour déplacer les lignes")
        self._nommer_bouton()
        articles = len([l for l in self.modele.elements if l.est_article])
        quoi = "dans la corbeille" if self.archives else "au total"
        self.compteur.setText(f"{articles} ligne(s) {quoi}")

    def _ordre_libre(self) -> bool:
        return not self.recherche.text().strip() and not self.archives

    def libelle(self, ligne):
        if ligne.est_section:
            return f"la section {ligne.designation or '(sans nom)'}"
        if ligne.est_texte:
            return f"le texte « {ligne.designation or '(vide)'} »"
        return ligne.designation or "(sans nom)"

    def actions(self):
        return [bouton("+ Section", self.nouvelle_section),
                bouton("+ Ligne libre", self.ligne_libre),
                bouton("+ Texte libre", self.texte_libre),
                bouton("Imprimer…", self.imprimer, impression=True)]

    # --- ce qui se tape dans le tableau -----------------------------------

    def _poser_nom(self, ligne, valeur) -> None:
        ligne.designation = str(valeur).strip()
        if not ligne.est_section:
            # Un nom tapé à la main ne vient plus d'une fiche : le lien
            # tomberait faux, et l'impression irait chercher le
            # fournisseur d'un autre.
            ligne.article_id = ""
        self.depot.enregistrer_ligne_stock(ligne)

    def _poser_quantite(self, ligne, valeur) -> None:
        ligne.quantite = float(valeur)
        self.depot.enregistrer_ligne_stock(ligne)

    def _poser_unite(self, ligne, valeur) -> None:
        ligne.unite = str(valeur)
        self.depot.enregistrer_ligne_stock(ligne)

    # --- ranger la feuille ------------------------------------------------

    def _deplacer(self, depart: int, arrivee: int) -> None:
        """Déplace une ligne — ou une section avec tout ce qu'elle tient."""
        if not self._ordre_libre():
            return
        lignes = list(self.modele.elements)
        if not 0 <= depart < len(lignes):
            return
        bloc = [depart]
        if lignes[depart].est_section:
            # Une section emporte ses lignes : la laisser partir seule
            # verserait son contenu dans le rayon d'au-dessus.
            suivante = depart + 1
            while suivante < len(lignes) and not lignes[suivante].est_section:
                bloc.append(suivante)
                suivante += 1
        emportees = [lignes[rang] for rang in bloc]
        restantes = [l for rang, l in enumerate(lignes) if rang not in set(bloc)]
        place = max(0, min(arrivee - sum(1 for rang in bloc if rang < arrivee),
                           len(restantes)))
        restantes[place:place] = emportees
        self.depot.ordonner_stock([l.id for l in restantes])
        self._signaler()
        self._poser_curseur(emportees[0])

    def _poser_curseur(self, ligne) -> None:
        for rang in range(self.modele.rowCount()):
            if self.modele.element(rang) is ligne:
                self.tableau.selectRow(rang)
                montrer_la_ligne(self.tableau, self.modele.index(rang, 0))
                return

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
        ajoutees, connues = 0, 0
        apres, derniere = self.selection(), None
        for article in dialogue.articles():
            if article.id in deja_la:
                # Deux lignes pour le même article, ce sont deux comptes à
                # tenir : on garde celle qui existe.
                connues += 1
                derniere = deja_la[article.id]
                continue
            apres = derniere = self.depot.ajouter_ligne_stock(
                LigneStock(article_id=article.id,
                           designation=article.designation,
                           unite=article.unite),
                apres=apres)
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
        ligne = self.depot.ajouter_ligne_stock(LigneStock(),
                                               apres=self.selection())
        self._signaler()
        self._editer(ligne, colonne=0)

    def texte_libre(self) -> None:
        """Une ligne de texte, sans quantité : une note dans la feuille.

        « Reste deux palettes dehors », « voir avec le fournisseur » :
        ce qu'on écrirait dans la marge du cahier, et qui n'a pas de
        quantité à compter.
        """
        self.tableau.setFocus()
        ligne = self.depot.ajouter_ligne_stock(LigneStock(type="texte"),
                                               apres=self.selection())
        self._signaler()
        self._editer(ligne, colonne=0)

    def nouvelle_section(self) -> None:
        """Un rayon de plus, au bout de la feuille.

        À la fin, et non sous la ligne choisie : une section s'ouvre quand
        la précédente est remplie, et ce qu'on y range vient après.
        """
        self.tableau.setFocus()
        section = self.depot.ajouter_ligne_stock(LigneStock(type="section"))
        self._signaler()
        self._editer(section, colonne=0)

    def modifier(self) -> None:
        ligne = self.selection()
        if ligne is not None:
            self._editer(ligne, colonne=1 if ligne.est_article else 0)

    def _nommer_bouton(self) -> None:
        """Dit sur quoi porte « Modifier », puisque cela change."""
        ligne = self.selection()
        if ligne is None:
            libelle = "Modifier"
        elif ligne.est_article:
            libelle = "Modifier la quantité"
        elif ligne.est_section:
            libelle = "Renommer la section"
        else:
            libelle = "Réécrire le texte"
        self.bouton_modifier.setText(libelle)

    def _editer(self, ligne, colonne: int) -> None:
        """Pose le curseur dans la case et ouvre l'éditeur."""
        for rang in range(self.modele.rowCount()):
            if self.modele.element(rang) is ligne:
                index = self.modele.index(rang, colonne)
                self.tableau.setCurrentIndex(index)
                montrer_la_ligne(self.tableau, index)
                self.tableau.edit(index)
                return

    def archiver(self, ligne, definitif) -> None:
        self.depot.supprimer_ligne_stock(ligne.id, definitif=definitif)

    def desarchiver(self, ligne) -> None:
        self.depot.restaurer_ligne_stock(ligne.id)

    # --- impression -------------------------------------------------------

    def imprimer(self) -> None:
        lignes = self.depot.stock()
        if not [l for l in lignes if l.est_article]:
            annoncer(self, "Le stock est vide : rien à imprimer")
            return
        dialogue = DialogueImpressionStock(self, lignes)
        if dialogue.exec() != QDialog.DialogCode.Accepted:
            return
        retenues = dialogue.lignes_retenues()
        if not [l for l in retenues if l.est_article]:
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
        dimensionner_apercu(apercu, hauteur=1000)
        apercu.setWindowTitle("État du stock")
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
            if ligne.est_section:
                element = QListWidgetItem(
                    (ligne.designation or "(section sans nom)").upper())
                police = element.font()
                police.setBold(True)
                element.setFont(police)
            elif ligne.est_texte:
                element = QListWidgetItem(ligne.designation or "(texte vide)")
                police = element.font()
                police.setItalic(True)
                element.setFont(police)
            else:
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
        # Les titres de section ne se comptent pas comme des lignes : ils
        # n'ont rien à compter, ils disent seulement où l'on est.
        retenues = len([l for l in self.lignes_retenues() if not l.est_section])
        total = len([self.liste.item(r) for r in range(self.liste.count())
                     if not self.liste.item(r).data(
                         Qt.ItemDataRole.UserRole).est_section])
        self.compte.setText(f"{retenues} ligne(s) sur {total} "
                            "seront imprimées")

    # --- ce qu'on en retient ----------------------------------------------

    def lignes_retenues(self) -> list:
        return [element.data(Qt.ItemDataRole.UserRole)
                for element in self._elements()
                if element.checkState() == Qt.CheckState.Checked]

    def colonnes_retenues(self) -> list[str]:
        return [cle for cle, case in self.cases_colonnes.items()
                if case.isChecked()]
