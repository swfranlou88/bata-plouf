#!/bin/zsh
# Double-cliquez ce fichier pour lancer le logiciel.
cd "$(dirname "$0")" || exit 1
# Le Finder ne connaît pas le dossier où uv s'est installé : on le lui
# dit, et le reste — la mise à jour du code, le démarrage — se passe
# dans lancer.sh, un seul endroit pour les deux façons de lancer.
PATH="$HOME/.local/bin:$PATH"
export PATH
exec ./lancer.sh
