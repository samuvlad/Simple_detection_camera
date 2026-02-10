kk#!/bin/bash

WATCH_DIR="/home/samuel/Documents/camara/videos"
REMOTE="gdrive:RaspberrySync"

echo "👀 Vigilando carpeta: $WATCH_DIR"

# Detectamos close_write (creación) y moved_to (por si Python mueve el archivo ya comprimido)
inotifywait -m -e close_write -e moved_to --format '%f' "$WATCH_DIR" |
while read -r file; do
    
    # 1. Filtro: Solo archivos que terminen en .mp4
    if [[ "$file" != *.mp4 ]]; then
        continue
    fi
    
    FULL_PATH="$WATCH_DIR/$file"
    LOCK_FILE="$FULL_PATH.lock"

    # 2. Evitar duplicados y archivos inexistentes
    if [ ! -f "$FULL_PATH" ] || [ -f "$LOCK_FILE" ]; then
        continue
    fi

    # 3. Bloqueo para que no se suba dos veces
    touch "$LOCK_FILE"
    echo "🚀 Subiendo archivo detectado: $file"
    
    # 4. Mover a Drive
    rclone move "$FULL_PATH" "$REMOTE"
    
    if [ $? -eq 0 ]; then
        echo "✅ ÉXITO: $file movido y borrado localmente."
        rm -f "$LOCK_FILE"
    else
        echo "❌ ERROR: Falló la subida de $file"
        rm -f "$LOCK_FILE"
    fi
done
