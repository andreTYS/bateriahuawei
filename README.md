# Driver Huawei ESM ↔ Victron Cerbo GX

Driver no oficial que integra baterías de litio **Huawei ESM**
(**ESM-48150B1** y **ESM-48100B1**) con sistemas **Victron Energy**
(Cerbo GX / Venus OS). Huawei no ofrece comunicación nativa con Victron.

Desarrollado por **Moqueguasoft** para **Inversiones ICR S.R.L.** y en
funcionamiento en varias instalaciones reales.

## Qué hace

1. Lee la batería por **Modbus TCP** a través de un gateway RS485↔Ethernet.
2. Publica voltaje, corriente, potencia, SOC, SOH, temperatura y los límites
   de carga/descarga en el D-Bus de Venus OS, como una batería nativa
   (`com.victronenergy.battery.huawei_<instancia>`).
3. Permite elegirla como **Monitor de batería** y usar **DVCC**.
4. Protege por software: reduce los límites de carga ante sobrevoltaje y de
   descarga ante bajo voltaje, con histéresis.
5. **Fail-safe**: si pasan 5 minutos sin poder refrescar los límites,
   publica valores conservadores en vez de confiar en datos viejos.

## Arquitectura

```
[Batería Huawei ESM] --RS485 (COM_IN)--> [Gateway USR-IOT 304-SOCKA1]
                                                  |
                                           Modbus TCP (red local, puerto 8235)
                                                  |
                         +------------------------+------------------------+
                         |                                                 |
                 [Cerbo GX / Venus OS]                              [PC con Windows]
            driver/dbus-huawei-battery.py                    scripts-validacion/ (pruebas)
                         |
                   D-Bus → panel del Cerbo, VRM, DVCC
```

## Configuración estándar

| | Valor |
|---|---|
| Gateway: puerto serie | **9600 baudios, 8 bits, paridad NONE, 1 stop** |
| Gateway: Work Mode | **TCP Server**, puerto **8235** |
| Gateway: EDGE Gateway | **Modbus Simple Protocol Conversion** |
| Dirección Modbus de la batería | **214** |
| IP del gateway (instalación actual) | **192.168.1.17** |

## Inicio rápido

1. Configura el gateway según la tabla anterior.
2. **Prueba desde la PC:** pon la IP en `scripts-validacion/config.py` y
   ejecuta `python leer_bateria.py`.
3. **Instala en el Cerbo:** pon la IP en el bloque de configuración de
   `driver/dbus-huawei-battery.py`, súbelo y crea el servicio.

Guía completa paso a paso: [`docs/instalacion.md`](docs/instalacion.md).

## Contenido

| Archivo | Qué es |
|---|---|
| `driver/dbus-huawei-battery.py` | Driver principal, corre en el Cerbo GX |
| `driver/dbus-huawei-battery-multi.py` | Variante para varias baterías (un gateway por batería) |
| `driver/watchdog-gateway-huawei.py` | Opcional: registra caídas del gateway |
| `scripts-validacion/config.py` | **IP del gateway y dirección Modbus para las pruebas desde PC** |
| `scripts-validacion/escanear_direcciones.py` | Encuentra la dirección Modbus de la batería |
| `scripts-validacion/leer_bateria.py` | Lectura continua completa (mismos datos que el driver) |
| `scripts-validacion/leer_crudo.py` | Valores crudos, para validar la escala de corriente |
| `node-red/` | Alternativa sin gateway: cable RS485-USB + Node-RED, batería virtual en el Cerbo/VRM con DVCC |
| `docs/instalacion.md` | Instalación paso a paso |
| `docs/registros-modbus.md` | Mapa de registros Modbus y escalas |
| `docs/troubleshooting.md` | Problemas encontrados en campo y su solución |

## Dónde cambiar la IP

| Qué | Archivo | Línea |
|---|---|---|
| Driver del Cerbo | `driver/dbus-huawei-battery.py` | `GATEWAY_IP` (bloque de configuración) |
| Pruebas desde la PC | `scripts-validacion/config.py` | `GATEWAY_IP` |
| Varias baterías | `driver/dbus-huawei-battery-multi.py` | `gateway_ip` en la lista `BATERIAS` |
| Watchdog | `driver/watchdog-gateway-huawei.py` | `GATEWAY_IP` |

## Instalaciones

- **Uno** (primera instalación)
- **Icr 2 / Pizarro**
- **Obra 3 / Hostal la Chosita**

## Pendientes conocidos

- **Escala de corriente** (`CURRENT_SCALE = 0.01`): inferida, falta
  confirmarla con pinza amperimétrica (`scripts-validacion/leer_crudo.py`).
- **Bits de fallo/protección/advertencia** (`0x0046`, `0x0048`, `0x0049`):
  Huawei no los documenta; se publican en hexadecimal para correlacionarlos
  cuando ocurra una alarma.
- **Número de serie**: requiere escrituras Modbus de autenticación; no se
  implementó por seguridad (ver `docs/registros-modbus.md`).

## Licencia / uso

Desarrollo interno de Moqueguasoft para Inversiones ICR S.R.L. Driver no
oficial, sin respaldo de Huawei ni de Victron Energy. Úsalo bajo tu propio
criterio.
