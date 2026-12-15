#!/bin/sh
# macOS and Linux: links each skill folder here into ~/.claude/skills as a symlink, so every session of every
# project sees the repo's current version. Safe to re-run. Windows runs install.ps1.
set -eu

case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*) echo "On Windows, run install.ps1 instead." >&2; exit 1 ;;
esac

here=$(cd "$(dirname "$0")" && pwd -P)
user_skills="$HOME/.claude/skills"
mkdir -p "$user_skills"

for dir in "$here"/*/; do
  [ -d "$dir" ] || continue
  dir=${dir%/}
  name=${dir##*/}
  link="$user_skills/$name"
  if [ -L "$link" ]; then
    [ "$(readlink "$link")" = "$dir" ] && continue
    rm "$link"
  elif [ -e "$link" ]; then
    echo "warning: $link is a real folder; move it aside, then re-run" >&2
    continue
  fi
  ln -s "$dir" "$link"
  echo "Linked $name"
done

# Prune: links pointing into this folder whose skill was renamed or removed
for link in "$user_skills"/*; do
  [ -L "$link" ] || continue
  case "$(readlink "$link")" in
    "$here"/*) [ -e "$link" ] || { rm "$link"; echo "Unlinked ${link##*/}"; } ;;
  esac
done
