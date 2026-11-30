# Publicar o NEXO na web (Render, plano gratuito)

O NEXO roda no **Render** (servidor) e continua usando o **Aiven** (banco do grupo). Os dois têm plano gratuito.
O endereço fica algo como `https://nexo-ponto-de-conexao.onrender.com`.

## Limites do plano gratuito
| Limite | Na prática |
|---|---|
| Dorme depois de 15 minutos sem acesso | O primeiro acesso depois disso leva cerca de 1 minuto. Antes de apresentar, abra o link uns 5 minutos antes |
| 750 horas por mês | Sobra para um projeto acadêmico (o tempo dormindo não conta) |
| Disco apagado a cada reinício | Os dados ficam no Aiven, então nada se perde. Só os backups automáticos da importação ficariam no servidor e somem: antes de importar pela web, rode o `BACKUP.bat` no seu computador |
| Sem envio de e-mail (portas bloqueadas no plano gratuito) | Quem se cadastra fica **pendente**: o administrador libera em *Usuários e cargos → Confirmar*. "Esqueci minha senha" não funciona pela web; o administrador redefine pelo `CRIAR_ADMIN` no computador dele |

## Antes de começar (uma vez)
1. **Troque a senha do Aiven** (ela apareceu num print no começo do projeto e agora o sistema fica público):
   console do Aiven → serviço MySQL → *Users* → `avnadmin` → *Reset password*. Depois, cada integrante roda
   `scripts\CONFIGURAR.bat` no próprio computador com a senha nova.
2. **Libere o acesso ao Aiven de fora**: no serviço MySQL → *Overview* → *Allowed IP addresses*. Precisa conter `0.0.0.0/0`
   (o endereço do Render muda). No plano gratuito costuma já vir assim.
3. **Tenha o `ca.pem`** do Aiven à mão (o mesmo de `banco\dados\ca.pem`).

## Criar o serviço no Render
1. Entre em **render.com** → *Get Started* → **entre com o GitHub** (a conta que tem o repositório).
2. No painel: **New → Blueprint**.
3. Conecte o repositório **miliano2008/NEXO-Ponto-de-Conexao** (autorize o Render no GitHub se ele pedir) e escolha a
   branch **`hospedagem`** (depois do merge, será a `main`).
4. O Render lê o arquivo `render.yaml` e pede os valores que não ficam no GitHub:

   | Variável | Valor |
   |---|---|
   | `DB_HOST` | Host do Aiven (*Overview → Connection information*) |
   | `DB_PORT` | Port do Aiven (ex.: 21345) |
   | `DB_USER` | `avnadmin` |
   | `DB_PASSWORD` | a senha do Aiven (a nova) |
   | `APP_URL_BASE` | `https://nexo-ponto-de-conexao.onrender.com` (o endereço que o Render mostrar; dá para ajustar depois) |

   `NEXO_CHAVE_SECRETA` é gerada pelo próprio Render. `DB_NAME`, `DB_SSL_CA`, `NEXO_PRODUCAO` e `PYTHON_VERSION` já vêm preenchidas.
5. Clique em **Apply** (ou *Create*). A primeira publicação leva alguns minutos.
6. **Certificado:** abra o serviço → **Environment** → **Secret Files** → *Add Secret File*:
   - *Filename*: `ca.pem`
   - *Contents*: abra o seu `ca.pem` no Bloco de Notas, copie **tudo** (de `-----BEGIN CERTIFICATE-----` até `-----END CERTIFICATE-----`) e cole.
   - Salve e clique em **Manual Deploy → Deploy latest commit**.

## Conferir
1. Aba **Logs** do serviço. Deve aparecer:
   ```
   NEXO — preparação da hospedagem
   Banco pronto (MySQL …/nexo). Subindo o servidor…
   [INFO] Booting worker with pid: …
   ```
   Se aparecer `[ERRO]`, a mensagem diz o que falta (variável ou certificado).
2. Abra o endereço do serviço: página institucional do NEXO. Entre com o seu usuário de sempre (os usuários são os do Aiven).
3. No celular, fora do Wi-Fi da sua casa, abra o mesmo endereço.

## Depois do merge
Serviço → **Settings** → *Branch* → `main`. A cada merge na `main`, o Render publica a versão nova sozinho.

## Problemas comuns
| Sintoma | Causa e solução |
|---|---|
| Log: `Variáveis não configuradas no Render: …` | Falta preencher essas variáveis em *Environment* |
| Log: `Certificado /etc/secrets/ca.pem não encontrado` | Falta o *Secret File* `ca.pem` (passo 6) |
| Log: `Não foi possível conectar ao MySQL (usuário ou senha incorretos)` | `DB_PASSWORD` diferente da senha atual do Aiven |
| Log: `servidor inacessível` | `DB_HOST`/`DB_PORT` errados, serviço do Aiven desligado ou o IP do Render fora de *Allowed IP addresses* |
| A página demora ~1 minuto para abrir | O serviço estava dormindo (plano gratuito). Normal |
| "O envio de e-mail ainda não foi configurado" | Esperado no plano gratuito: o administrador confirma os cadastros em *Usuários e cargos* |

## Como o NEXO se comporta na hospedagem
Com `NEXO_PRODUCAO=1` (já no `render.yaml`):
- servidor de produção **gunicorn** (um processo com 4 linhas de execução) em vez do servidor de desenvolvimento do Flask;
- cookies de sessão **só por HTTPS**;
- o IP real de quem acessa vem dos cabeçalhos do proxy do Render (o limite de tentativas de login e a auditoria usam esse IP);
- a chave das sessões vem de `NEXO_CHAVE_SECRETA` (o disco é apagado a cada reinício);
- antes de subir, `python -m app.producao` aplica as migrações pendentes e confere as variáveis e o certificado;
- `GET /saude` responde sem tocar no banco (verificação do Render).

No computador de cada integrante, nada muda: `iniciar.bat` continua igual.
