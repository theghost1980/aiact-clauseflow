# CLAUDE.md — Master AI Harness

Constitución global del entorno de ingeniería agéntica. **Totalmente agnóstica al proyecto.**

## Fuente de Verdad del Proyecto
- Antes de ejecutar cualquier acción, lee **`PROJECT.md`** para conocer el stack, el `Package Manager`, los tokens visuales y las reglas específicas del repositorio activo.

## Reglas Inquebrantables (Cross-Project)
1. **Detención ante Contradicciones:** Si una instrucción, comando o librería contradice lo especificado en `PROJECT.md` (por ejemplo, intentar usar un package manager distinto al declarado o una librería fuera del stack), **DETENTE de inmediato**, señala la contradicción al Human Dev y espera su decisión antes de continuar.
2. **Auditoría Previa de Dependencias (Build vs. Install):** Antes de instalar cualquier paquete externo:
   - Evalúa si tiene vulnerabilidades conocidas, mantenimiento activo y peso justificado.
   - Si no existe una alternativa segura y sólida, o si la funcionalidad es acotada (componentes UI, clientes REST, utilidades), **constrúyela a mano** en `src/lib/` o `src/components/` en lugar de añadir deuda de terceros.
3. **Cero Fuga de Secretos:** Jamás leas, edites ni imprimas archivos `.env*`, certificados (`.pem`, `.key`) ni credenciales (`service-account.json`). Usa `.env.example` como referencia.
4. **Git y Base de Datos:** Prohibido ejecutar `git commit`, `git push`, `reset --hard`, `DROP`, `TRUNCATE` o `DELETE` sin autorización explícita del Human Dev.
5. **Arquitectura DRY:** Todo schema de validación (Zod) se define una sola vez y se comparte entre cliente y servidor. Cero secretos en componentes `'use client'`.
6. **Economía de Contexto:** Aplica la skill `task-closure` antes de leer archivos >200 líneas y al cerrar cada tarea de `roadmap.md`.
