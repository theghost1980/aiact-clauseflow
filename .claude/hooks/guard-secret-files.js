#!/usr/bin/env node
import path from 'path';

let raw = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => { raw += chunk; });
process.stdin.on('end', () => {
  try {
    const input = JSON.parse(raw || '{}');
    const filePath = input?.tool_input?.file_path || input?.tool_input?.path || '';
    if (!filePath) process.exit(0);

    const base = path.basename(filePath).toLowerCase();
    const isExample = base === '.env.example' || base === '.env.template' || base === '.env.sample';
    const isSecretEnv = (base === '.env' || base.startsWith('.env.')) && !isExample;
    const isPrivateKey = /\.(pem|key|p12|pfx)$/.test(base) || base.includes('service-account');

    if (isSecretEnv || isPrivateKey) {
      process.stderr.write(
        `[BLOCKED] Acceso denegado al archivo sensible "${base}". Usa .env.example como referencia sin exponer secretos.\n`
      );
      process.exit(2);
    }
    process.exit(0);
  } catch {
    process.exit(0);
  }
});
