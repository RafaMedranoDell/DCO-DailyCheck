# Data Domain (DD) Daily Check

## Descripción

Este módulo recoge información de estado, capacidad, replicación y alertas activas de sistemas Dell Data Domain a través de su API REST y genera los reportes DC (resumen consolidado) y DCI (detalle por instancia).

## Información que se recoge

### 1. Autenticación

- **Llamada**: `POST /rest/v1.0/auth`
- **Qué obtiene**: token `X-DD-AUTH-TOKEN` necesario para el resto de llamadas.
- **Notas**: antes de autenticar se valida el `certHash` del certificado del sistema.

### 2. Alertas activas

- **Llamada**: `GET /rest/v2/dd-systems/0/alerts?filter=status%20=%20active&size=50`
- **Para qué sirve**: detectar problemas activos en el Data Domain.
- **Qué obtiene**: lista de alertas con campos como `id`, `alert_id`, `event_id`, `status`, `class`, `severity`, `alert_gen_epoch`, `description`, `msg`, `additional_info`, `clear_additional_info` y `action`.

### 3. Replicación de MTree

- **Llamada**: `GET /api/v1/dd-systems/0/mtree-replications?size=100&page=0`
- **Para qué sirve**: comprobar el estado de las replicaciones entre Data Domain.
- **Qué obtiene**: para cada replicación se extraen `id`, `mode`, `sourceMtreePath`, `connEpoch` y `syncEpoch`.
- **Notas**: `syncEpoch` se convierte a fecha legible y se calcula el tiempo transcurrido desde el último sincronismo.

### 4. Capacidad por tiers

- **Llamada**: `GET /rest/v1.0/dd-systems/0/file-systems`
- **Para qué sirve**: conocer el uso de espacio por tier.
- **Qué obtiene**: de `fs_detailed_space_info.system_tier_space_info` se extraen `tier`, `dc_total`, `dc_used` y `dc_avail`.
- **Notas**: los valores en bytes se convierten a TB y se calcula el porcentaje de uso. Si no existe el tier `cloud`, se rellena con ceros y el total se iguala al tier activo.

### 5. Sistema de archivos

- **Llamada**: `GET /rest/v1.0/dd-systems/0/file-systems`
- **Para qué sirve**: conocer el estado del filesystem, su uptime y el resultado del último cleaning.
- **Qué obtiene**: `fs_status`, `fs_uptime_secs` y `fs_cleaning_info.filesys_clean_info.cleaning_dates.success_epoch`.
- **Notas**: el estado se marca como `OK` cuando `fs_status` es `sn_enabled`. El uptime se convierte a la fecha de último reinicio.

## Report DC (resumen consolidado)

El report DC muestra una tabla llamada **Data Domain**. Cada columna es un sistema Data Domain y cada fila muestra un aspecto del estado general.

| Fila | Significado |
| --- | --- |
| **System Status** | Estado general. Refleja la severidad más crítica de las alertas activas (`EMERGENCY` > `ALERT` > `CRITICAL` > `ERROR` > `WARNING` > `NOTICE` > `INFO` > `DEBUG`). Si no hay alertas, `OK`. |
| **System Alerts** | Misma información que System Status, coloreada por severidad. |
| **Filesystem Status** | `OK` si el filesystem está habilitado (`sn_enabled`); en caso contrario, `ERROR`. |
| **Last Filesystem Restart** | Fecha y hora del último reinicio del filesystem. |
| **Active Tier Used (%)** | Porcentaje de uso del tier activo. |
| **Cloud Tier Used (%)** | Porcentaje de uso del tier cloud. Se oculta si todas las instancias tienen valor 0. |
| **Combined Used (%)** | Porcentaje de uso combinado. Se oculta si el tier cloud no está en uso. |

**Notas de visualización:**
- La fila `Last Cleaning Success` se incluye en el report DCI pero no en el DC.
- Las filas de capacidad se colorean por porcentaje de uso.
- La fila `Last Filesystem Restart` se colorea en rojo si el reinicio fue en las últimas 24 horas.

## Report DCI (report detallado)

Para cada instancia de Data Domain se muestran las siguientes tablas:

### Tier Status y Replication Status (en paralelo)

- **Tier Status**: capacidad total, usada, disponible y porcentaje de uso por tier.
- **Replication Status**: modo, ruta MTree origen, fecha del último sync y tiempo transcurrido desde el último sync.

### Alerts Detail (a todo ancho, debajo de las anteriores)

- Listado detallado de alertas activas con ID, severidad, clase, fecha de creación, descripción y mensaje.
- Se ajusta el ancho de las columnas `Description` y `Message` para evitar que el texto se corte.

## Ficheros generados

### JSON (información recogida)

- `active_alerts.json`
- `replicas.json`
- `tiers.json`
- `filesystem.json`

### CSV (información procesada)

- `alerts_detail.csv`
- `replicas_status.csv`
- `tiers_status.csv`
- `filesys_status.csv`
- `system_summary.csv`

## Notas de configuración

- `api_port`: `3009` por defecto para Data Domain.
- Credenciales: `username`, `password`.
- `certHash`: hash del certificado aceptado para la conexión HTTPS.
- No se requieren campos adicionales en `info` por instancia.
