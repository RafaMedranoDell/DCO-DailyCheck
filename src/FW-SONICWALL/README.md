# FW-SONICWALL Daily Check - Guía de usuario

Este módulo recoge información de estado y eventos de cortafuegos Dell SonicWall mediante la API REST `SonicOS` (`/api/sonicos`) y genera los reportes DC (resumen consolidado) y DCI (detalle por instancia).

> **Estado actual:**
> - `getinfo`: implementado.
> - `process`: implementado el procesamiento de puertos (`port_status.csv`), logs del sistema (`system_logs.csv`), logs de auditoría (`audit_logs.csv`) y el resumen del sistema (`system_summary.csv`). Los CSVs de threat y categorías están pendientes.
> - `reportDC`: implementado el resumen consolidado de firewalls.
> - `reportDCI`: implementadas las tablas de estado de puertos, logs del sistema y logs de auditoría; threat y categorías pendientes.

## Autenticación

- **Llamada**: `POST /api/sonicos/auth`
- **Mecanismo**: autenticación HTTP Basic (`Authorization: Basic ...`) con usuario y contraseña.
- **Notas**: la llamada `POST /auth` solo valida las credenciales y devuelve información del modelo, permisos de solo lectura (`read_only`) y privilegio. **No se envía cuerpo JSON**; el servidor la rechaza si se le pasa un cuerpo como `{"override": true}`.
- Antes de cualquier petición se valida el `certHash` del certificado del sistema (o se actualiza automáticamente si `auto_update_certs` está activo).

## Información que se recoge

### 1. Versión del sistema

- **Llamada**: `GET /api/sonicos/version`
- **JSON generado**: `version.json`
- **Qué obtiene**: `firmware_version`, `rom_version`, `safemode_version`, `serial_number`, `model`, `system_time`, `system_uptime`.
- **Para qué sirve**: identificar el modelo, firmware y tiempo de actividad del firewall.

### 2. Estado del sistema

- **Llamada**: `GET /api/sonicos/reporting/status/system`
- **JSON generado**: `system_status.json`
- **Qué obtiene**: `model`, `firewall_name`, `serial_number`, `firmware_version`, `system_time`, `up_time`, `peak_connections`, `current_connections`, `max_allowed_connections`, `connection_usage`, `restart_required`.
- **Para qué sirve**: resumen operativo del firewall y detección de necesidad de reinicio.

### 3. Estado de interfaces

- **Llamada**: `GET /api/sonicos/reporting/status/interfaces`
- **JSON generado**: `interfaces_status.json`
- **Qué obtiene**: lista de interfaces con `name`, `ip_address` y `link_status`.
- **Para qué sirve**: comprobar que las interfaces configuradas en `ports_up` estén levantadas.
- **Notas**:
  - Se normaliza el nombre base quitando la etiqueta entre paréntesis: `X0(LAN)` se trata como `X0`, `X1` como `X1`, `MGMT(MGMT)` como `MGMT`, `U0(WAN)` como `U0`.
  - El nombre original completo se conserva como `Display Name` en `port_status.csv` para que el reporte DCI muestre la interfaz con su etiqueta.
  - El orden en el CSV es natural: `X1`, `X2`, `X3`, ..., `X9`, `X10`, ..., `X21`, `X22` (no orden alfabético).
  - El estado `Up` se deduce de cualquier `link_status` distinto de `"No link"`.

### 4. Log de sistema

- **Llamada principal**: `GET /api/sonicos/export/log/csv` (export equivalente al botón `Export` de `MONITOR > Logs > System Logs`).
- **Fallback**: si el export no está disponible, se usa `GET /api/sonicos/reporting/log/view`.
- **JSON generado**: `system_logs.json`
- **Qué obtiene**: eventos del firewall. El CSV procesado (`system_logs.csv`) y la tabla DCI incluyen las columnas `Time`, `ID`, `Category`, `Priority` y `Message`. El JSON raw (`system_logs.json`) conserva todos los campos del export.
- **Para qué sirve**: visibilidad de eventos y, tras filtrar por categoría, generación del CSV `threat_logs.csv`.
- **Notas**:
  - `reporting/log/view` es una vista en tiempo real colapsada; por eso se prefiere el `export/log/csv`, que devuelve todas las filas visibles en la GUI.
  - En `process` se filtran los eventos anteriores a los últimos 3 días respecto al `system_time` del firewall y se ordenan de más reciente a más antiguo.

### 5. Categorías de log

- **Llamada**: `GET /api/sonicos/reporting/log/categories`
- **JSON generado**: `log_categories.json`
- **Qué obtiene**: resumen de categorías de log con `name`, `id`, `level`, `event_count`, `priority`.
- **Para qué sirve**: panorama rápido de qué tipos de eventos se han registrado.

### 6. Log de auditoría

- **Llamada**: `GET /api/sonicos/log/audit/view`
- **JSON generado**: `audit_logs.json`
- **Qué obtiene**: registros de auditoría (esquema dependiente del firmware; se completará tras validar con un dispositivo real).
- **Para qué sirve**: trazabilidad de cambios administrativos.

---

## Report DC (resumen consolidado)

El report DC incluye una tabla llamada **Firewalls**. Cada columna es una instancia FW-SONICWALL y cada fila un aspecto del estado general. Los valores de estado (`OK`, `Warning`, `Critical`, `n/a`, `Yes`/`No`) se colorean automáticamente.

| Fila | Significado | Valor / Condición |
| --- | --- | --- |
| **Firewall Name** | Nombre del firewall. | Siempre que haya datos. |
| **Serial Number** | Número de serie del firewall. | Siempre que haya datos. |
| **Firmware Version** | Versión de SonicOS. | Siempre que haya datos. |
| **Uptime** | Tiempo de actividad. | Siempre que haya datos. |
| **Restart Required** | Indica si se requiere reinicio. | `Yes` si `restart_required` es `true`; `No` en caso contrario. |
| **Ports** | Estado de las interfaces configuradas en `ports_up`. | `Critical` si interfaz esperada `Up` está `Down`; `Warning` si esperada `Down` está `Up`; `OK` si coinciden; `n/a` sin datos. |
| **System Logs** | Severidad más alta de los logs del sistema. | `Critical` si hay log `Error` en últimos 3 días; `Warning` si `Alert`/`Warning`; `OK` si solo `Information`/`Notice`/`Debug`; `n/a` sin logs. |
| **Audit Logs** | Severidad más alta de los logs de auditoría. | `Critical` si alguna entrada reciente (7 días) falló; `Warning` si hay entradas exitosas recientes; `OK` si no hay entradas; `n/a` sin datos. |

## Report DCI (detalle por instancia)

Para cada cortafuegos se generan tablas detalladas, solo cuando hay contenido relevante:

- **Port Status** (implementado): interfaces cuyo estado real no coincida con el esperado según `ports_up`. Se colorea en rojo la fila si una interfaz esperada arriba está abajo, y en amarillo si una interfaz esperada abajo está arriba.
- **System Logs** (implementado): eventos del sistema exportados desde `MONITOR > Logs > System Logs` y filtrados a los últimos 3 días, coloreados por prioridad (`Error` rojo, `Alert`/`Warning` amarillo, `Information`/`Notice`/`Debug` verde).
- **Threat Logs** (pendiente): eventos filtrados por categorías de amenaza.
- **Audit Logs** (implementado): registros de auditoría de los últimos 7 días (relativos al `system_time` del firewall); filas en verde para `Succeeded` y rojo para cualquier otro estado. En `systemSummary.csv` se marca `Warning` si hay eventos recientes y `Critical` si alguno falló.
- **Log Categories** (pendiente): categorías con contadores relevantes.

---

## Ficheros generados

### JSON (información recogida)

- `version.json`
- `system_status.json`
- `interfaces_status.json`
- `system_logs.json`
- `log_categories.json`
- `audit_logs.json`

### CSV (procesados)

- `system_summary.csv` (implementado)
- `port_status.csv` (implementado)
- `system_logs.csv` (implementado)
- `threat_logs.csv` (pendiente)
- `audit_logs.csv` (implementado): eventos de auditoría de los últimos 7 días.
- `log_categories.csv` (pendiente)

---

## Configuración

Ejemplo de instancia en `config_encrypted.json` (se gestiona con `config_tool.py`):

```json
{
    "hostname": "172.28.1.71",
    "username": "DCOoper",
    "alias": "FW-Secondary",
    "encrypted_password": "...",
    "certHash": "...",
    "info": {
        "ports_up": ["X0", "X1", "X3"]
    }
}
```

- `api_port`: puerto de la API SonicOS; por defecto `443`.
- `certHash`: hash SHA-256 del certificado TLS del firewall. Se puede obtener/actualizar con `python src/config_tool.py --certs update`.
- `info.ports_up`: lista con los nombres base de las interfaces que deben estar `up`. Formatos aceptados:
  - `X<n>` (p. ej. `X0`, `X22`) o `X0(LAN)`
  - `U<n>` (p. ej. `U0`) o `U0(WAN)`
  - `MGMT` o `MGMT(MGMT)`
- `config_tool.py --modify FW-SONICWALL/<hostname>` rechazará cualquier otra cosa (`pepito`, `J34 4`, `R44`, etc.).

---

## Notas

- La autenticación se realiza con `requests.Session()` usando `session.auth = (username, password)`; cada petición incluye la cabecera `Authorization: Basic ...`.
- Se desactiva la verificación SSL (`verify=False`) y se valida el certificado por su hash.
- Después de la recolección se cierra la sesión con `DELETE /api/sonicos/auth`.
- Los campos `authentication_code` y `registration_code` devueltos por `reporting/status/system` se redactan antes de guardar `system_status.json` y antes de procesarlos, para evitar almacenar datos sensibles de licenciamiento.
- El soporte para 2FA / bearer tokens queda fuera del alcance inicial.
