# Master AI Harness (Claude Code + Google Antigravity)

Sistema de ingeniería agéntica **100% agnóstico y configurable por proyecto**. Toda la definición específica de cada repositorio vive en un único archivo: **`PROJECT.md`**.

## Características Clave
- **Configuración Centralizada (`PROJECT.md`):** Define ahí el nombre, stack, package manager (`pnpm`, `npm`, `bun`, etc.) y reglas de dominio. Los hooks leen `PROJECT.md` dinámicamente para detectar contradicciones.
- **Detención ante Contradicciones:** Si surge un conflicto entre una librería/comando y `PROJECT.md`, el agente se detiene y consulta al Human Dev.
- **Política Build vs. Install:** Exige auditar vulnerabilidades y necesidad real antes de instalar paquetes externos; prioriza construir componentes y clientes ligeros a mano cuando no haya alternativas sólidas y seguras.
- **Protección de Secretos:** Bloquea lectura/edición de `.env*` y llaves privadas tanto en herramientas de archivo como en comandos PowerShell/Bash.

## Uso en un Proyecto Nuevo
1. Copia el contenido de `master-ai-harness/` en la raíz del proyecto.
2. Edita **`PROJECT.md`** con los datos de ese repositorio y crea tu **`roadmap.md`**.
3. Ejecuta `node .claude/hooks/test-hooks.mjs` en PowerShell para verificar los guardrails.
