#!/usr/bin/env python3
"""
Lee el valor CRUDO (sin escala) de voltaje y corriente, para confirmar el
factor de escala de corriente (CURRENT_SCALE).

Uso: correlo mientras haya una corriente real conocida (medida con pinza
amperimetrica, o la potencia que muestra el MPPT/VRM en ese momento) y elige
el factor cuyo resultado mas se acerque.

    python leer_crudo.py
"""

import sys

from comun import conectar, leer_bloque, con_signo
from config import SLAVE_ID


def main():
    client = conectar()
    bloque, err = leer_bloque(client, 0x0000, 6, SLAVE_ID)
    client.close()

    if err:
        print(f"No se pudo leer la bateria: {err}")
        sys.exit(1)

    voltaje = bloque[0] * 0.01
    crudo = con_signo(bloque[2])

    print(f"Voltaje: {voltaje:.2f} V  (crudo: {bloque[0]})")
    print(f"Corriente, valor CRUDO: {crudo}\n")
    for factor in (0.1, 0.01):
        amperios = crudo * factor
        print(f"Con factor {factor:<5} -> {amperios:8.2f} A  -> {voltaje * amperios:7.0f} W")
    print("\nFactor real = corriente_real_A / valor_crudo")
    print("(corriente_real_A = potencia_real_W / voltaje_V)")


if __name__ == "__main__":
    main()
