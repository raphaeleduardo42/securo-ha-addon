#!/usr/bin/env python3
"""Aplica o suporte a base path (HA ingress) no frontend do Securo.

Em vez de sobrescrever arquivos inteiros (o que quebra a cada versão nova do
Securo), faz substituições pontuais e falha de forma explícita se o código
upstream mudar e algum trecho esperado não for encontrado.

Uso: apply-base-path.py <pasta frontend> <pasta com base-path.ts>
"""
import shutil
import sys
from pathlib import Path

frontend = Path(sys.argv[1])
patches = Path(sys.argv[2])
IMPORT = "import { getBasePath } from '@/lib/base-path'\n"


def edit(rel, replacements, add_import=True):
    path = frontend / rel
    src = path.read_text()
    for old, new in replacements:
        if old not in src:
            sys.exit(f"[base-path] trecho não encontrado em {rel}: {old!r}")
        src = src.replace(old, new, 1)
    if add_import and IMPORT not in src:
        # insere depois do último import do topo do arquivo
        lines = src.splitlines(keepends=True)
        last = max(i for i, l in enumerate(lines[:80]) if l.startswith("import "))
        # avança até o fim de um import multilinha
        while not lines[last].rstrip().endswith(("'", '"', "';", '";')):
            last += 1
        lines.insert(last + 1, IMPORT)
        src = "".join(lines)
    path.write_text(src)
    print(f"[base-path] {rel} ok")


shutil.copy(patches / "base-path.ts", frontend / "src/lib/base-path.ts")

edit("src/App.tsx", [
    ("<BrowserRouter>", "<BrowserRouter basename={getBasePath().replace(/\\/$/, '') || '/'}>"),
])
edit("src/lib/api.ts", [
    ("baseURL: '/api',", "baseURL: `${getBasePath()}api`,"),
    ("window.location.href = '/login'", "window.location.href = `${getBasePath()}login`"),
])
edit("src/pages/login.tsx", [
    ("window.location.href = '/api/auth/oidc/login'",
     "window.location.href = `${getBasePath()}api/auth/oidc/login`"),
])
edit("vite.config.ts", [
    ("  return {\n    define: {",
     "  return {\n    base: env.VITE_BASE_PATH || process.env.VITE_BASE_PATH || '/',\n    define: {"),
], add_import=False)
