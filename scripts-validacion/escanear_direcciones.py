#!/usr/bin/env python3
"""
Escanea direcciones Modbus para encontrar en cual responde la bateria Huawei.

Usalo la primera vez en una instalacion nueva, o si leer_bateria.py no
recibe respuesta. La direccion encontrada va en SLAVE_ID de config.py y del
driver.

Uso:
    python escanear_direcciones.py
"""

import time

from comun import conectar, leer_bloque
from config import GATEWAY_IP, GATEWAY_PORT

# Direcciones a probar, en orden. 214 es la confirmada en todas las obras.
DIRECCIONES = [214, 1, 2, 3, 10, 21, 40, 100, 200, 247]


def main():
    client = conectar()
    print(f"Conectado a {GATEWAY_IP}:{GATEWAY_PORT}. Escaneando direcciones Modbus...\n")

    encontradas = []
    for slave_id in DIRECCIONES:
        print(f"Probando direccion {slave_id:>3}... ", end="", flush=True)
        regs, error = leer_bloque(client, 0x0000, 1, slave_id, intentos=1)
        if error:
            print("sin respuesta")
        else:
            print(f"*** RESPONDE *** (voltaje: {regs[0] * 0.01:.2f} V)")
            encontradas.append(slave_id)
        time.sleep(0.2)
    client.close()

    print()
    if encontradas:
        print(f"Direccion(es) que respondieron: {encontradas}")
        print("Ponla en SLAVE_ID de config.py y del driver.")
    else:
        print("Ninguna direccion respondio. Revisa:")
        print("  - Cable RS485 en el puerto COM_IN de la bateria (no COM_OUT)")
        print("  - Port Parameter del gateway: 9600 baudios, 8 bits, paridad NONE, 1 stop")
        print("  - EDGE Gateway en modo 'Modbus Simple Protocol Conversion'")
        print("  - Que la bateria este encendida (LED RUN)")


if __name__ == "__main__":
    main()
