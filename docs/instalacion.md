# Guía de instalación

Pasos para poner en marcha la integración en una instalación nueva.

## 1. Conexión física

```
[Batería Huawei ESM] --RS485 (puerto COM_IN)--> [Gateway USR-IOT 304-SOCKA1] --red--> [Router/Switch]
                                                                                        ├── PC (pruebas)
                                                                                        └── Cerbo GX (driver)
```

- Batería Huawei **ESM-48150B1** o **ESM-48100B1**: el cable RS485 va al
  puerto **COM_IN** (no COM_OUT).
- Gateway RS485↔Ethernet probado: **USR-IOT 304-SOCKA1**.
- PC, gateway y Cerbo deben estar **en la misma red**.
- Si el Cerbo tiene cable Ethernet y WiFi activos en la misma subred, deja
  solo la interfaz que vayas a usar (ver `troubleshooting.md`).

## 2. Configuración estándar del gateway

Entra a `http://<ip-del-gateway>` desde el navegador de la PC.

**Port Parameter** (valores originales del equipo, estándar para todas las
instalaciones):

| Campo | Valor |
|---|---|
| Baud Rate | `9600` |
| Data Size | `8` bit |
| Parity | `NONE` |
| Stop Bits | `1` bit |
| Local Port Number | `8235` |
| Remote Port Number | `8234` (no se usa) |
| Work Mode | `TCP Server` |
| Client Overrun Mechanism | `KICK` |
| Client Access Quantity | `4` |

**EDGE Gateway**: modo **"Modbus Simple Protocol Conversion"** (no
"Transparente").

Después de guardar, reinicia el gateway desde **Module Management → Restart**.
Tras un corte de energía, vuelve a revisar que los valores sigan así.

## 3. Probar la batería desde la PC (Windows)

Antes de tocar el Cerbo, confirma desde la PC que la batería responde.

1. Instala **Python 3** desde python.org y marca **"Add Python to PATH"**.
2. En PowerShell:
   ```powershell
   pip install pymodbus==3.6.9
   ```
3. Edita `scripts-validacion\config.py` con la IP del gateway:
   ```python
   GATEWAY_IP = "192.168.1.17"
   GATEWAY_PORT = 8235
   SLAVE_ID = 214
   ```
4. Ejecuta:
   ```powershell
   cd scripts-validacion
   python escanear_direcciones.py   # confirma la direccion Modbus (214)
   python leer_bateria.py           # lectura continua, Ctrl+C para salir
   ```

Si ves voltaje (≈ 48–54 V), SOC y límites con valores lógicos, la
comunicación funciona y puedes seguir con el Cerbo.

## 4. Acceso SSH al Cerbo

1. En el Cerbo: **Ajustes → General**, subir el *Access Level* a
   *Superuser* y activar **SSH en LAN**.
2. Anota la IP del Cerbo. Se recomienda ponerle **IP manual** (Ajustes →
   Conectividad) para que no cambie.
3. Desde PowerShell (Windows 10/11 ya trae `ssh` y `scp`):
   ```powershell
   ssh root@<ip-del-cerbo>
   ```

Usa SSH directo por la red local; el túnel remoto de Victron suele estar
bloqueado por firewalls.

## 5. Configurar y subir el driver

Edita el bloque de configuración al inicio de `driver/dbus-huawei-battery.py`:

```python
GATEWAY_IP = "192.168.1.17"      # IP del gateway
GATEWAY_PORT = 8235
SLAVE_ID = 214
DEVICE_INSTANCE = 42             # unico por bateria en el mismo Cerbo
```

Súbelo desde PowerShell, en la carpeta del repositorio:

```powershell
ssh root@<ip-del-cerbo> "mkdir -p /data/dbus-huawei-battery/service/log"
scp driver\dbus-huawei-battery.py root@<ip-del-cerbo>:/data/dbus-huawei-battery/
```

## 6. Instalar pymodbus y crear el servicio en el Cerbo

Conectado por SSH al Cerbo, pega este bloque completo:

```bash
# pymodbus (Venus OS no trae pip)
cd /tmp
curl -LO https://files.pythonhosted.org/packages/source/p/pymodbus/pymodbus-3.6.9.tar.gz
tar xzf pymodbus-3.6.9.tar.gz
SP=$(python3 -c "import site; print(site.getsitepackages()[0])")
cp -r pymodbus-3.6.9/pymodbus "$SP"/

# servicio (daemontools)
D=/data/dbus-huawei-battery
chmod +x $D/dbus-huawei-battery.py
printf '#!/bin/sh\nexec python3 %s/dbus-huawei-battery.py\n' $D > $D/service/run
printf '#!/bin/sh\nexec multilog t s25000 n4 %s/log\n' $D > $D/service/log/run
chmod +x $D/service/run $D/service/log/run
ln -s $D/service /service/dbus-huawei-battery

# arranque automatico tras reinicios
[ -f /data/rc.local ] || echo '#!/bin/sh' > /data/rc.local
grep -q dbus-huawei-battery /data/rc.local || echo "ln -s $D/service /service/dbus-huawei-battery" >> /data/rc.local
chmod +x /data/rc.local

sleep 5; svstat /service/dbus-huawei-battery
```

Debe mostrar `up (pid ...)`.

Si el Cerbo no tiene internet, descarga `pymodbus-3.6.9.tar.gz` en la PC,
súbelo con `scp` a `/tmp` del Cerbo y ejecuta el bloque sin la línea `curl`.

## 7. Configurar el Cerbo

1. **Ajustes → Configuración del sistema → Monitor de batería** →
   seleccionar "Huawei ESM-48150B1". Sin este paso el panel sigue mostrando
   los datos calculados por el MultiPlus.
2. **Ajustes → Configuración del sistema → Control de carga (DVCC)** →
   activar, y desactivar "Limitar la tensión de carga de la batería
   gestionada" para que DVCC use el valor dinámico del driver.

## 8. Validar

```bash
dbus -y com.victronenergy.battery.huawei_42 /Soc GetValue
dbus -y com.victronenergy.battery.huawei_42 /CustomInfo/UltimaLecturaOk GetValue
dbus -y com.victronenergy.battery.huawei_42 /CustomInfo/SegundosDesdeUltimaLectura GetValue
tail -f /data/dbus-huawei-battery/log/current | tai64nlocal
```

`SegundosDesdeUltimaLectura` debe quedarse por debajo de ~10. Si crece sin
parar, el driver no está pudiendo leer la batería (ver `troubleshooting.md`).

## Actualizar el driver

```powershell
scp driver\dbus-huawei-battery.py root@<ip-del-cerbo>:/data/dbus-huawei-battery/
ssh root@<ip-del-cerbo> "svc -t /service/dbus-huawei-battery"
```

## Varias baterías (opcional)

Usa `driver/dbus-huawei-battery-multi.py`: una entrada en la lista
`BATERIAS` por batería, cada una con su propio gateway y un
`device_instance` distinto. Se instala igual que arriba, pero en
`/data/dbus-huawei-battery-multi/` y con el servicio
`/service/dbus-huawei-battery-multi`. No lo corras a la vez que el driver de
una batería con el mismo `device_instance`.

## Watchdog del gateway (opcional)

`driver/watchdog-gateway-huawei.py` registra en el log cuándo el gateway
deja de aceptar conexiones. Ajusta `GATEWAY_IP` y se instala como otro
servicio:

```bash
D=/data/watchdog-gateway-huawei
mkdir -p $D/service/log
# (subir watchdog-gateway-huawei.py a $D con scp)
chmod +x $D/watchdog-gateway-huawei.py
printf '#!/bin/sh\nexec python3 %s/watchdog-gateway-huawei.py\n' $D > $D/service/run
printf '#!/bin/sh\nexec multilog t s25000 n4 %s/log\n' $D > $D/service/log/run
chmod +x $D/service/run $D/service/log/run
ln -s $D/service /service/watchdog-gateway-huawei
grep -q watchdog-gateway-huawei /data/rc.local || echo "ln -s $D/service /service/watchdog-gateway-huawei" >> /data/rc.local
```

## Desinstalación

```bash
svc -d /service/dbus-huawei-battery
rm /service/dbus-huawei-battery
sed -i '/dbus-huawei-battery/d' /data/rc.local
rm -rf /data/dbus-huawei-battery
```

Y en el Cerbo, volver a elegir el Monitor de batería original en
Ajustes → Configuración del sistema.
