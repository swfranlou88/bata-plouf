#!/bin/sh
# Lance le logiciel en développement sous Linux ou macOS.
cd "$(dirname "$0")" || exit 1

# Le code d'abord. Lancé depuis les sources, on veut voir le dernier
# rendu, pas celui d'hier — et savoir lequel on regarde, pour ne pas
# chercher une correction dans une version qui ne l'a pas encore.
# Une modification en cours, une avance locale ou l'absence de réseau
# n'empêchent pas de démarrer : git refuse alors la mise à jour sans
# rien toucher, et l'on part avec ce qu'il y a.
if [ -d .git ] && command -v git >/dev/null 2>&1; then
    if git pull --ff-only --quiet 2>/dev/null; then
        echo "Code à jour."
    else
        echo "Mise à jour impossible : on démarre avec le code en place."
    fi
    echo "On lance : $(git log -1 --format='%h %s')"
fi

exec uv run python -m bata_plouf
