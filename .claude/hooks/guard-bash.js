#!/usr/bin/env node
import fs from 'fs';
import path from 'path';

function getDeclaredPackageManager() {
  try {
    const projectPath = path.resolve(process.cwd(), 'PROJECT.md');
    if (!fs.existsSync(projectPath)) return 'pnpm';
    const content = fs.readFileSync(projectPath, 'utf8');
    // Busca la línea de Package Manager y extrae el primer gestor válido (pnpm, npm, yarn o bun)
    const lineMatch = content.match(/Package Manager[^\r\n]*/i);
    if (!lineMatch) return 'pnpm';
    // Tolerant to markdown, e.g. "- **Package Manager:** `uv`".
    const pmMatch = lineMatch[0].match(/\b(pnpm|npm|yarn|bun|uv)\b/i);
    return pmMatch ? pmMatch[1].toLowerCase() : 'pnpm';
  } catch {
    return 'pnpm';
  }
}

function normalizeCommand(cmd) {
  return cmd
    .replace(/["'`]/g, '')
    .replace(/\$\(([^)]+)\)/g, ' $1 ')
    .replace(/\s+/g, ' ')
    .trim();
}

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => { raw += chunk; });
process.stdin.on('end', () => {
  try {
    const input = JSON.parse(raw || '{}');
    const originalCmd = input?.tool_input?.command || '';
    if (!originalCmd) process.exit(0);

    const cmd = normalizeCommand(originalCmd);
    const declaredPM = getDeclaredPackageManager();
    const allPMs = ['pnpm', 'npm', 'yarn', 'bun', 'uv'];

    // 1. Verificar coherencia dinámica con el Package Manager definido en PROJECT.md
    if (declaredPM && allPMs.includes(declaredPM)) {
      const otherPMs = allPMs.filter(pm => pm !== declaredPM);
      const conflictRegex = new RegExp(`(^|[;&|\\s])(${otherPMs.join('|')})(\\s|$)`, 'i');
      const m = cmd.match(conflictRegex);
      if (m) {
        process.stderr.write(
          `[CONTRADICCION DETECTADA] PROJECT.md define "${declaredPM}" como package manager, pero intentaste ejecutar "${m[2]}". Detente, señala la contradicción y consulta al Human Dev.\n`
        );
        process.exit(2);
      }
    }

    // 2. Reglas universales de seguridad (Secretos, Git autónomo, Deploy CLI y SQL destructivo)
    const rules = [
      {
        pattern: /(^|[;&|\s])(cat|type|more|less|head|tail|Get-Content|gc|Select-String|sls|grep|rg|sed|awk)\b[^;&|]*\.env(?!\.example|\.template|\.sample)\b/i,
        reason: 'Prohibido leer o filtrar archivos .env reales desde terminal.'
      },
      {
        pattern: /(^|[;&|\s])(printenv|env|Get-ChildItem\s+Env:|ls\s+Env:|dir\s+Env:)(\s|$)/i,
        reason: 'Prohibido volcar variables de entorno completas.'
      },
      {
        pattern: /(^|[;&|\s])(vercel|netlify)\s+(deploy|env|pull|link|rm|remove)\b/i,
        reason: 'Prohibido ejecutar comandos de despliegue o secretos en CLI sin intervención humana.'
      },
      {
        pattern: /(^|[;&|\s])git\s+(commit|push|reset\s+--hard|clean\s+-fd|branch\s+-D)\b/i,
        reason: 'Prohibido ejecutar commits, push o resets destructivos sin autorización explícita.'
      },
      {
        pattern: /(supabase\s+db\s+reset|prisma\s+migrate\s+reset|drizzle-kit\s+drop|\b(DROP\s+(TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE|DELETE\s+FROM)\b)/i,
        reason: 'Prohibido ejecutar comandos destructivos sobre la base de datos.'
      },
      {
        pattern: /(^|[;&|\s])(rm\s+-[a-z]*[rf][a-z]*|Remove-Item\b[^;&|]*-(Recurse|Force)|rd\s+\/s|rmdir\s+\/s|del\s+\/[fsq]|erase\s+\/[fsq])/i,
        reason: 'Prohibido borrado destructivo de archivos o carpetas.'
      },
      {
        pattern: /(curl|wget|Invoke-WebRequest|iwr|Invoke-RestMethod|irm)\b[^;&|]*\|\s*(sh|bash|zsh|iex|Invoke-Expression|powershell|pwsh)\b/i,
        reason: 'Prohibido ejecutar scripts remotos descargados (curl|sh, iwr|iex).'
      }
    ];

    for (const rule of rules) {
      if (rule.pattern.test(cmd)) {
        process.stderr.write(`[BLOCKED] ${rule.reason}\nComando interceptado: ${originalCmd}\n`);
        process.exit(2);
      }
    }

    process.exit(0);
  } catch {
    process.exit(0);
  }
});