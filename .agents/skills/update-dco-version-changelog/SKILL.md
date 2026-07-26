name: update-dco-version-changelog
description: Se activa cuando se va a commitear o crear release. Primero usa el Skill semver-version-detector para obtener la nueva versión, luego actualiza DCO-DailyCheck.py con el nuevo número en --version y añade entrada al --changelog (tabla de versiones y cambios). Todo antes del commit.

# Skill: Actualizar Versión y Changelog en DCO-DailyCheck.py

## Cuándo se activa
Antes de cualquier commit/merge/release cuando se mencione "commit", "release", "tag" o "version"

## Procedimiento obligatorio (orden exacto)

1. Activar Skill "semver-version-detector" para obtener la nueva versión confirmada por el usuario.
2. Abrir el archivo `DCO-DailyCheck.py`
3. Actualizar la parte de --version:
   - Buscar la variable, constante o argparse que define la versión (normalmente algo como VERSION = "..." o parser.add_argument('--version'))
   - Reemplazar con la nueva versión confirmada
4. Actualizar la parte de --changelog:
   - Buscar la sección que genera la tabla (normalmente un string multiline o diccionario/lista de versiones)
   - Añadir al principio (o donde corresponda) una nueva entrada:
     | vNUEVA | fecha actual | cambios resumidos del commit/branch |
   - Mantener formato de tabla exacto que ya usa el script
5. Guardar el archivo (git add DCO-DailyCheck.py después)
6. Confirmar al usuario:
   > ✅ Actualizado DCO-DailyCheck.py:
   > - Nueva versión: vX.Y.Z en --version
   > - Changelog actualizado con nueva entrada
   > Listo para commit.

## Notas importantes
- Siempre ejecutar después de decidir la versión pero ANTES del commit
- Si no encuentra las secciones, pedir al usuario la línea exacta o patrón a buscar
- Usar edición precisa para no romper el código