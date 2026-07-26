name: git-nuevo-branch-automatico
description: Siempre se activa antes de cualquier modificación, añadido o cambio en los scripts Python. Crea un nuevo branch descriptivo siguiendo convención feature/fix/refactor, aplica safety checks y cambia a la nueva rama.

# Skill: Crear Branch Nuevo Automático (Repositorio de Scripts Python)

## Cuándo se activa
Este Skill debe activarse **automáticamente** ante cualquier petición que implique:
- Modificar código existente
- Crear o añadir un nuevo script
- Corregir bugs
- Refactorizar
- Actualizar dependencias o documentación
- Cualquier cambio en los archivos del proyecto

## Procedimiento obligatorio (seguir este orden exacto)

1. **Revisar estado actual del repositorio**  
   Ejecuta `git status` y muestra el resultado al usuario.

2. **Medidas de seguridad**  
   - Si hay cambios sin commitear: pregunta al usuario si quiere hacer stash, commitear primero o cancelar.  
   - No continuar si el workspace está sucio sin permiso del usuario.

3. **Sincronizar con la rama principal**  
   - Cambiar a `main` (o la rama default del proyecto)  
   - Ejecutar `git pull origin main`

4. **Crear nombre de branch descriptivo**  
   Usa siempre esta convención:  
   - `feature/` → Nuevas funcionalidades o scripts  
   - `fix/` → Correcciones de errores  
   - `refactor/` → Mejoras internas sin cambiar comportamiento  
   - `chore/` → Mantenimiento, dependencias, configuración  
   - `docs/` → Solo cambios en documentación  

   Ejemplos:  
   - `feature/agregar-script-analisis-estadistico`  
   - `fix/error-lectura-archivos-csv-grandes`  
   - `refactor/optimizar-funcion-procesamiento-datos`  

   Reglas: todo en minúsculas, palabras separadas con guiones, descriptivo pero corto (< 50 caracteres).

5. **Crear y cambiarse al branch**  
   `git checkout -b [nombre-generado]`

6. **(Opcional pero recomendado) Añadir descripción al branch**  
   Usa `git branch --edit-description` para poner un resumen más largo de la tarea.

7. **Confirmar al usuario**  
   Siempre termina este paso diciendo algo como:  
   > ✅ Branch creado: `feature/xxx`  
   > Me he cambiado a esta rama. Ahora puedo proceder con los cambios que me pediste.