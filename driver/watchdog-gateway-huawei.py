#!/usr/bin/env python3
"""
watchdog-gateway-huawei (opcional)
----------------------------------
Revisa cada CHECK_INTERVAL_S si el puerto TCP del gateway RS485<->Ethernet
acepta conexiones, y deja constancia en el log y en ARCHIVO_ESTADO de las
caidas prolongadas (tipico tras un corte de energia del gateway).

Solo DETECTA y registra: no reconfigura el gateway. Si alerta, revisa a mano
http://<ip-del-gateway> -> Port Parameter contra la configuracion estandar
(docs/instalacion.md).

Instalacion como servicio: docs/instalacion.md (seccion "Watchdog").
"""

import socket
import time
import json
import logging
from datetime import datetime, timezone

# ---------------- CONFIGURACION ----------------
GATEWAY_IP = "192.168.1.17"
GATEWAY_PORT = 8235
CHECK_INTERVAL_S = 60          # cada cuanto revisa
TIMEOUT_S = 5                  # timeout de cada intento de conexion
ARCHIVO_ESTADO = "/data/watchdog-gateway-huawei/estado.json"
UMBRAL_ALERTA_MINUTOS = 5      # si lleva mas de esto caido, marca alerta
# -------------------------------------------------

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("watchdog-gateway")


def probar_conexion_tcp(ip, puerto, timeout):
    """Intenta abrir un socket TCP simple al gateway. No habla Modbus,
    solo confirma si el puerto esta escuchando (equivalente a lo que
    hace Test-NetConnection en PowerShell)."""
    try:
        with socket.create_connection((ip, puerto), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def cargar_estado():
    try:
        with open(ARCHIVO_ESTADO, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {'ultima_caida_desde': None, 'caido_actualmente': False}


def guardar_estado(estado):
    with open(ARCHIVO_ESTADO, 'w') as f:
        json.dump(estado, f, indent=2)


def main():
    log.info(f"Watchdog iniciado - monitoreando {GATEWAY_IP}:{GATEWAY_PORT} "
              f"cada {CHECK_INTERVAL_S}s")

    estado = cargar_estado()

    while True:
        ok = probar_conexion_tcp(GATEWAY_IP, GATEWAY_PORT, TIMEOUT_S)
        ahora = datetime.now(timezone.utc).isoformat()

        if ok:
            if estado['caido_actualmente']:
                log.info(f"Gateway RECUPERADO ({ahora}). Estaba caido desde "
                          f"{estado['ultima_caida_desde']}")
            estado['caido_actualmente'] = False
            estado['ultima_caida_desde'] = None
            estado['ultima_verificacion_ok'] = ahora
        else:
            if not estado['caido_actualmente']:
                log.warning(f"Gateway SIN RESPUESTA en {GATEWAY_IP}:{GATEWAY_PORT} "
                            f"desde {ahora}")
                estado['ultima_caida_desde'] = ahora
                estado['caido_actualmente'] = True
            else:
                # Calcula hace cuanto esta caido
                try:
                    desde = datetime.fromisoformat(estado['ultima_caida_desde'])
                    minutos_caido = (datetime.now(timezone.utc) - desde).total_seconds() / 60
                    if minutos_caido >= UMBRAL_ALERTA_MINUTOS:
                        log.error(
                            f"ALERTA: gateway lleva {minutos_caido:.0f} minutos sin "
                            f"responder. Revisa manualmente http://{GATEWAY_IP} -> "
                            f"Port Parameter (9600 8N1, TCP Server, puerto {GATEWAY_PORT})."
                        )
                except (KeyError, ValueError):
                    pass

        guardar_estado(estado)
        time.sleep(CHECK_INTERVAL_S)


if __name__ == "__main__":
    main()
