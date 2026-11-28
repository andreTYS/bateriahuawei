"""
Funciones compartidas por los scripts de prueba (conexion y lectura Modbus).
"""

import inspect
import sys
import time

try:
    from pymodbus.client import ModbusTcpClient
except ImportError:
    print("Falta pymodbus. Instala con:  pip install pymodbus==3.6.9")
    sys.exit(1)

from config import GATEWAY_IP, GATEWAY_PORT, TIMEOUT_S


def conectar():
    """Abre la conexion Modbus TCP con el gateway o termina con un mensaje claro."""
    client = ModbusTcpClient(GATEWAY_IP, port=GATEWAY_PORT, timeout=TIMEOUT_S)
    if not client.connect():
        print(f"No se pudo conectar a {GATEWAY_IP}:{GATEWAY_PORT}.")
        print("Revisa: IP del gateway (config.py), que la PC este en la misma red,")
        print("y en http://<ip-del-gateway> -> Port Parameter: Work Mode = TCP Server.")
        sys.exit(1)
    return client


def _nombre_parametro_esclavo(client):
    """pymodbus cambio el nombre del parametro del esclavo entre versiones:
    'device_id' (3.10+), 'slave' (3.x anteriores) o 'unit' (2.x)."""
    params = inspect.signature(client.read_holding_registers).parameters
    if "device_id" in params:
        return "device_id"
    if "slave" in params:
        return "slave"
    return "unit"


def leer_bloque(client, addr, count, slave_id, intentos=2):
    """Lee `count` holding registers desde `addr`.

    Devuelve (registros, None) si va bien o (None, texto_error) si falla.
    Reintenta y reconecta una vez si el gateway cerro la conexion."""
    nombre = _nombre_parametro_esclavo(client)
    ultimo_error = None
    for _ in range(intentos):
        try:
            res = client.read_holding_registers(address=addr, count=count, **{nombre: slave_id})
            if res.isError():
                ultimo_error = "sin respuesta de la bateria (error Modbus)"
            elif len(res.registers) < count:
                ultimo_error = f"paquete incompleto ({len(res.registers)}/{count} registros)"
            else:
                return res.registers, None
        except Exception as e:
            ultimo_error = f"{type(e).__name__}: {e}"
            if not client.is_socket_open():
                client.close()
                time.sleep(0.5)
                client.connect()
        time.sleep(0.3)
    return None, ultimo_error


def con_signo(valor):
    """Interpreta un registro de 16 bits como entero con signo."""
    if valor is None:
        return None
    return valor - 65536 if valor > 32767 else valor
