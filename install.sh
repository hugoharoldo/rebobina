#!/bin/sh
# SPDX-FileCopyrightText: 2026 Hugo Haroldo
# SPDX-License-Identifier: GPL-3.0-or-later
# Instala o Rebobina para o usuário atual e o define como padrão (sem sudo).
set -eu
cd "$(dirname "$0")"

if ! python3 -c 'import mpv' 2>/dev/null; then
    echo "Falta o python3-mpv. Rode: sudo apt install python3-mpv" >&2
    exit 1
fi

TYPES="video/mp4 video/x-m4v
audio/mpeg audio/mp3 audio/x-mp3
audio/mp4 audio/x-m4a audio/x-m4b audio/aac audio/x-aac
audio/flac audio/x-flac
audio/ogg audio/x-vorbis+ogg audio/opus audio/x-opus+ogg
audio/wav audio/x-wav audio/vnd.wave
audio/x-ms-wma audio/x-aiff audio/aiff"

BIN="$HOME/.local/bin/rebobina"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
MIMEAPPS="${XDG_CONFIG_HOME:-$HOME/.config}/mimeapps.list"
STATE="$DATA/rebobina"

install -Dm755 rebobina.py "$BIN"
mkdir -p "$DATA/applications" "$STATE"

# Aspas só quando o caminho exige: o xdg-mime rejeita um Exec entre aspas.
case "$BIN" in
    *[[:space:]\"\'\\\$\`\&\;\|\<\>\(\)\*\?\#\~]*)
        EXEC="\"$(printf '%s' "$BIN" | sed -e 's/["`$]/\\\\&/g' -e 's/%/%%/g')\"" ;;
    *) EXEC=$BIN ;;
esac

cat > "$DATA/applications/rebobina.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Rebobina
Comment=Player de áudio e vídeo
Exec=$EXEC %F
Icon=multimedia-player
Terminal=false
Categories=AudioVideo;Audio;Video;Player;
StartupWMClass=rebobina
MimeType=$(echo $TYPES | tr ' ' ';');
EOF
update-desktop-database "$DATA/applications" 2>/dev/null || true

# Guarda a associação anterior de cada tipo ainda não registrado.
if [ -f "$MIMEAPPS" ] && [ ! -f "$STATE/mimeapps.list.backup" ]; then
    cp "$MIMEAPPS" "$STATE/mimeapps.list.backup"
fi
touch "$STATE/previous-defaults"
for type in $TYPES; do
    if awk -v t="$type" '$1 == t { found = 1 } END { exit !found }' "$STATE/previous-defaults"; then
        continue
    fi
    previous=""
    if [ -f "$MIMEAPPS" ]; then
        previous=$(awk -F= -v t="$type" '
            /^\[/ { on = ($0 == "[Default Applications]") }
            on && $1 == t { print $2; exit }' "$MIMEAPPS")
    fi
    case "$previous" in rebobina.desktop*) previous="" ;; esac
    echo "$type $previous" >> "$STATE/previous-defaults"
done

# Só na primeira instalação (ou em tipos novos): não desfaz escolhas feitas depois.
touch "$STATE/applied"
for type in $TYPES; do
    if awk -v t="$type" '$0 == t { found = 1 } END { exit !found }' "$STATE/applied"; then
        continue
    fi
    xdg-mime default rebobina.desktop "$type"
    echo "$type" >> "$STATE/applied"
done

echo "Instalado. O Rebobina é o padrão para MP4 e arquivos de áudio."
