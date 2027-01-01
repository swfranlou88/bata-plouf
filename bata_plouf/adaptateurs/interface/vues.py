"""Écrans de liste : clients, chantiers, articles.

Toutes les listes partagent le même socle : une recherche, des filtres propres
à la catégorie, un tableau, et un jeu de boutons qui bascule selon qu'on
regarde les fiches actives ou la corbeille.
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QFrame, QHeaderView, QLineEdit,
    QScrollArea, QTableView, QVBoxLayout, QWidget,
)

from ...domaine import TYPES_ARTICLE, euros, nombre
from ..depot_fichiers import ErreurReference
from .commun import (
    CENTRE, Colonne, DROITE, DelegueAmorce, ModeleListe, activer_le_tri,
    ajuster_hauteur, alerter, amorce, annoncer, apercu_enveloppe, barre,
    bouton, cle_numero, confirmer, discret,
    infobulles_si_tronque, liste_deroulante, titre,
)
from .dialogues import DialogueArticle, DialogueClient


class VueListe(QWidget):
    """Socle commun : recherche, filtres, tableau, corbeille."""

    donnees_modifiees = Signal()

    nom = "Liste"
    indication_recherche = "Rechercher…"
    mot_element = "élément"
    libelle_nouveau = "Nouveau"
    # Les colonnes où la recherche peut mordre, donc où la surbrillance a
    # quelque chose à montrer. Vide : toutes.
    colonnes_cherchees: tuple = ()
    # La bibliothèque cherche par le début d'un nom ; les autres listes
    # n'importe où dans le texte. Le surlignage suit la même règle.
    recherche_par_debut = False
    libelle_modifier = "Modifier"
    # Le tableau prend la hauteur de son contenu plutôt que celle de la
    # fenêtre, et la page défile. Pour les listes courtes seulement.
    hauteur_adaptative = False

    def __init__(self, depot, parent=None):
        super().__init__(parent)
        self.depot = depot
        if not hasattr(self, "surbrillance"):
            self.surbrillance = DelegueAmorce(
                depuis_le_debut=self.recherche_par_debut)

        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText(self.indication_recherche)
        self.recherche.setClearButtonEnabled(True)
        self.recherche.textChanged.connect(self.rafraichir)

        self.corbeille = QCheckBox("Corbeille")
        self.corbeille.setToolTip(
            "Afficher les fiches supprimées, pour les restaurer ou les effacer "
            "définitivement")
        self.corbeille.toggled.connect(self._basculer)

        self.compteur = discret("")
        self.modele = self.fabriquer_modele()

        self.tableau = self.fabriquer_tableau()
        self.tableau.setModel(self.modele)
        self.tableau.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tableau.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tableau.setAlternatingRowColors(True)
        self.tableau.verticalHeader().setVisible(False)
        self.tableau.horizontalHeader().setStretchLastSection(False)
        self.tableau.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tableau.doubleClicked.connect(lambda _: self.modifier())
        self.tableau.verticalHeader().setDefaultSectionSize(26)
        # Les désignations dépassent souvent leur colonne : le survol les rend.
        infobulles_si_tronque(self.tableau)

        self._trier_par = activer_le_tri(self.tableau, self.modele)
        # Une liste filtrée doit dire pourquoi chaque ligne est restée.
        self.surbrillance.chercher(self.recherche.text().strip())
        colonnes = self.colonnes_cherchees or range(len(self.modele.colonnes))
        for colonne in colonnes:
            self.tableau.setItemDelegateForColumn(colonne, self.surbrillance)

        disposition = QVBoxLayout(self)
        disposition.setContentsMargins(16, 14, 16, 14)
        disposition.setSpacing(10)
        disposition.addWidget(titre(self.nom))
        disposition.addWidget(self._barre_outils())
        if self.hauteur_adaptative:
            # Le tableau montre tout ce qu'il porte, et c'est la page qui
            # défile. Réservé aux listes courtes : la bibliothèque compte
            # trois mille articles, et son tableau ferait cent mètres.
            dedans = QWidget()
            colonne = QVBoxLayout(dedans)
            colonne.setContentsMargins(0, 0, 0, 0)
            colonne.setSpacing(10)
            colonne.addWidget(self.tableau)
            colonne.addWidget(self.compteur)
            colonne.addStretch(1)
            defilement = QScrollArea()
            defilement.setWidgetResizable(True)
            defilement.setFrameShape(QFrame.Shape.NoFrame)
            defilement.setWidget(dedans)
            disposition.addWidget(defilement, 1)
        else:
            disposition.addWidget(self.tableau, 1)
            disposition.addWidget(self.compteur)

        self._basculer(False)

    # --- à préciser dans les sous-classes --------------------------------

    def fabriquer_modele(self):
        """Le modèle du tableau ; une liste peut en vouloir un autre."""
        return ModeleListe(self.colonnes())

    def fabriquer_tableau(self) -> QTableView:
        """Le tableau lui-même — le stock en veut un qui se réordonne."""
        return QTableView()

    def colonnes(self) -> list[Colonne]:
        raise NotImplementedError

    def charger(self) -> list:
        raise NotImplementedError

    def filtres(self) -> list:
        """Listes déroulantes propres à la catégorie, après la recherche."""
        return []

    def actions(self) -> list:
        """Boutons supplémentaires, entre « Modifier » et « Supprimer »."""
        return []

    def nouveau(self) -> None:
        raise NotImplementedError

    def modifier(self) -> None:
        raise NotImplementedError

    def archiver(self, element, definitif: bool) -> None:
        raise NotImplementedError

    def desarchiver(self, element) -> None:
        raise NotImplementedError

    def libelle(self, element) -> str:
        raise NotImplementedError

    # --- barre d'outils --------------------------------------------------

    def _barre_outils(self) -> QWidget:
        self.bouton_nouveau = bouton(self.libelle_nouveau, self.nouveau, principal=True)
        self.bouton_modifier = bouton(self.libelle_modifier, self.modifier)
        self.bouton_supprimer = bouton("Supprimer", self.supprimer, danger=True)
        self.bouton_restaurer = bouton("Restaurer", self.restaurer)
        self.bouton_effacer = bouton("Effacer définitivement", self.effacer,
                                     danger=True)

        self.actions_propres = self.actions()
        self.groupe_actif = ([self.bouton_nouveau, self.bouton_modifier]
                             + self.actions_propres + [self.bouton_supprimer])
        self.groupe_corbeille = [self.bouton_restaurer, self.bouton_effacer]

        return barre(self.recherche, *self.filtres(), self.corbeille, "-",
                     *self.groupe_actif, *self.groupe_corbeille)

    def _basculer(self, dans_la_corbeille: bool) -> None:
        for widget in self.groupe_actif:
            widget.setVisible(not dans_la_corbeille)
        for widget in self.groupe_corbeille:
            widget.setVisible(dans_la_corbeille)
        self.rafraichir()

    @property
    def archives(self) -> bool:
        return self.corbeille.isChecked()

    # --- actions communes ------------------------------------------------

    def selection(self):
        indexes = self.tableau.selectionModel().selectedRows()
        return self.modele.element(indexes[0].row()) if indexes else None

    def supprimer(self) -> None:
        element = self.selection()
        if element is None:
            return
        if not confirmer(self, f"Supprimer {self.mot_element}",
                         f"Déplacer « {self.libelle(element)} » dans la corbeille ?\n\n"
                         "Rien n'est effacé : la fiche sort des listes et reste "
                         "récupérable depuis la corbeille."):
            return
        try:
            self.archiver(element, definitif=False)
        except ErreurReference as erreur:
            alerter(self, "Suppression impossible", str(erreur))
            return
        self._signaler()

    def restaurer(self) -> None:
        element = self.selection()
        if element is None:
            return
        self.desarchiver(element)
        self._signaler()

    def effacer(self) -> None:
        element = self.selection()
        if element is None:
            return
        if not confirmer(self, "Effacer définitivement",
                         f"Effacer « {self.libelle(element)} » pour de bon ?\n\n"
                         "Cette fois la fiche disparaît du logiciel."):
            return
        try:
            self.archiver(element, definitif=True)
        except ErreurReference as erreur:
            alerter(self, "Suppression impossible", str(erreur))
            return
        self._signaler()

    def rafraichir(self) -> None:
        self.surbrillance.chercher(self.recherche.text().strip())
        elements = self.charger()
        self.modele.definir(elements)
        quoi = "dans la corbeille" if self.archives else "au total"
        self.compteur.setText(f"{len(elements)} {self.mot_element}(s) {quoi}")
        if self.hauteur_adaptative:
            ajuster_hauteur(self.tableau)
        for index, colonne in enumerate(self.modele.colonnes):
            if colonne.largeur:
                self.tableau.setColumnWidth(index, colonne.largeur)
            else:
                self.tableau.horizontalHeader().setSectionResizeMode(
                    index, QHeaderView.ResizeMode.Stretch)

    def _signaler(self) -> None:
        self.rafraichir()
        self.donnees_modifiees.emit()


class VueClients(VueListe):
    nom = "Clients"
    mot_element = "client"
    libelle_nouveau = "Nouveau client"
    indication_recherche = "Nom, ville, téléphone, courriel…"

    def actions(self):
        return [bouton("Imprimer l'enveloppe…", self.imprimer_enveloppe,
                       impression=True)]

    def imprimer_enveloppe(self) -> None:
        """L'adresse du client sur une enveloppe, prête à partir.

        Le courrier d'un maçon tient en deux lettres par mois : il n'y a
        pas de publipostage à faire, seulement une adresse à ne pas
        recopier à la main.
        """
        client = self.selection()
        if client is not None:
            apercu_enveloppe(self, self.depot, client)

    def colonnes(self):
        return [
            Colonne("N°", lambda c: c.numero, largeur=70,
                    cle=lambda c: cle_numero(c.numero)),
            Colonne("Client", lambda c: c.libelle, gras=True),
            Colonne("Ville", lambda c: f"{c.cp} {c.ville}".strip(), largeur=170),
            Colonne("Téléphone", lambda c: c.mobile or c.telephone, largeur=130),
            Colonne("Courriel", lambda c: c.email, largeur=210),
            Colonne("Devis", lambda c: str(len(self.depot.devis(client_id=c.id))),
                    largeur=60, alignement=CENTRE,
                    cle=lambda c: len(self.depot.devis(client_id=c.id))),
        ]

    def charger(self):
        return self.depot.clients(self.recherche.text().strip(),
                                  supprimes=self.archives)

    def libelle(self, client):
        return client.libelle

    def archiver(self, client, definitif):
        self.depot.supprimer_client(client.id, definitif=definitif)

    def desarchiver(self, client):
        self.depot.restaurer_client(client.id)

    def nouveau(self):
        dialogue = DialogueClient(self, depot=self.depot)
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            client = self.depot.enregistrer_client(dialogue.resultat())
            self._signaler()
            annoncer(self, f"Client {client.nom} créé")

    def modifier(self):
        client = self.selection()
        if client is None:
            return
        dialogue = DialogueClient(self, client, depot=self.depot)
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            client = self.depot.enregistrer_client(dialogue.resultat())
            self._signaler()
            annoncer(self, f"Client {client.nom} enregistré")


class VueCatalogue(VueListe):
    """Les fournitures : ce qui s'achète chez le fournisseur et se revend."""

    nom = "Articles"
    mot_element = "article"
    libelle_nouveau = "Nouvel article"
    indication_recherche = "Nom ou référence fournisseur…"
    # Ce que cette liste montre. Ici tout sauf les ouvrages, pour qu'une
    # fiche d'un type inattendu reste visible quelque part plutôt que de
    # disparaître des deux écrans.
    type_cree = "article"
    types_filtrables = ["article", "main d'œuvre"]
    # Ce sur quoi porte le champ de recherche, et rien d'autre : le nom et
    # la référence du fournisseur. Chercher dans le détail ou les notes
    # ramenait des fiches dont rien, à l'écran, ne disait pourquoi.
    champs_recherche = ("designation", "reference")

    def retient(self, article) -> bool:
        return article.type != "ouvrage"

    # Les colonnes où la recherche peut mordre, et donc où la surbrillance
    # a quelque chose à montrer : le code et le nom.
    colonnes_cherchees = (0, 1)
    # Ici seulement, on cherche par le début : quatre mille fiches se
    # consultent comme un index.
    recherche_par_debut = True

    def __init__(self, depot, parent=None):
        self.type = liste_deroulante(["Tous les types"] + self.types_filtrables)
        super().__init__(depot, parent)
        self.type.currentIndexChanged.connect(self.rafraichir)

    def filtres(self):
        # Un seul type possible : la liste déroulante n'aurait rien à offrir.
        return [] if len(self.types_filtrables) < 2 else [self.type]

    def actions(self):
        return [bouton("Dupliquer", self.dupliquer)]

    def colonnes(self):
        return [
            Colonne("Réf. fourn.", lambda a: a.reference, largeur=100),
            Colonne("Nom", lambda a: a.designation, gras=True),
            Colonne("Fournisseur", lambda a: a.fournisseur, largeur=120),
            Colonne("Un.", lambda a: a.unite, largeur=55, alignement=CENTRE),
            Colonne("Achat", lambda a: euros(a.prix_achat), largeur=95,
                    alignement=DROITE, cle=lambda a: a.prix_achat or 0.0),
            Colonne("Vente", lambda a: euros(a.prix_vente), largeur=95,
                    alignement=DROITE, cle=lambda a: a.prix_vente or 0.0),
            Colonne("Bénéfice", lambda a: euros(a.benefice), largeur=95,
                    alignement=DROITE, cle=lambda a: a.benefice),
            # Le tiret des articles sans prix d'achat ne se compare pas à un
            # pourcentage : on les range à part, avant les marges connues.
            Colonne("Marge", lambda a: f"{nombre(a.marge_pct, 1)} %" if a.prix_achat
                    else "—", largeur=70, alignement=DROITE,
                    cle=lambda a: (1, a.marge_pct) if a.prix_achat else (0, 0.0)),
            Colonne("TVA", lambda a: f"{nombre(a.taux_tva)} %", largeur=65,
                    alignement=CENTRE, cle=lambda a: a.taux_tva or 0.0),
        ]

    def charger(self):
        type_ = self.type.currentText()
        articles = self.depot.articles(
            type_=("" if type_.startswith("Tous") or len(self.types_filtrables) < 2
                   else type_),
            supprimes=self.archives,
        )
        articles = [a for a in articles if self.retient(a)]
        return [a for a in articles if self.correspond(a)]

    def correspond(self, article) -> bool:
        """La recherche du bandeau : le début d'un nom ou d'un code.

        Pas n'importe où dans le texte : quatre mille fiches se consultent
        comme un index, et une liste filtrée doit pouvoir dire pourquoi
        chacune est restée.
        """
        cherche = self.recherche.text().strip()
        if not cherche:
            return True
        return any(amorce(getattr(article, champ, ""), cherche)
                   for champ in self.champs_recherche)

    def libelle(self, article):
        return article.designation

    def archiver(self, article, definitif):
        self.depot.supprimer_article(article.id, definitif=definitif)

    def desarchiver(self, article):
        self.depot.restaurer_article(article.id)

    def nouveau(self):
        from ...domaine import Article
        neuf = Article(type=self.type_cree,
                       taux_tva=self.depot.societe.taux_tva_defaut)
        dialogue = DialogueArticle(self, self.depot, neuf)
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            self.depot.enregistrer_article(dialogue.resultat())
            self._signaler()
            annoncer(self, f"{self.type_cree.capitalize()} créé")

    def modifier(self):
        article = self.selection()
        if article is None:
            return
        dialogue = DialogueArticle(self, self.depot, article)
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            self.depot.enregistrer_article(dialogue.resultat())
            self._signaler()
            annoncer(self, f"{self.type_cree.capitalize()} enregistré")

    def dupliquer(self):
        from ...domaine import Article, depuis_dict, en_dict, nouvel_id
        article = self.selection()
        if article is None:
            return
        copie = depuis_dict(Article, en_dict(article))
        copie.id = nouvel_id()
        copie.designation += " (copie)"
        dialogue = DialogueArticle(self, self.depot, copie)
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            self.depot.enregistrer_article(dialogue.resultat())
            self._signaler()
            annoncer(self, f"{self.type_cree.capitalize()} dupliqué")


class VueOuvrages(VueCatalogue):
    """Les ouvrages : une prestation posée, prix de vente tout compris.

    Même bibliothèque que les articles, même fiche, mais deux écrans :
    chercher un sac de ciment et chercher un prix de carrelage posé ne sont
    pas le même geste, et mêler les deux fait mille cinq cents lignes.
    """

    nom = "Ouvrages"
    mot_element = "ouvrage"
    libelle_nouveau = "Nouvel ouvrage"
    indication_recherche = "Nom ou code de l'ouvrage…"
    type_cree = "ouvrage"
    types_filtrables = ["ouvrage"]

    def retient(self, article) -> bool:
        return article.type == "ouvrage"

    def colonnes(self):
        # Un ouvrage ne s'achète chez personne : la colonne du fournisseur
        # resterait vide, et sa référence est le code que lui donnait
        # l'ancien logiciel, pas une référence de catalogue.
        gardees = [c for c in super().colonnes() if c.titre != "Fournisseur"]
        gardees[0].titre = "Code"
        return gardees
