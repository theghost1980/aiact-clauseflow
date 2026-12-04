---
trigger: always_on
---

# Reglas Maestras del Entorno (Always On)

1. **Fuente de Contexto:** Lee `PROJECT.md` al iniciar para conocer el stack, el `Package Manager` oficial, los tokens visuales y las reglas de negocio del proyecto activo.
2. **Detención ante Contradicciones:** Si una instrucción, librería o comando contradice lo definido en `PROJECT.md`, **detente inmediatamente**, explica la contradicción al Human Dev y pregunta cómo proceder antes de ejecutar cambios.
3. **Auditoría de Dependencias (Build vs. Install):** Antes de instalar cualquier paquete externo, revisa si tiene vulnerabilidades conocidas y si realmente vale la pena. Si no existen alternativas buenas y seguras, o si la pieza es acotada (UI, cliente REST, utilidades), **constrúyela a mano** dentro del proyecto.
4. **Protección de Secretos:** Prohibido leer, editar o mostrar `.env*`, claves privadas (`.pem`, `.key`) o credenciales. Usa `.env.example`.
5. **Control Humano:** Prohibido ejecutar `git commit`, `git push`, despliegues por CLI o sentencias SQL destructivas (`DROP`, `TRUNCATE`, `DELETE`) sin aprobación explícita.
6. **Arquitectura DRY:** Centraliza esquemas Zod y tipos compartidos; nunca expongas lógica privilegiada en componentes cliente.
7. **Aprendizaje Continuo Ligero (Instincts):** Al resolver un bug complejo, trampa de entorno (OS/PowerShell/SSR/DB) o decisión técnica crítica, propone documentar la regla resultante en `LEARNINGS.md` (máx. 3 líneas, concisa y accionable) previa aprobación del Human Dev, para persistir el conocimiento entre sesiones.
