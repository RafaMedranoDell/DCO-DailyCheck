# OS10 Daily Check - Guía de usuario

Este módulo recoge información de los switches Dell OS10 mediante su API RESTCONF y genera dos informes: un resumen consolidado (DC) y un informe detallado por switch (DCI).

## Información que se recoge del switch

El módulo se conecta a cada switch configurado y consulta cuatro fuentes de datos.

### 1. Información básica del switch

- **Llamada**: `dell-system:system`
- **Qué obtiene**: datos generales del switch, como nombre, versión de software, etc.
- **Para qué sirve**: verificar que la conexión funciona correctamente antes de pedir el resto de información.

### 2. Alarmas y eventos

- **Llamada**: `dell-alarm:alarm-info`
- **Qué obtiene**:
  - **Resumen de alarmas (`alarm-summary`)**: contadores de alarmas por severidad (Crítica, Mayor, Menor, Advertencia, Informativa). Se excluyen los contadores de reconocidas y totales porque no indican un problema actual.
  - **Alarmas activas (`active-alarms`)**: lista detallada de las alarmas que están activas en este momento, con severidad, origen, descripción, hora de aparición y si han sido reconocidas.
  - **Historial de eventos (`event-history`)**: lista de eventos que se han producido en el switch, con severidad, fecha y descripción.

### 3. Estado del hardware

- **Llamada**: `dell-equipment:system`
- **Qué obtiene**:
  - Estado de las unidades del switch (apiladas o independientes).
  - Estado de las fuentes de alimentación.
  - Estado de los ventiladores, tanto los de las fuentes como los de los fan-trays.

### 4. Estado de los puertos

- **Llamada**: `ietf-interfaces:interfaces-state`
- **Qué obtiene**: para cada interfaz física del switch, su `admin-status` y `oper-status` (up/down) y la descripción (`dell-ethernet:description`) si existe.
- **Formato canónico**: el nombre de puerto se normaliza a `ethernet1/1/X`.
- **Formatos aceptados**: la configuración `ports_up` puede usar cualquiera de estas formas, que se convierten internamente a `ethernet1/1/X`:
  - `ethernet1/1/1` (formato API)
  - `Eth 1/1/1` o `eth 1/1/1` (formato CLI)
  - `phy-eth1/1/1` (formato antiguo, mantenido por compatibilidad)
- **Breakout**: los sub-puertos `ethernet1/1/24:1` se agrupan bajo el puerto base `ethernet1/1/24`.
- **Filtrado**: se ignoran VLANs (`l2vlan`), LAGs (`ieee8023adLag`) y otros tipos de interfaz; solo se procesan las físicas (`iana-if-type:ethernetCsmacd`).
- **Configuración de `ports_up`**: usa `python src/config_tool.py --modify OS10/<hostname>`. El menú interactivo valida, normaliza y ordena numéricamente los nombres a `ethernetX/Y/Z`.

---

## Report DC (resumen consolidado)

El report DC muestra una tabla llamada **Switches**. Cada columna es un switch OS10 y cada fila muestra un aspecto del estado general.

| Fila | Significado | Valor / Condición |
| --- | --- | --- |
| **Unit State** | Estado de las unidades del switch. | `OK` si todas están `up`; `Critical` si alguna no lo está; `N/A` sin datos. |
| **Ports** | Estado de los puertos configurados. | `Critical` si un puerto esperado `Up` está `Down`; `Warning` si un puerto esperado `Down` está `Up`; `OK` si coinciden; `n/a` si no hay `ports_up` configurados; `N/A` sin datos de interfaces. |
| **Alarms** | Severidad más alta de las alarmas activas. | `Critical`, `Major`, `Minor` o `Warning` según el resumen de alarmas; `OK` si no hay alarmas; `N/A` sin datos. |
| **Events** | Severidad más alta de los eventos recientes. | `Critical`, `Major`, `Minor` o `Warning` de eventos de los últimos 7 días; `OK` si no hay eventos; `N/A` sin datos. |

El report DC no muestra el listado completo de alarmas, eventos o puertos; solo el estado resumido. Para ver el detalle se usa el report DCI.

---

## Report DCI (informe detallado por switch)

El report DCI genera una sección por switch con tablas detalladas. Algunas tablas solo aparecen cuando hay algo relevante.

### 1. Power Supplies (condicional)

Aparece solo si alguna fuente de alimentación no está levantada. Cuando aparece, muestra todas las fuentes para tener una vista completa.

### 2. Fans (condicional)

Aparece solo si algún ventilador no está levantado. Cuando aparece, muestra todos los ventiladores, tanto los de las fuentes como los de los fan-trays.

### 3. Port Status (condicional)

Aparece solo cuando algún puerto tiene un estado real distinto al esperado.

Cuando aparece, muestra los puertos del switch. Un puerto se considera `Up` cuando:

- está presente,
- su estado operacional es `up`,
- no tiene pérdida de recepción,
- no tiene pérdida de transmisión,
- no tiene la transmisión deshabilitada.

La tabla muestra dos columnas importantes:

- **Status**: estado real del puerto (`Up` o `Down`).
- **Expected Status**: estado que se espera según la configuración (`Up` o `Down`).

La tabla no muestra los puertos que están `Down` y se espera que estén `Down`, porque no son relevantes. Solo aparecen los puertos que se espera que estén `Up` (correctos o fallidos) y los puertos que están `Up` pero deberían estar `Down` (levantados inesperadamente).

### 4. Events History

Muestra el historial de eventos de los últimos 7 días, incluyendo eventos elevados y borrados. Se excluyen los eventos sin estado. Cada evento tiene severidad, fecha y descripción.

### 5. Active Alarms

Muestra la lista completa de alarmas activas en el switch, con severidad, origen, descripción, hora de aparición y si han sido reconocidas.

## Resumen del report DCI

| Tabla | ¿Cuándo aparece? | Qué muestra |
| --- | --- | --- |
| **Power Supplies** | Solo si alguna fuente no está levantada | Estado de todas las fuentes de alimentación |
| **Fans** | Solo si algún ventilador no está levantado | Estado de todos los ventiladores |
| **Port Status** | Solo cuando algún puerto tiene un estado distinto al esperado | Estado real y esperado de los puertos relevantes |
| **Events History** | Si hay eventos de los últimos 7 días | Eventos elevados y borrados del switch |
| **Active Alarms** | Si hay alarmas activas | Lista completa de alarmas activas |

---

## Cómo se relacionan DC y DCI

- **DC**: sirve para ver de un vistazo si todos los switches están bien.
- **DCI**: sirve para investigar el detalle de un switch concreto cuando el DC indica algo.

Por ejemplo, si en el DC la fila **Ports** de un switch aparece en rojo, se abre el report DCI de ese switch y se revisa la tabla **Port Status** para ver exactamente qué puerto ha caído.

---

## Notas

- Los informes usan colores para indicar gravedad: rojo para problemas graves, amarillo para advertencias y verde para estados correctos.
- Las tablas condicionales (`Power Supplies` y `Fans`) aparecen solo cuando hay un problema, para no saturar el informe.
- El report DCI no incluye el resumen del sistema ni una tabla de resumen de alarmas; esa información ya está en el DC o se muestra en detalle en `Active Alarms`.
