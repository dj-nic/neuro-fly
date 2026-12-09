#!/usr/bin/env bash
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_dir"
source artifacts/pi5-env.sh
sensor_node=""
for device_dir in /sys/bus/usb/devices/*; do
    if [[ -r "$device_dir/idVendor" && -r "$device_dir/idProduct" ]] &&
       [[ "$(cat "$device_dir/idVendor")" == "f182" && "$(cat "$device_dir/idProduct")" == "0003" ]]; then
        printf -v sensor_node '/dev/bus/usb/%03d/%03d' "$((10#$(cat "$device_dir/busnum")))" "$((10#$(cat "$device_dir/devnum")))"
        break
    fi
done
if [[ -z "$sensor_node" ]]; then
    echo "Leap Motion wurde über USB nicht gefunden." >&2
    exit 1
fi
if [[ ! -w "$sensor_node" ]]; then
    echo "USB-Zugriff für den Leap freigeben. Dafür wird das Pi-Passwort benötigt."
    sudo chown "$(id -u)" "$sensor_node"
fi
service_dir="$project_dir/artifacts/ultraleap/ultraleap-hand-tracking-service_5.17.1.0-a9f25232-arm64/TrackingService/bin"
servo="$project_dir/artifacts/servo-pio/servo-continuous"
if [[ ! -x "$service_dir/libtrack_server" || ! -x "$servo" || ! -x "$HOME/openleap-reference/.venv/bin/python" ]]; then
    echo "Die lokale Leap- oder Servo-Installation ist unvollständig." >&2
    exit 1
fi
echo "Leap wird initialisiert ..."
(
    cd "$service_dir"
    export LD_LIBRARY_PATH="$service_dir" LIBTRACK_LOGDIR="$service_dir" LIBTRACK_CONFIG_DIR="$service_dir"
    timeout -k 2 3 ./libtrack_server >"$project_dir/artifacts/gemini-start.log" 2>&1 || true
) 2>/dev/null
echo "Initialisierung abgeschlossen. Strg+C beendet den Lauf."
for address in $(hostname -I); do
    if [[ "$address" != *:* ]]; then
        echo "Leap-Livebild: http://$address:8765/"
    fi
done
exec "$HOME/openleap-reference/.venv/bin/python" -m neuro_fly.leap_demo \
    --openleap "$HOME/openleap-reference" \
    --calibration "$project_dir/artifacts/openleap/calibration.bin" \
    --seconds 0 --servo-executable "$servo" --temperature-status --view-port 8765 \
    --report "$project_dir/artifacts/leap-servo-last.json" "$@"
