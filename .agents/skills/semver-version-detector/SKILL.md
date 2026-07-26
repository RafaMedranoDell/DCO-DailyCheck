name: semver-version-detector
description: Se activa cuando se necesita decidir o proponer una nueva versión semántica (major/minor/patch). Analiza los cambios/commit y propone la siguiente versión según reglas SemVer. Siempre pide confirmación al usuario.

# Skill: Detector de Versión Semántica (Reusable)

## Cuándo se activa
- Cualquier mención a "versión", "bump version", "nueva versión", "tag", "release"
- Antes de commitear, mergear o actualizar changelog/version en scripts

## Procedimiento obligatorio

1. Obtener última versión: `git describe --tags --abbrev=0` (o v0.0.0 si no hay)
2. Analizar cambios:
   - **major** → breaking change, ! en commit, rename/remove API pública, cambio en formato de salida
   - **minor** → feat (nueva funcionalidad/script/parámetro)
   - **patch** → fix, refactor (sin !), docs, chore, style, test, perf
   - Si varios commits → priorizar el más impactante
3. Proponer nueva versión y mostrar:
   > Última versión: vX.Y.Z
   > Análisis: [explicación clara, ej: "Contiene un feat → minor"]
   > Versión propuesta: vX.Y.Z+1 (minor)
   > Opciones:
   >   [1] vA.B.C (recomendada)
   >   [2] vA.B.C+1 (patch)
   >   [3] vA+1.0.0 (major)
   >   O escribe tu propia versión
4. Esperar confirmación explícita del usuario antes de devolver la versión final.
5. Al final siempre decir: "Versión confirmada: vX.Y.Z"