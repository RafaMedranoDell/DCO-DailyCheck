# 📖 Manual de Uso: DCO DailyCheck Automation

**Versión documentada:** v1.19.1

Bienvenidos a la herramienta de Automatización de Validaciones Diarias (DailyChecks). Esta herramienta consta de dos scripts principales:
1. **`config_tool.py`**: Utilizado para configurar y gestionar el inventario de sistemas y contraseñas.
2. **`DCO-DailyCheck.py`**: El motor principal que extrae la información, procesa los datos y genera los reportes ejecutivos.

---

## 🏗️ 1. Arquitectura y Fases del Script

El script principal funciona ejecutando de forma secuencial **4 fases independientes** para cada módulo. Conocerlas es clave para entender cómo actúan los scripts:

1. **`getinfo`**: Se conecta a las APIs/CLI de todos los sistemas definidos, solicita todos los datos crudos (en formato JSON) para volcarlos localmente.
2. **`process`**: Mastica todos los JSONs raw descargados, aplica filtros (ej. calcula tiempos, elimina alertas irrelevantes) y convierte la información consolidada a tablas limpias (CSV).
3. **`reportDC`**: Genera el **Reporte Ejecutivo (Daily Check - DC)**. Muestra información unificada de alto nivel cruzando los CSV de todas las máquinas en un formato fácil de leer (Ideal para presentar al cliente).
4. **`reportDCI`**: Genera el **Reporte de Investigación (Daily Check Investigation - DCI)**. Ofrece tablas exclusivas e individuales por sistema o instancia indicando *solo* qué elementos están fallando o en riesgo (Ideal para el equipo de Operaciones).

### 🔎 ¿Qué información extrae cada módulo?

La herramienta interactúa con diferentes tecnologías del datacenter. Aquí un resumen general de lo que se plasma en los reportes de cada módulo:

*   🔒 **PowerProtect Cyber Recovery (PPCR) / CyberSense**: Estado del sistema, alertas, detalles de políticas (tiempos y bloqueos), estatus de las copias asiladas, resultados de indexación de CyberSense y licenciamiento.
*   🛡️ **Data Domain (DD)**: Capacidad activa, cloud y combinada, estatus de las réplicas establecidas, operatividad del filesystem general y limpieza.
*   💾 **PowerProtect Data Manager (PPDM)**: Estado de la salud general del sistema, tasa de éxito y resumen de inventario y trabajos de protección agrupados por categoría.
*   📦 **Elastic Cloud Storage (ECS)**: Capacidad total asignada y libre, estatus e integridad de todos los discos y de todos los nodos que componen el virtual data center.
*   🖥️ **vSphere (VC) / ESX Standalone**: Operatividad de clústers/hosts de cómputo desglosada (conexión, VMs apagadas inusualmente, ocupación del datastore y alarmas críticas y de licencia mapeadas en vCenter).
*   🌐 **Networking OS10**: Temperaturas, estatus funcional de cada boca frente a la expectativa, ventiladores, fuentes de poder y alarmas de switches físicos troncales.
*   🧱 **SonicWall Firewalls (FW-SONICWALL)**: Modelo, firmware, serial, uptime, interfaz WAN primaria, estado de interfaces frente a `ports_up`, logs del sistema de los últimos 3 días y auditoría de los últimos 7 días.
*   ⚙️ **Server / iDRAC**: Chequeo nativo del hardware base: estatus del chasis, procesadores, RAM, log de controladora de vida útil (LifeCycle) y el FaultList a nivel de servidor plano.

---

## 2. Requisitos

### 2.1 Requisitos Generales

- Python 3 compatible (se recomienda el WinPython portable documentado en el repositorio).
- Librerías: `pandas`, `requests`, `pytz` (incluidas en el entorno/portable).
- Ejecutar el script desde el directorio `src/`.
- Configuración inicial realizada con `python config_tool.py --init`.
- Conectividad IP a todos los sistemas configurados.
- Permisos de escritura en `src/files/` (JSON, CSV, logs e informes HTML).

### 2.2 Requisitos del Módulo OS10

- Switches Dell OS10 con RESTCONF habilitado.
- Puerto API accesible (por defecto 443).
- Usuario/contraseña con permisos de lectura sobre los modelos YANG:
  - `dell-system:system`
  - `dell-alarm:alarm-info`
  - `dell-equipment:system`
  - `ietf-interfaces:interfaces-state`
- Hash del certificado TLS configurado en `config_encrypted.json` o `auto_update_certs` habilitado.
- Lista `ports_up` en `config_encrypted.json` para evaluar el estado esperado de cada puerto.

### 2.3 Requisitos del Módulo FW-SONICWALL

- Firewalls SonicWall con la API SonicOS (`/api/sonicos`) habilitada.
- Puerto API accesible (por defecto 443).
- Usuario/contraseña con permisos de lectura sobre los endpoints de reporting y auditoría.
- Hash del certificado TLS configurado en `config_encrypted.json` o `auto_update_certs` habilitado.
- Lista `info.ports_up` en `config_encrypted.json` para evaluar el estado esperado de cada interfaz (`X0`, `X1`, `U0`, `MGMT`, etc.; también se aceptan nombres con etiqueta como `X0(LAN)`).

## 3. Módulos

### 3.1 Módulo OS10

#### 3.1.1 Endpoints y ficheros generados

| Endpoint RESTCONF | JSON generado | CSV generado | Descripción |
|---|---|---|---|
| `dell-system:system` | — | — | Comprobación de conectividad; no se persiste. |
| `dell-alarm:alarm-info` | `alarm-summary.json`, `event-history.json`, `active-alarms.json` | `eventHistory.csv`, `activeAlarms.csv` | Alarmas y eventos del switch. `eventHistory` solo incluye eventos de los últimos 7 días. |
| `dell-equipment:system` | `equipment.json` | `powersuplies.csv`, `fans.csv` | Estado de unidades, fuentes de alimentación y ventiladores. |
| `ietf-interfaces:interfaces-state` | `interfaces_state.json` | `port_status.csv` | Estado operacional de interfaces físicas Ethernet. |

#### 3.1.2 Contenido de los reportes

| Reporte | Tabla / Sección | Contenido | Condición |
|---|---|---|---|
| DC | **Switches** | Resumen por instancia:<br>- **Unit State**: `OK` si todas las unidades están `up`; `Critical` si alguna no lo está; `N/A` sin datos.<br>- **Ports**: `Critical` si un puerto esperado `Up` está `Down`; `Warning` si un puerto esperado `Down` está `Up`; `OK` si coinciden; `n/a` si no hay `ports_up` configurados; `N/A` sin datos de interfaces.<br>- **Alarms**: severidad más alta entre `Critical`, `Major`, `Minor`, `Warning` según el resumen de alarmas activas; `OK` si no hay alarmas; `N/A` sin datos.<br>- **Events**: severidad más alta entre `Critical`, `Major`, `Minor`, `Warning` de eventos de los últimos 7 días; `OK` si no hay eventos; `N/A` sin datos. | Siempre que haya datos |
| DCI | **Power Supplies** | Estado de todas las fuentes de alimentación | Solo si alguna no está `up` |
| DCI | **Fans** | Estado de todos los ventiladores | Solo si alguno no está `up` |
| DCI | **Port Status** | Puertos con `Status` distinto a `Expected Status` | Solo cuando hay un mismatch |
| DCI | **Events History** | Eventos `raised`/`cleared` de los últimos 7 días | Si hay eventos |
| DCI | **Active Alarms** | Alarmas activas con severidad, origen y descripción | Si hay alarmas activas |

### 3.2 Módulo FW-SONICWALL

#### 3.2.1 Endpoints y ficheros generados

| Endpoint SonicOS | JSON generado | CSV generado | Descripción |
|---|---|---|---|
| `GET /api/sonicos/version` | `version.json` | `system_summary.csv` | Versión de firmware, modelo, número de serie y `system_time`. |
| `GET /api/sonicos/reporting/status/system` | `system_status.json` | `system_summary.csv` | Nombre del firewall, uptime, WAN primaria, reinicio requerido. Los campos `authentication_code` y `registration_code` se redactan antes de guardar. |
| `GET /api/sonicos/reporting/status/interfaces` | `interfaces_status.json` | `port_status.csv` | Estado operacional de las interfaces. |
| `GET /api/sonicos/export/log/csv` (fallback: `reporting/log/view`) | `system_logs.json` | `system_logs.csv` | Eventos del sistema. Se obtiene el CSV equivalente al export de `MONITOR > Logs > System Logs` (`GET /api/sonicos/export/log/csv`); si falla, se usa `GET /api/sonicos/reporting/log/view` como fallback. Se filtran los últimos 3 días respecto al `system_time` del firewall. |
| `GET /api/sonicos/log/audit/view` | `audit_logs.json` | `audit_logs.csv` | Cambios administrativos; solo se procesan los del último 7 días respecto al `system_time` del firewall. |

#### 3.2.2 Contenido de los reportes

| Reporte | Tabla / Sección | Contenido | Condición |
|---|---|---|---|
| DC | **Firewalls** | Resumen por instancia:<br>- **Firewall Name**: nombre del firewall.<br>- **Serial Number**: número de serie.<br>- **Firmware Version**: versión de SonicOS.<br>- **Uptime**: tiempo de actividad.<br>- **Restart Required**: `Yes` si `restart_required` es `true`; `No` en caso contrario.<br>- **Ports**: `Critical` si una interfaz esperada `Up` está `Down`; `Warning` si una interfaz esperada `Down` está `Up`; `OK` si coinciden; `n/a` sin datos.<br>- **System Logs**: `Critical` si hay algún log con `Priority == "Error"` en los últimos 3 días; `Warning` si hay `Alert`/`Warning`; `OK` si solo `Information`/`Notice`/`Debug`; `n/a` sin logs recientes.<br>- **Audit Logs**: `Critical` si alguna entrada reciente (últimos 7 días) tiene `Status != "Succeeded"`; `Warning` si hay entradas recientes y todas son `Succeeded`; `OK` si no hay entradas recientes; `n/a` sin datos. | Siempre que haya datos |
| DCI | **Port Status** | Interfaces con `Status` distinto a `Expected Status` | Solo cuando hay un mismatch |
| DCI | **System Logs** | Eventos del sistema exportados desde `MONITOR > Logs > System Logs`, filtrados a los últimos 3 días, ordenados de más reciente a más antiguo y mostrando solo las columnas `Time`, `ID`, `Category`, `Priority` y `Message`; coloreados por prioridad (`Error`, `Alert`, `Warning`, `Information`, etc.) | Si hay eventos |
| DCI | **Audit Logs** | Cambios administrativos recientes (`Succeeded` u otros estados) | Si hay eventos en los últimos 7 días |

## 🛠️ 4. Guía de Administración: `config_tool.py`

Esta utilidad centraliza la seguridad y los ficheros de configuración. Nunca edites a mano los archivos `.json` de configuración; utiliza siempre este script.

### 🌟 Inicialización y Configuración Global

*   **1. Primera ejecución / Inicializar el sistema**
    Crea la base limpia de configuración partiendo de las plantillas del repositorio:
    ```bash
    python src/config_tool.py --init
    ```
*   **2. Configurar opciones globales interactivamente**
    Un asistente preguntará por parámetros generales (paths, puertos por defecto, información del cliente y correos asociados para el envío):
    ```bash
    python src/config_tool.py --interactive
    ```

### ➕ Gestión de Sistemas e Instancias

Puedes añadir múltiples sistemas gestionando sus credenciales de manera encriptada. El script preguntará de forma interactiva por **Alias**, **Usuario** y **Contraseña** (que nunca será visible).

*   **Listar inventario actual** (Mostrará los hostnames, y si disponen de Alias, aparecerá junto a ellos):
    ```bash
    python src/config_tool.py --list
    ```
*   **Añadir un sistema** (Formato: `MODULO/IpOHostname`):
    ```bash
    python src/config_tool.py --add IDRAC/192.168.1.15
    python src/config_tool.py --add DD/dd01.mipais.local
    ```
*   **Modificar credenciales o el Alias** de un sistema existente. En la contraseña, pulsar `Enter` sin escribir nada conserva la actual:
    ```bash
    python src/config_tool.py --modify IDRAC/192.168.1.15
    ```
*   **Modificar los puertos esperados de un switch OS10** (`ports_up`). El comando muestra un menú interactivo para añadir, eliminar o editar la lista de puertos. Acepta `ethernetX/Y/Z`, `Eth X/Y/Z`, `eth X/Y/Z` y `phy-ethX/Y/Z`; todos se normalizan a `ethernetX/Y/Z`:
    ```bash
    python src/config_tool.py --modify OS10/172.28.1.102
    ```
*   **Modificar las interfaces esperadas de un firewall SonicWall** (`ports_up`). El editor acepta `X0`, `X0(LAN)`, `U0`, `U0(WAN)`, `MGMT`, `MGMT(MGMT)`, etc.; se guarda el nombre base (`X0`, `U0`, `MGMT`):
    ```bash
    python src/config_tool.py --modify FW-SONICWALL/172.28.1.71
    ```
*   **Eliminar un sistema**:
    ```bash
    python src/config_tool.py --remove IDRAC/192.168.1.15
    ```

### 🔐 Validación de Certificados TLS

La herramienta permite integrarse sobre HTTPS asegurado contra las APIs importando automáticamente la firma de los certificados:

*   Descargar y actualizar automáticamente los certificados en todos los sistemas configurados:
    ```bash
    python src/config_tool.py --certs update
    ```
*   Comprobar si los sistemas están respondiendo bien a su firma (ideal aplicarlo periódicamente o tras una actualización en la infraestructura central):
    ```bash
    python src/config_tool.py --certs check
    ```

---

## 🚀 5. Guía de Ejecución: `DCO-DailyCheck.py`

Este es el script que deben programar en los CRONs o disparar de forma manual para realizar el trabajo, generar los reportes en HTML y opcionalmente recibirlos en sus bandejas de entrada.

### Ejecución General Básica

Ejecutar todo (fases de getinfo a reportDC), barriendo absolutamente todos los sistemas configurados:
```bash
python src/DCO-DailyCheck.py
```

### Ejecuciones Avanzadas (Con Parámetros)

Puedes jugar con los parámetros (flags) para ajustar qué comportamiento quieres obtener:

* **1. Filtrar por módulo o inventario exacto (`-s` o `--scope`)**
  Solo sacar reporte de la tecnología vSphere:
  ```bash
  python src/DCO-DailyCheck.py -s VC
  ```
  O de una IP en específico:
  ```bash
  python src/DCO-DailyCheck.py -s IDRAC/192.168.1.15
  ```

* **2. Ejecutar fases parciales del script (`-p` o `--phase`)**
  A veces ya hemos descargado (`getinfo`) toda la inmensa cantidad de datos a disco y solo queremos aplicar filtros y regenerar el `.html`:
  ```bash
  python src/DCO-DailyCheck.py -p process reportDC reportDCI
  ```

* **3. Modificar alcance de revisiones históricas (`--last`)**
  Por defecto el script revisa un diferencial de métricas de las últimas 24 horas (u 72h si es lunes). Si tuvimos algún día sin operar, podemos forzar mirar más atrás en el tiempo:
  ```bash
  python src/DCO-DailyCheck.py --last 48h
  python src/DCO-DailyCheck.py --last 3d
  ```

* **4. Forzar Envío de Correo (`--email`) y estilos (`--numbers`)**
  Desencadena el plan de envío por SMTP a los correos definidos en el `config_tool.py`. Al tiempo, agrega el índice numerado jerárquicamente a los encabezados del propio cuerpo.
  ```bash
  python src/DCO-DailyCheck.py --numbers --email
  ```

* **5. Modo Diagnóstico (Troubleshooting) (`--loglevel debug`)**
  Si el log general (`info`) devuelve advertencias porque alguna API/SO no conectó, elevar la verbosidad permite ver los requests e inspeccionar por qué falla.
  ```bash
  python src/DCO-DailyCheck.py --loglevel debug
  ```

* **6. Comprobar Versión y Modificaciones (`--changelog`)**
  Obtiene la visual de control de versiones y los cambios sin procesar los sistemas.
  ```bash
  python src/DCO-DailyCheck.py --changelog
  ```
