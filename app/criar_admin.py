r"""Cria (ou promove) um administrador do NEXO.

Executar: scripts\CRIAR_ADMIN.bat  ou  python -m app.criar_admin
Se o CPF/CNPJ já estiver cadastrado, o usuário é promovido a Administrador e,
se você quiser (esqueceu a senha), ganha uma senha nova.
"""

from getpass import getpass

from app import auth
from banco import conexao as db

print("NEXO — criação de administrador\n")
# mostra ONDE o administrador vai ser gravado: no modo local ele não vale para o site na web nem para o grupo
if db.usando_mysql():
    print(f"Banco: {db.descricao()} (banco do grupo — vale também para o site na web)\n")
else:
    print("ATENÇÃO: o NEXO deste computador está no MODO LOCAL (sem o Aiven).")
    print("Um administrador criado agora só vale NESTE computador: não entra no site na web nem no banco do grupo.")
    print("Para gravar no Aiven: confira o .env com scripts\\DIAGNOSTICO.bat (ou rode scripts\\CONFIGURAR.bat).\n")
    if not input("Continuar no modo local mesmo assim? (s/n) [n]: ").strip().lower().startswith("s"):
        raise SystemExit(1)
try:
    auth.iniciar_banco()
except Exception as erro:  # noqa: BLE001 — ex.: senha do Aiven trocada e .env desatualizado
    print(f"[ERRO] Não foi possível abrir o banco: {erro}")
    print("Se a senha do Aiven foi trocada, rode scripts\\CONFIGURAR.bat e informe a senha nova.")
    raise SystemExit(1) from erro
try:
    documento = input("CPF ou CNPJ: ")
    doc, tipo = auth.validar_documento(documento)
    existente = auth.buscar_por_documento(doc)
    if existente:
        usuario = auth.alterar_usuario(existente["id"], cargo="administrador", ativo=True, por="criar_admin.py")
        if not usuario["email_confirmado"]:
            usuario = auth.confirmar_email_manual(existente["id"], por="criar_admin.py")
        print(f"\n{usuario['nome']} ({usuario['documento']}) agora é Administrador. E-mail de login: {usuario['email']}")
        print("Se a conta foi bloqueada por tentativas erradas, defina uma senha nova: isso também a desbloqueia.")
        if input("\nDefinir uma NOVA senha para este usuário? (s/n) [n]: ").strip().lower().startswith("s"):
            print("(Ao digitar a senha, nada aparece na tela: é normal. Digite e aperte Enter.)")
            senha = getpass("Nova senha (mín. 8, letras e números): ")
            confirmacao = getpass("Confirme a nova senha: ")
            auth.definir_senha_manual(existente["id"], senha, confirmacao, por="criar_admin.py")
            print("Senha alterada e conta desbloqueada. Já pode entrar com ela.")
    else:
        nome = input("Nome completo / razão social: ")
        email = input("E-mail (usado na recuperação de senha): ")
        telefone = input("Telefone com DDD, ex.: (11) 91234-5678: ")
        print("(Ao digitar a senha, nada aparece na tela: é normal. Digite e aperte Enter.)")
        senha = getpass("Senha (mín. 8, letras e números): ")
        confirmacao = getpass("Confirme a senha: ")
        # criado no próprio computador do responsável: e-mail já considerado confirmado
        usuario = auth.cadastrar(doc, nome, email, telefone, senha, confirmacao,
                                 cargo="administrador", email_confirmado=True)
        auth.registrar("admin_criado", doc, "criar_admin.py")
        print(f"\nAdministrador {usuario['nome']} ({usuario['documento']}) criado. E-mail de login: {usuario['email']}")
except auth.ErroAuth as erro:
    print("Erro:", erro)
    raise SystemExit(1) from erro
print(f"\nGravado em: {db.descricao()}")
