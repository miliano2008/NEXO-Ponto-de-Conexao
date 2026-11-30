"""Teste da hospedagem (Render): sobe o NEXO do mesmo jeito que o Render sobe.

Executar (na raiz do projeto, no Linux ou macOS): python -m testes.test_hospedagem
No Windows o gunicorn não roda; o teste é pulado (a hospedagem é Linux).

Usa um SQLite temporário: nunca toca no banco do grupo.
"""
import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from nucleo.configuracao import RAIZ

if importlib.util.find_spec("gunicorn") is None or sys.platform == "win32":
    print("TESTES OK: hospedagem — pulado (gunicorn só roda no Linux, como no Render).")
    raise SystemExit(0)

TEMP = Path(tempfile.mkdtemp())
AMBIENTE = {k: v for k, v in os.environ.items() if not k.startswith(("DB_", "SMTP_", "APP_URL", "GOOGLE_"))}
AMBIENTE.update(NEXO_BANCO="local", NEXO_SQLITE=str(TEMP / "render.db"), NEXO_PRODUCAO="1",
                NEXO_CHAVE_SECRETA="chave-de-teste-" + "x" * 40, PYTHONIOENCODING="utf-8")

# 1. preparação (o mesmo comando do render.yaml): migrações aplicadas, aviso de administrador
r = subprocess.run([sys.executable, "-m", "app.producao"], cwd=RAIZ, env=AMBIENTE, capture_output=True,
                   encoding="utf-8", errors="replace")
assert r.returncode == 0 and "Banco pronto" in r.stdout and "Nenhum administrador" in r.stdout, r.stdout + r.stderr
sem_variaveis = {**AMBIENTE, "NEXO_SQLITE": "", "NEXO_BANCO": "", "NEXO_CHAVE_SECRETA": ""}
r = subprocess.run([sys.executable, "-m", "app.producao"], cwd=RAIZ, env=sem_variaveis, capture_output=True,
                   encoding="utf-8", errors="replace")
assert r.returncode == 1 and "DB_HOST" in r.stdout and "NEXO_CHAVE_SECRETA" in r.stdout, r.stdout
subprocess.run([sys.executable, "-c", "from app import auth; auth.cadastrar('52998224725', 'Admin Render', "
                "'admin@nexo.test', '11912345678', 'Render2026', 'Render2026', cargo='administrador', "
                "email_confirmado=True)"], cwd=RAIZ, env=AMBIENTE, check=True)

# 2. gunicorn com o comando do render.yaml
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
servidor = subprocess.Popen([sys.executable, "-m", "gunicorn", "app.servidor:app", "--workers", "1", "--threads", "4",
                             "--timeout", "120", "--bind", f"127.0.0.1:{porta}"], cwd=RAIZ, env=AMBIENTE,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
BASE = f"http://127.0.0.1:{porta}"


def pedir(caminho, dados=None, cabecalhos=None):
    corpo = json.dumps(dados).encode() if dados is not None else None
    pedido = urllib.request.Request(BASE + caminho, data=corpo, method="POST" if corpo else "GET",
                                    headers={"Content-Type": "application/json", "X-Requested-With": "NEXO",
                                             "X-Forwarded-Proto": "https", **(cabecalhos or {})})
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            return resposta.status, resposta.headers, resposta.read()
    except urllib.error.HTTPError as erro:
        return erro.code, erro.headers, erro.read()


try:
    for _ in range(100):
        try:
            if pedir("/saude")[0] == 200:
                break
        except OSError:
            time.sleep(0.2)
    status, _, corpo = pedir("/saude")
    assert status == 200 and json.loads(corpo) == {"ok": True}
    assert pedir("/")[0] == 200 and pedir("/login")[0] == 200

    # login atrás do proxy: cookie só por HTTPS e o IP do visitante (não o do proxy) na auditoria
    status, cabecalhos, _ = pedir("/auth/entrar", {"login": "admin@nexo.test", "senha": "Errada123"},
                                  {"X-Forwarded-For": "203.0.113.7"})
    assert status == 401
    status, cabecalhos, _ = pedir("/auth/entrar", {"login": "admin@nexo.test", "senha": "Render2026"},
                                  {"CF-Connecting-IP": "198.51.100.23", "X-Forwarded-For": "198.51.100.23, 10.0.0.1"})
    assert status == 200, status
    cookie = cabecalhos["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie, cookie
    status, _, corpo = pedir("/api/resultados", cabecalhos={"Cookie": cookie.split(";")[0]})
    assert status == 200 and json.loads(corpo)["dashboard"]["total_transacoes"] == 160
    status, _, corpo = pedir("/api/auditoria", cabecalhos={"Cookie": cookie.split(";")[0]})
    eventos = json.loads(corpo)["eventos"]
    ips = {e["evento"]: e["ip"] for e in eventos}
    assert ips.get("login") == "198.51.100.23" and ips.get("login_falhou") == "203.0.113.7", ips
finally:
    servidor.terminate()
    saida = servidor.communicate(timeout=20)[0]
assert "Booting worker" in saida, saida[-800:]
print("TESTES OK: hospedagem — preparação do banco, gunicorn como no Render, verificação /saude, "
      "cookie só por HTTPS e IP real do visitante atrás do proxy.")
