"""NEXO na hospedagem (Render): prepara o banco antes de o servidor subir.

Executado pelo comando de início do Render (render.yaml):
    python -m app.producao && gunicorn app.servidor:app ...

Aplica as migrações pendentes e confere o que costuma faltar na primeira publicação.
Nunca cria usuários sozinho: o administrador é o mesmo do banco do grupo (Aiven).
"""
import os
import sys

from banco import conexao as db


def main():
    print("NEXO — preparação da hospedagem")
    faltando = [v for v in ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_SSL_CA", "NEXO_CHAVE_SECRETA")
                if not os.environ.get(v)]
    if faltando and not os.environ.get("NEXO_SQLITE"):
        print(f"[ERRO] Variáveis não configuradas no Render: {', '.join(faltando)}. "
              "Veja docs/hospedagem.md (Environment do serviço).")
        sys.exit(1)
    if db.usando_mysql():
        ca = db.config_mysql()["ssl_ca"]
        if ca and not os.path.exists(ca):
            print(f"[ERRO] Certificado {ca} não encontrado. No Render: Environment → Secret Files → ca.pem.")
            sys.exit(1)
    from app import auth
    try:
        auth.iniciar_banco()   # aplica as migrações pendentes
    except Exception as erro:  # noqa: BLE001
        print(f"[ERRO] Não foi possível preparar o banco: {erro}")
        sys.exit(1)
    if auth.contar_administradores_ativos() == 0:
        print("[AVISO] Nenhum administrador no banco. Crie um no seu computador (scripts\\CRIAR_ADMIN.bat) "
              "apontando para o mesmo banco do Aiven.")
    print(f"Banco pronto ({db.descricao()}). Subindo o servidor…")


if __name__ == "__main__":
    main()
