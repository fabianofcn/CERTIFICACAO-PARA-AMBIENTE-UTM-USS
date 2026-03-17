# Tutorial de Uso — BR-UTM Certifier

**Sistema de Geração de Certidão Oficial e Relatório Técnico USS**
Versão 1.0  |  BR-UTM  |  Março 2026

---

## O que este sistema faz

Você recebe um arquivo `output.xml` gerado pelo Robot Framework após a execução dos testes automatizados de um USS (UAS Service Supplier). Com este sistema você:

1. Carrega o `output.xml`
2. Executa um único comando
3. Recebe automaticamente:
   - **Certidão Oficial de Conformidade USS** (PDF pronto para assinar digitalmente)
   - **Relatório Técnico de Avaliação** (PDF com todos os detalhes dos testes)
   - **Registro de auditoria** (JSON com hashes SHA-256 para rastreabilidade)

---

## Pré-requisitos do sistema

Antes de usar, você precisa ter instalado na sua máquina:

### Python 3.11 ou superior

**Linux (Ubuntu/Debian/Mint):**
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv
python3 --version   # deve mostrar 3.11 ou superior
```

**Windows:**
- Acesse https://www.python.org/downloads/
- Baixe o instalador Python 3.11+
- **IMPORTANTE:** marque a opção **"Add Python to PATH"** durante a instalação
- Abra o Prompt de Comando e verifique: `python --version`

### LibreOffice (converte os documentos Word para PDF)

**Linux:**
```bash
sudo apt install -y libreoffice
soffice --version   # deve mostrar a versão instalada
```

**Windows:**
- Acesse https://www.libreoffice.org/download/download-libreoffice/
- Baixe e instale a versão mais recente
- Após instalar, adicione ao PATH do sistema:
  `C:\Program Files\LibreOffice\program`

---

## Instalação do projeto

### Passo 1 — Copie a pasta do projeto

Copie a pasta `br_utm_certifier` para qualquer local da sua máquina. Exemplo:

**Linux:**
```
/home/seu_usuario/br_utm_certifier/
```

**Windows:**
```
C:\Users\seu_usuario\br_utm_certifier\
```

### Passo 2 — Abra o terminal na pasta do projeto

**Linux:**
```bash
cd /home/seu_usuario/br_utm_certifier
```

**Windows (Prompt de Comando ou PowerShell):**
```
cd C:\Users\seu_usuario\br_utm_certifier
```

### Passo 3 — Crie o ambiente virtual Python

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Prompt de Comando):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

> Após ativar, o terminal mostrará `(.venv)` no início da linha. Isso confirma que o ambiente está ativo.

**Problema no Windows com PowerShell? Execute este comando uma vez como Administrador:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Passo 4 — Instale as dependências Python

Com o ambiente virtual ativo:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

Aguarde o download e instalação. Deve terminar sem erros.

### Passo 5 — Verifique a instalação

```bash
python -m pytest tests/ -v
```

Saída esperada:
```
11 passed in 0.12s
```

Se todos os testes passarem, a instalação está correta.

---

## Como usar — Guia passo a passo

### Passo 1 — Obtenha o arquivo output.xml

O arquivo `output.xml` é gerado automaticamente pelo Robot Framework após a execução dos testes do USS. Ele é o único arquivo de entrada necessário.

Coloque o arquivo em qualquer local de fácil acesso. Sugestão:

```
br_utm_certifier/
└── input/
    └── output.xml      ← coloque aqui
```

### Passo 2 — Ative o ambiente virtual (se ainda não estiver ativo)

**Linux:**
```bash
cd /home/seu_usuario/br_utm_certifier
source .venv/bin/activate
```

**Windows:**
```
cd C:\Users\seu_usuario\br_utm_certifier
.venv\Scripts\activate.bat
```

### Passo 3 — Execute o gerador

```bash
python -m app.cli \
  --xml input/output.xml \
  --uss-nome "Nome da Empresa USS Ltda" \
  --uss-id "12.345.678/0001-90" \
  --ambiente "Sandbox" \
  --escopo "Planejamento de Voo"
```

**No Windows, substitua `\` por `^` para quebrar a linha:**
```cmd
python -m app.cli ^
  --xml input\output.xml ^
  --uss-nome "Nome da Empresa USS Ltda" ^
  --uss-id "12.345.678/0001-90" ^
  --ambiente "Sandbox" ^
  --escopo "Planejamento de Voo"
```

Ou em uma única linha (funciona em todos os sistemas):
```bash
python -m app.cli --xml input/output.xml --uss-nome "Empresa USS" --uss-id "12.345.678/0001-90"
```

### Passo 4 — Aguarde a execução

Você verá mensagens como:

```
Parsing XML: input/output.xml
Parsed 5 test(s) — 4 passed, 1 failed, 0 skipped
Decision: REPROVADO  (ruleset: BR-UTM Default v1)
Building certificate DOCX ...
Building technical report DOCX ...
Exporting certificate to PDF ...
Exporting report to PDF ...

==============================================================
  BR-UTM Certification — Generation Complete
==============================================================
  Certificate  : output/certidao_BR-UTM-CERT-20260317-143055.pdf
  Tech Report  : output/relatorio_BR-UTM-CERT-20260317-143055.pdf
  Cert Number  : BR-UTM-CERT-20260317-143055
  Public Code  : BRU-5DC2B8-800A3D-22D96B
  Decision     : REPROVADO
  Audit JSON   : output/auditoria_BR-UTM-CERT-20260317-143055.json
==============================================================
```

### Passo 5 — Acesse os documentos gerados

Todos os arquivos são salvos na pasta `output/`:

| Arquivo | Descrição |
|---------|-----------|
| `certidao_*.pdf` | **Certidão Oficial** — pronta para assinar digitalmente |
| `certidao_*.docx` | Certidão em formato Word (editável) |
| `relatorio_*.pdf` | **Relatório Técnico** com todos os casos de teste |
| `relatorio_*.docx` | Relatório em formato Word (editável) |
| `auditoria_*.json` | Registro completo de auditoria com hashes SHA-256 |
| `certidao_*.signature_prep.json` | Dados para assinatura digital ICP-Brasil |

---

## Referência de todos os argumentos

| Argumento | Obrigatório | Descrição | Exemplo |
|-----------|-------------|-----------|---------|
| `--xml` | **Sim** | Caminho para o output.xml | `--xml /caminho/output.xml` |
| `--uss-nome` | Não | Nome da empresa USS | `--uss-nome "Acme USS Ltda"` |
| `--uss-id` | Não | CNPJ ou ID técnico do USS | `--uss-id "12.345.678/0001-90"` |
| `--ambiente` | Não | Ambiente avaliado | `--ambiente "Sandbox"` |
| `--escopo` | Não | Escopo funcional | `--escopo "Planejamento de Voo"` |
| `--norma-perfil` | Não | Norma regulatória aplicada | `--norma-perfil "ASTM F3548-21"` |
| `--output-dir` | Não | Pasta de saída (padrão: `./output`) | `--output-dir /tmp/saida` |
| `--certidao-numero` | Não | Número manual da certidão | `--certidao-numero "BR-UTM-2026-001"` |
| `--verification-base-url` | Não | URL do portal de verificação | `--verification-base-url "https://br-utm.gov.br"` |

---

## Como usar no PyCharm

### Configuração inicial (única vez)

1. Abra o PyCharm e vá em **File → Open** → selecione a pasta `br_utm_certifier`
2. Vá em **File → Settings → Project → Python Interpreter**
3. Clique no ícone de engrenagem → **Add Interpreter → Add Local Interpreter**
4. Selecione **Virtualenv Environment → Existing** e aponte para `.venv/bin/python` (Linux) ou `.venv\Scripts\python.exe` (Windows)
5. Clique em **OK**
6. Abra o terminal interno: **View → Tool Windows → Terminal**
7. Execute: `pip install -r requirements.txt`
8. Clique com botão direito na pasta `br_utm_certifier` → **Mark Directory as → Sources Root**

### Executar pelo terminal interno do PyCharm

Com o projeto aberto, use o terminal interno (aba **Terminal** na parte inferior):

```bash
python -m app.cli --xml input/output.xml --uss-nome "Nome USS" --uss-id "CNPJ"
```

### Criar uma Run Configuration no PyCharm (opcional)

1. Clique no menu **Run → Edit Configurations**
2. Clique no **+** → **Python**
3. Configure:
   - **Name:** `Gerar Certidão`
   - **Module name:** `app.cli`
   - **Parameters:** `--xml input/output.xml --uss-nome "Nome USS" --uss-id "CNPJ"`
   - **Working directory:** pasta raiz do projeto
4. Clique **OK**
5. Pressione **Shift+F10** para executar

---

## Interpretando o resultado

### Decisão APROVADO
Todos os testes do USS passaram. A certidão confirma conformidade total com o escopo avaliado.

### Decisão REPROVADO
Um ou mais testes obrigatórios falharam. O relatório técnico lista os testes falhos e os motivos registrados.

### Decisão APROVADO COM RESSALVAS
Os testes obrigatórios passaram, mas há falhas em testes opcionais. O USS pode operar sob condições específicas.

---

## Próximos passos após gerar os documentos

1. **Revisar** o relatório técnico PDF para verificar quais testes falharam
2. **Encaminhar** a certidão PDF para assinatura digital institucional (ICP-Brasil, padrão PAdES)
3. **Arquivar** o JSON de auditoria junto à certidão assinada
4. **Registrar** o hash SHA-256 do PDF assinado no sistema de auditoria

---

## Problemas frequentes

| Problema | Solução |
|---------|---------|
| `ModuleNotFoundError: No module named 'docx'` | Execute `pip install -r requirements.txt` com o venv ativo |
| `soffice: command not found` | LibreOffice não instalado. Ver seção de pré-requisitos |
| `FileNotFoundError: output.xml` | Verifique o caminho passado em `--xml`. Use caminho absoluto |
| `(.venv)` não aparece no terminal | O ambiente virtual não foi ativado. Execute `source .venv/bin/activate` |
| Erro no Windows com `Activate.ps1` | Execute: `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| PDF gerado em branco ou corrompido | Reinstale o LibreOffice e tente novamente |

---

## Assinatura Digital ICP-Brasil — Guia Completo

Este capítulo descreve o processo completo para gerar a certidão **já assinada digitalmente** durante a execução, utilizando um certificado ICP-Brasil no padrão PAdES.

> **O que é PAdES?**  
> PAdES (PDF Advanced Electronic Signature, ETSI EN 319 102-1) é o padrão legal brasileiro para assinatura digital em PDF. A assinatura é embarcada dentro do próprio arquivo PDF, inclui o certificado do assinante e pode conter um carimbo de tempo (timestamp) de uma Autoridade de Carimbo de Tempo (ACT). Documentos assinados em PAdES têm validade jurídica plena no Brasil pela MP 2.200-2/2001.

---

### O que você precisa

| Item | Descrição |
|------|-----------|
| **Certificado ICP-Brasil** | A3 (token USB/smartcard) ou A1 (arquivo `.p12`/`.pfx` no computador) |
| **Arquivo `.p12` / `.pfx`** | O certificado exportado em formato PKCS#12 |
| **Senha do certificado** | A senha definida na emissão do certificado |
| **pyHanko instalado** | Biblioteca Python para assinatura PAdES (gratuita) |

---

### Passo 1 — Instale o pyHanko

Com o ambiente virtual ativo, execute:

```bash
pip install pyhanko pyhanko-certvalidator
```

Verifique se foi instalado:

```bash
python -c "import pyhanko; print('pyHanko OK')"
```

Saída esperada: `pyHanko OK`

---

### Passo 2 — Obtenha o arquivo `.p12` do seu certificado ICP-Brasil

#### Certificado A1 (arquivo no computador)
O certificado A1 já é um arquivo `.p12` ou `.pfx`. Basta ter o arquivo e a senha definidos no momento da emissão.

Exemplo de localização:
```
/home/seu_usuario/certificados/certificado_icp_brasil.p12
```

#### Certificado A3 (token USB / smartcard)
Para usar um A3 com pyHanko, você precisa exportar o certificado para um arquivo `.p12` usando o software da Autoridade Certificadora (AC) que emitiu o certificado. As principais Autoridades Certificadoras do Brasil (Serpro, Certisign, Soluti, Valid, etc.) fornecem um gerenciador que permite essa exportação.

Passos gerais:
1. Conecte o token USB ou insira o cartão
2. Abra o software gerenciador da AC (Serpro SafeSign, Certisign Manager, etc.)
3. Acesse as opções do certificado → **Exportar** → salve como `.p12`
4. Defina uma senha de proteção para o arquivo exportado
5. Guarde o arquivo em local seguro

> **Dica de segurança:** Nunca compartilhe o arquivo `.p12` nem a senha. Trate como documento sigiloso.

---

### Passo 3 — Execute a geração com assinatura digital

Com o ambiente virtual ativo, execute o seguinte comando completo:

**Linux / macOS:**
```bash
python -m app.cli \
  --xml /caminho/para/output.xml \
  --uss-nome "Nome da Empresa USS Ltda" \
  --uss-id "12.345.678/0001-90" \
  --ambiente "Sandbox BR-UTM" \
  --escopo "Criação e Gestão de Planos de Voo" \
  --norma-perfil "ASTM F3548-21 / BR-UTM Perfil v1" \
  --p12 /caminho/para/certificado_icp_brasil.p12 \
  --p12-senha "sua_senha_aqui" \
  --tsa-url "http://timestamp.certisign.com.br"
```

**Windows (Prompt de Comando):**
```cmd
python -m app.cli ^
  --xml C:\Caminho\para\output.xml ^
  --uss-nome "Nome da Empresa USS Ltda" ^
  --uss-id "12.345.678/0001-90" ^
  --ambiente "Sandbox BR-UTM" ^
  --escopo "Criação e Gestão de Planos de Voo" ^
  --norma-perfil "ASTM F3548-21 / BR-UTM Perfil v1" ^
  --p12 C:\certificados\certificado_icp_brasil.p12 ^
  --p12-senha "sua_senha_aqui" ^
  --tsa-url "http://timestamp.certisign.com.br"
```

**Windows (PowerShell):**
```powershell
python -m app.cli `
  --xml C:\Caminho\para\output.xml `
  --uss-nome "Nome da Empresa USS Ltda" `
  --uss-id "12.345.678/0001-90" `
  --ambiente "Sandbox BR-UTM" `
  --escopo "Criação e Gestão de Planos de Voo" `
  --norma-perfil "ASTM F3548-21 / BR-UTM Perfil v1" `
  --p12 C:\certificados\certificado_icp_brasil.p12 `
  --p12-senha "sua_senha_aqui" `
  --tsa-url "http://timestamp.certisign.com.br"
```

---

### Passo 4 — Acompanhe a execução

O terminal exibirá o progresso de cada etapa. Com assinatura digital, você verá etapas adicionais:

```
INFO  app.main  Parsing XML: /caminho/output.xml
INFO  app.main  Parsed 5 test(s) — 4 passed, 1 failed, 0 skipped
INFO  app.main  Decision: REPROVADO  (ruleset: BR-UTM Default v1)
INFO  app.main  Building certificate DOCX ...
INFO  app.main  Building technical report DOCX ...
INFO  app.main  Exporting certificate to PDF ...
INFO  app.main  Exporting report to PDF ...
INFO  services.signature_service  Signature preparation — PDF SHA-256: 5c097b3b...
INFO  app.main  Applying PAdES signature → output/certidao_..._ASSINADO.pdf
INFO  services.signature_service  Signing output/certidao_....pdf with token certificado_icp_brasil.p12
INFO  services.signature_service  Signed PDF written to output/certidao_..._ASSINADO.pdf
INFO  services.signature_service  Signed PDF SHA-256: d299199c...

==============================================================
  BR-UTM Certification — Generation Complete
==============================================================
  Certificate  : output/certidao_BR-UTM-CERT-20260317-143055.pdf
  Cert Assinado: output/certidao_BR-UTM-CERT-20260317-143055_ASSINADO.pdf  ✔ PAdES
  Tech Report  : output/relatorio_BR-UTM-CERT-20260317-143055.pdf
  Cert Number  : BR-UTM-CERT-20260317-143055
  Public Code  : BRU-5DC2B8-800A3D-22D96B
  Decision     : REPROVADO
  Assinatura   : PAdES-B (pyHanko)
  Audit JSON   : output/auditoria_BR-UTM-CERT-20260317-143055.json
==============================================================
```

A linha `Cert Assinado: ... ✔ PAdES` confirma que a assinatura foi aplicada com sucesso.

---

### Passo 5 — Verifique os arquivos gerados

Na pasta `output/` serão criados os seguintes arquivos:

```
output/
├── certidao_BR-UTM-CERT-XXXXXXXX-XXXXXX.pdf           ← certidão SEM assinatura (original)
├── certidao_BR-UTM-CERT-XXXXXXXX-XXXXXX_ASSINADO.pdf  ← certidão COM assinatura digital ✔
├── certidao_BR-UTM-CERT-XXXXXXXX-XXXXXX.docx
├── relatorio_BR-UTM-CERT-XXXXXXXX-XXXXXX.pdf
├── relatorio_BR-UTM-CERT-XXXXXXXX-XXXXXX.docx
├── auditoria_BR-UTM-CERT-XXXXXXXX-XXXXXX.json          ← hash SHA-256 antes e depois
└── certidao_BR-UTM-CERT-XXXXXXXX-XXXXXX.signature_prep.json
```

O arquivo para distribuição oficial é o **`_ASSINADO.pdf`**.

---

### Passo 6 — Valide a assinatura digital

Você pode verificar a assinatura de três formas:

#### Opção A — Adobe Acrobat Reader (Windows / Linux)
1. Abra o arquivo `_ASSINADO.pdf` no Adobe Acrobat Reader (gratuito)
2. Um painel de assinaturas aparecerá automaticamente
3. Clique em **"Painel de Assinaturas"** → expanda a assinatura → clique em **"Validar Assinatura"**
4. O Adobe exibirá: **"Assinatura válida"** e os detalhes do certificado

> **Nota:** Para certificados ICP-Brasil reais, o Adobe mostrará o nome do titular, a AC emissora e o carimbo de tempo. Para certificados de teste autoassinados, o Adobe indicará "Identidade do signatário desconhecida" — isso é normal para testes.

#### Opção B — Verificador ITI (online)
O Instituto Nacional de Tecnologia da Informação (ITI) disponibiliza um verificador gratuito:

1. Acesse: [https://verificador.iti.gov.br](https://verificador.iti.gov.br)
2. Faça o upload do arquivo `_ASSINADO.pdf`
3. O sistema verificará a validade da assinatura ICP-Brasil e exibirá o resultado

#### Opção C — Comparar os hashes SHA-256 no JSON de auditoria
Abra o arquivo `auditoria_*.json` e compare:

```json
{
  "cert_pdf_sha256_before_signing": "5c097b3b...",
  "cert_pdf_assinado": "output/certidao_..._ASSINADO.pdf",
  "cert_pdf_assinado_sha256": "d299199c...",
  "assinatura_digital": "PAdES-B (pyHanko)"
}
```

Os dois hashes devem ser **diferentes** (o processo de assinatura modifica o arquivo). Essa diferença comprova que a assinatura foi embarcada no PDF.

Para verificar manualmente via terminal:
```bash
sha256sum output/certidao_*_ASSINADO.pdf
```
O valor deve bater com `cert_pdf_assinado_sha256` no JSON.

---

### Descrição de cada argumento de assinatura

| Argumento | Obrigatório | Descrição |
|-----------|-------------|-----------|
| `--p12` | Não | Caminho para o arquivo `.p12` ou `.pfx` (certificado ICP-Brasil). Quando fornecido, ativa a assinatura PAdES automática. |
| `--p12-senha` | Não | Senha do arquivo `.p12`. Se não informada, assume string vazia. |
| `--tsa-url` | Não | URL da Autoridade de Carimbo de Tempo (ACT) RFC 3161. Omitir desliga o carimbo de tempo (válido para testes). |

**URLs de TSA das principais ACs brasileiras:**

| Autoridade Certificadora | URL do TSA |
|--------------------------|-----------|
| Certisign | `http://timestamp.certisign.com.br` |
| Serpro | `http://timestamp.serpro.gov.br/tsa` |
| Soluti | `http://timestamp.soluti.com.br` |
| Valid | `http://timestamp.valid.com.br` |

> Use a URL do TSA da mesma AC que emitiu o seu certificado ICP-Brasil.

---

### Testar sem um certificado ICP-Brasil real

O projeto inclui um certificado de teste autoassinado na pasta `certs/`. Use-o para validar o fluxo completo **sem custo e sem internet**:

```bash
python -m app.cli \
  --xml /caminho/para/output.xml \
  --uss-nome "Empresa Teste USS" \
  --uss-id "00.000.000/0001-00" \
  --p12 certs/test_signing.p12 \
  --p12-senha "br_utm_teste_2026"
```

> O certificado de teste (`certs/test_signing.p12`) não tem validade jurídica. Ele serve apenas para validar que o fluxo de assinatura está funcionando no seu ambiente antes de usar o certificado ICP-Brasil real.  
> Senha do certificado de teste: `br_utm_teste_2026`

---

### Como gerar um novo certificado de teste (opcional)

Se precisar de um novo certificado de teste, execute estes dois comandos com o OpenSSL instalado:

**Linux:**
```bash
# Gerar chave e certificado autoassinado RSA-2048 (válido por 2 anos)
openssl req -x509 -newkey rsa:2048 -sha256 -days 730 -nodes \
  -keyout certs/meu_cert.pem \
  -out certs/meu_cert.pem \
  -subj "/C=BR/ST=SP/L=SaoPaulo/O=MinhaOrganizacao/CN=teste-assinatura"

# Exportar para PKCS#12 com senha
openssl pkcs12 -export \
  -in certs/meu_cert.pem \
  -inkey certs/meu_cert.pem \
  -out certs/minha_chave.p12 \
  -passout pass:minha_senha_aqui
```

**Windows (com OpenSSL instalado):**
```cmd
openssl req -x509 -newkey rsa:2048 -sha256 -days 730 -nodes ^
  -keyout certs\meu_cert.pem ^
  -out certs\meu_cert.pem ^
  -subj "/C=BR/ST=SP/L=SaoPaulo/O=MinhaOrganizacao/CN=teste-assinatura"

openssl pkcs12 -export ^
  -in certs\meu_cert.pem ^
  -inkey certs\meu_cert.pem ^
  -out certs\minha_chave.p12 ^
  -passout pass:minha_senha_aqui
```

---

### Problemas frequentes na assinatura digital

| Problema | Causa provável | Solução |
|---------|---------------|---------|
| `ModuleNotFoundError: No module named 'pyhanko'` | pyHanko não instalado | Execute: `pip install pyhanko pyhanko-certvalidator` |
| `Error in communication with timestamp server` | Sem acesso à internet ou URL incorreta | Omita `--tsa-url` para assinar sem carimbo de tempo; verifique a URL da AC |
| `FileNotFoundError: PKCS#12 token not found` | Caminho do `.p12` incorreto | Verifique o caminho com `ls -lh /caminho/certificado.p12` |
| `MAC verification failed` | Senha do `.p12` incorreta | Verifique a senha; cuidado com caracteres especiais no terminal |
| Assinatura inválida no Adobe | Cadeia de certificação não confiável | Normal para certificados de teste. Com ICP-Brasil real, a cadeia é reconhecida automaticamente |
| `KeyError: 'Signature1'` | Campo de assinatura não encontrado | O PDF pode já ter uma assinatura. Verifique se está usando o `certidao_...pdf` (sem `_ASSINADO`) |

---

## Suporte

Em caso de dúvidas, entre em contato com a equipe técnica BR-UTM e forneça:
- O arquivo `output.xml` utilizado
- O arquivo `auditoria_*.json` gerado (se disponível)
- A mensagem de erro completa exibida no terminal
