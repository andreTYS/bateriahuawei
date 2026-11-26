#!/usr/bin/env python3
"""
Lectura continua de la bateria Huawei ESM desde la PC.

Lee los mismos 3 bloques de registros y con las mismas escalas que el driver
del Cerbo, asi que sirve para comparar lo que ve la PC con lo que muestra el
panel del Cerbo.

Uso:
    python leer_bateria.py          (Ctrl+C para detener)
"""

import time

from comun import conectar, leer_bloque, con_signo
from config import GATEWAY_IP, GATEWAY_PORT, SLAVE_ID

INTERVALO_S = 3

# Mismas escalas que el driver
VOLTAGE_SCALE = 0.01   # validado
CURRENT_SCALE = 0.01   # inferido, pendiente de confirmar con pinza
LIMITE_SCALE = 0.1     # validado


def imprimir(nombre, valor):
    print(f"{nombre:28s} -> {valor}")


def ciclo(client):
    print("=" * 62)
    print(time.strftime("%Y-%m-%d %H:%M:%S"))
    print("-" * 62)

    # Bloque 1: voltaje, voltaje paquete, corriente, SOC, SOH, temp max
    b1, err = leer_bloque(client, 0x0000, 6, SLAVE_ID)
    if err:
        imprimir("Datos basicos (0x0000)", f"ERROR: {err}")
    else:
        voltaje = b1[0] * VOLTAGE_SCALE
        corriente = con_signo(b1[2]) * CURRENT_SCALE
        imprimir("Voltaje de bateria", f"{voltaje:.2f} V")
        imprimir("Voltaje de paquete", f"{b1[1] * VOLTAGE_SCALE:.2f} V")
        imprimir("Corriente", f"{corriente:.2f} A  (crudo: {con_signo(b1[2])})")
        imprimir("Potencia", f"{voltaje * corriente:.0f} W")
        imprimir("SOC", f"{b1[3]} %")
        imprimir("SOH", f"{b1[4]} %")
        imprimir("Temp. maxima de celda", f"{con_signo(b1[5])} C")

    print("-" * 62)

    # Bloque 2: limite descarga, (sin usar), limite carga
    b2, err = leer_bloque(client, 0x100B, 3, SLAVE_ID)
    if err:
        imprimir("Limites (0x100B)", f"ERROR: {err}")
    else:
        imprimir("Limite corriente descarga", f"{b2[0] * LIMITE_SCALE:.1f} A")
        imprimir("Limite corriente carga", f"{b2[2] * LIMITE_SCALE:.1f} A")

    # Bloque 3: fallos, (sin usar), protecciones, advertencias
    b3, err = leer_bloque(client, 0x0046, 4, SLAVE_ID)
    if err:
        imprimir("Fallos/protecciones (0x0046)", f"ERROR: {err}")
    else:
        imprimir("Fallos del sistema", f"0x{b3[0]:04X}")
        imprimir("Protecciones activas", f"0x{b3[2]:04X}")
        imprimir("Advertencias activas", f"0x{b3[3]:04X}")
        if b3[2] != 0:
            print("   *** HAY UNA PROTECCION ACTIVA: anota el valor y la hora ***")
    print()


def main():
    client = conectar()
    print(f"Conectado a {GATEWAY_IP}:{GATEWAY_PORT}, esclavo {SLAVE_ID}. Ctrl+C para detener.\n")
    try:
        while True:
            ciclo(client)
            time.sleep(INTERVALO_S)
    except KeyboardInterrupt:
        print("\nDetenido.")
    finally:
        client.close()


if __name__ == "__main__":
    main()
