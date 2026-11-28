"""
Configuracion comun de los scripts de prueba desde la PC.

UNICO archivo que hay que editar para probar otra instalacion.
"""

GATEWAY_IP = "192.168.1.17"   # IP del gateway RS485<->Ethernet
GATEWAY_PORT = 8235           # "Local Port Number" del gateway
SLAVE_ID = 214                # direccion Modbus de la bateria (ver escanear_direcciones.py)
TIMEOUT_S = 3                 # timeout de cada peticion Modbus
