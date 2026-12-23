#!/bin/sh
# Install the skins in this repo into a Hermes home.
#
#   ./scripts/install.sh              # install into ~/.hermes/skins
#   HERMES_HOME=~/.hermes/profiles/deja ./scripts/install.sh
#   ./scripts/install.sh --dry-run    # show what would happen
#
# Any skin that already exists is backed up to <name>.bak-<timestamp> first.
set -eu

DRY_RUN=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
        -h|--help)
            sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
            exit 0 ;;
        *)
            echo "unknown argument: $arg" >&2
            exit 2 ;;
    esac
done

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
SRC="$(cd "$(dirname "$0")/.." && pwd)/skins"
DEST="$HERMES_HOME/skins"
STAMP="$(date +%Y%m%d-%H%M%S)"

if [ ! -d "$SRC" ]; then
    echo "no skins directory at $SRC" >&2
    exit 1
fi

echo "source: $SRC"
echo "target: $DEST"
[ "$DRY_RUN" -eq 1 ] && echo "(dry run, nothing will be written)"

if [ "$DRY_RUN" -eq 0 ]; then
    mkdir -p "$DEST"
fi

count=0
for file in "$SRC"/*.yaml; do
    [ -e "$file" ] || continue
    base="$(basename "$file")"
    target="$DEST/$base"
    if [ -e "$target" ]; then
        echo "  backup  $target -> $target.bak-$STAMP"
        [ "$DRY_RUN" -eq 1 ] || cp -p "$target" "$target.bak-$STAMP"
    fi
    echo "  install $base"
    [ "$DRY_RUN" -eq 1 ] || cp "$file" "$target"
    count=$((count + 1))
done

echo "installed $count skin(s)"
echo
echo "Activate one with:"
echo "  hermes config set display.skin deja"
echo "or inside a session:"
echo "  /skin deja"
echo
echo "List what is available with:  hermes skin list"
