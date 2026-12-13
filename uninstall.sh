#!/bin/sh
# SPDX-FileCopyrightText: 2026 Hugo Haroldo
# SPDX-License-Identifier: GPL-3.0-or-later
# Remove o Rebobina e restaura os programas padrão anteriores.
set -eu

DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
MIMEAPPS="${XDG_CONFIG_HOME:-$HOME/.config}/mimeapps.list"
STATE="$DATA/rebobina"

# Só mexe nos tipos em que o Rebobina ainda é o padrão; o valor anterior volta inteiro.
if [ -f "$STATE/previous-defaults" ] && [ -f "$MIMEAPPS" ]; then
    awk '
        NR == FNR { previous[$1] = $2; next }
        /^\[/ { on = ($0 == "[Default Applications]") }
        on {
            split($0, pair, "=")
            if (pair[2] == "rebobina.desktop" || pair[2] == "rebobina.desktop;") {
                if (previous[pair[1]] != "") print pair[1] "=" previous[pair[1]]
                next
            }
        }
        { print }
    ' "$STATE/previous-defaults" "$MIMEAPPS" > "$MIMEAPPS.tmp"
    mv "$MIMEAPPS.tmp" "$MIMEAPPS"
fi

rm -f "$HOME/.local/bin/rebobina" "$DATA/applications/rebobina.desktop"
rm -f "$STATE/previous-defaults" "$STATE/applied"
update-desktop-database "$DATA/applications" 2>/dev/null || true
echo "Rebobina removido."
