# Lectura directa por RS485-USB con Node-RED (sin gateway ni router)

Alternativa al gateway USR-IOT: la batería se conecta **directo al Cerbo GX**
con el cable **Victron RS485 to USB**, y Node-RED la lee por **Modbus RTU**.

```
[Batería Huawei ESM]  RJ45 COM_IN ──RS485 A/B──  [Cable Victron RS485-USB]  ──USB──  [Cerbo GX]
                                                                                      Node-RED
```

> **Importante:** este flujo **lee y muestra** los datos en Node-RED. No
> registra la batería como "Monitor de batería" ni le da a DVCC los límites
> de carga/descarga ni las protecciones del driver Python. Para eso usa el
> driver de `driver/` (ver la sección "Alternativa recomendada" al final).

## 1. Cable

Sirve cualquier **cable conversor USB ↔ RS485** (chip FTDI, CH340 o CP210x).
Hay dos casos:

- **Conversor que ya trae RJ45 para la batería:** se enchufa directo al
  puerto **COM_IN** de la batería y al USB del Cerbo. No hay que cablear
  nada, siempre que el RJ45 del conversor tenga A/B en los mismos pines que
  el puerto de la batería (revisa ambos manuales).
- **Cable Victron "RS485 to USB interface"** (extremo de cables sueltos):
  cablear según la tabla de abajo.

**No sirve el cable VE.Direct-USB**: ese es TTL, no RS485.

| Color del cable Victron | Señal | Va a la batería |
|---|---|---|
| Naranja | Data+ (A) | RS485 A (+) del RJ45 |
| Amarillo | Data- (B) | RS485 B (-) del RJ45 |
| Negro | GND | GND del RJ45, si el puerto lo tiene |
| Rojo | +5 V | **No conectar** (aislar con cinta) |
| Marrón + Verde | Resistencia de terminación 120 Ω | Unirlos solo si el cable es largo o hay ruido |

- Usa el puerto **COM_IN** de la batería, igual que con el gateway.
- **Qué pin del RJ45 es A y cuál es B** viene en la tabla "COM port" del
  manual de la batería. El repositorio no lo tiene confirmado.
- Si no responde, intercambia naranja y amarillo: invertir A/B no daña
  nada, solo impide la comunicación.

Parámetros serie: **9600 baudios, 8 bits, paridad NONE, 1 stop**. La
dirección Modbus es **214**.

## 2. Liberar el puerto USB en Venus OS

Venus OS toma automáticamente cualquier adaptador USB-serie conectado
(serial-starter) y lo usa para buscar sus propios equipos. Hay que indicarle
que **ignore** este cable o chocará con Node-RED.

Por SSH en el Cerbo, con el cable conectado:

```bash
# 1. Ver el numero de serie del cable
udevadm info --query=property --name=/dev/ttyUSB0 | grep ID_SERIAL_SHORT

# 2. Anadir la regla (cambia XXXXXXXX por el valor del paso 1)
echo 'ACTION=="add", ENV{ID_BUS}=="usb", ENV{ID_SERIAL_SHORT}=="XXXXXXXX", ENV{VE_SERVICE}="ignore"' >> /etc/udev/rules.d/serial-starter.rules

# 3. Reiniciar
reboot
```

Esta regla **se pierde con cada actualización de firmware** del Cerbo, así
que hay que volver a aplicarla después de actualizar.

Para que el nombre del puerto no cambie si hay más USB conectados, usa la
ruta fija en vez de `/dev/ttyUSB0`:

```bash
ls /dev/serial/by-id/
# ej. /dev/serial/by-id/usb-FTDI_..._XXXXXXXX-if00-port0
```

## 3. Activar Node-RED en el Cerbo

1. **Ajustes → Firmware → Actualizaciones en línea → Tipo de imagen: Large**,
   y actualiza.
2. **Ajustes → Venus OS Large features → Node-RED: Activado**.
3. Abre `https://<ip-del-cerbo>:1881` desde la PC.
4. Si no aparecen los nodos **modbus**, instálalos desde **Menú → Manage
   palette → Install → `node-red-contrib-modbus`**.

## 4. Importar el flujo

1. En Node-RED: **Menú → Import** → pega el contenido de
   `flow-huawei-rs485.json` → **Import**.
2. Doble clic en cualquier nodo de lectura → lápiz junto a **Server
   "Huawei RS485"** → revisa:
   - **Serial port:** `/dev/ttyUSB0` o la ruta `/dev/serial/by-id/...`
   - **Baud rate** 9600, **Data bits** 8, **Stop bits** 1, **Parity** none
   - **Unit-Id:** 214
3. **Deploy**.

El nodo "Decodificar" muestra debajo voltaje, SOC y corriente. En la
pestaña de depuración (icono del bicho) se ven todos los datos cada 3
segundos:

```json
{ "voltaje": 52.1, "corriente": -12.5, "potencia": -651, "soc": 78, "soh": 99,
  "temperatura": 27, "limite_descarga": 100, "limite_carga": 75,
  "fallos": "0x0000", "protecciones": "0x0000", "advertencias": "0x0000" }
```

Los registros y escalas son los mismos que usa el driver Python (ver
`docs/registros-modbus.md`).

## Capturas

Flujo funcionando, con los datos en la pestaña de depuración:

![Flujo y datos](capturas/1-flujo-y-datos.png)

Nodo de conexión "Huawei RS485" (puerto serie, 9600 8N1, Unit-Id 214):

![Configuracion del puerto serie](capturas/2-configuracion-puerto-serie.png)

Nodo de lectura (FC3, dirección 0, 6 registros cada 3 s):

![Nodo de lectura](capturas/3-nodo-lectura.png)

Las capturas se tomaron con una batería simulada en un puerto serie
virtual; los valores son de ejemplo.

## Alternativa recomendada para usarla como batería del sistema

Si además de leerla quieres que el Cerbo la use como **Monitor de batería**
con **DVCC** y las protecciones de sobrevoltaje/bajo voltaje y fail-safe,
lo indicado es el driver Python (`driver/dbus-huawei-battery.py`) leyendo
por el mismo cable USB en vez de por el gateway.

El cable USB no puede usarse a la vez desde Node-RED y desde el driver:
elige uno de los dos.
