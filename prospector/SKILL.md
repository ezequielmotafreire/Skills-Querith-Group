---
name: prospector
description: Prospecção de negócios locais no Google Maps. Use SEMPRE que o usuário quiser prospectar, achar clientes, montar lista de leads, encontrar empresas de um nicho em uma cidade (ex.: "prospectar empresas de energia solar em Imperatriz", "me acha clientes pra minha agência em São Paulo", "montar lista de leads de clínicas em Recife"). Também ativa com palavras como "prospectar", "prospeccção", "achar clientes", "gerar leads", "lista de empresas", "contatos comerciais", mesmo que o usuário não diga "prospectar" — se o pedido envolve encontrar negócios locais com contato (telefone/WhatsApp) para ofertar um serviço, use esta skill. A skill coleta nome, telefone, endereço e categoria de cada empresa e gera um documento de entrega de leads (xlsx, csv ou pdf — a skill pergunta ao usuário qual formato) sem exigir login em nenhum serviço.
compatibility: Requer agent-browser CLI (npm i -g agent-browser && agent-browser install), Chrome/Chromium (instalado pelo agent-browser install), Python 3 e openpyxl (instalado automaticamente num venv próprio via uv ou pip --user). Nada disso precisa de sudo; se algo exigir sudo, pause e peça ao usuário para instalar manualmente.
---

# Prospector

**Preferência do usuário (obrigatória):** nunca reaproveitar dados de prospecções anteriores. Sempre executar uma busca nova e atualizada no Google Maps, independentemente de existirem `leads_raw.txt`, `leads.csv` ou `leads.xlsx` antigos na pasta. Preservar dados antigos sem sobrescrever (ex.: nova pasta/timestamp) ou buscá-los novamente do zero; nunca filtrar, mesclar ou "consultar" arquivos antigos como base.

**Escopo rígido:** esta skill apenas coleta e valida leads. A etapa de WhatsApp é somente leitura: abre o chat para consultar o status e o nome do perfil. Nunca envia mensagens, nunca clica em "Enviar" e nunca automatiza disparos.

Prospecção de negócios locais no Google Maps: coleta nome, telefone, endereço e categoria de empresas de um nicho em uma cidade e gera uma planilha de leads — sem login, sem captcha, sem custo.

## Por que Google Maps e não buscadores

Na prática, Google, DuckDuckGo, Bing e Yandex bloqueiam automação com captcha quase imediatamente, e o Instagram exige login. O Google Maps **funciona sem login e sem captcha** e concentra telefone, endereço e categoria de praticamente todo negócio local. É a única fonte confiável para prospecção automatizada. Não desperdice tempo tentando buscadores — se o usuário pedir, explique que o Maps é a fonte mais confiável.

## Parâmetros

Sempre confirme com o usuário, se ainda não foram dados:

1. **Nicho** — o tipo de negócio (ex.: "energia solar", "clínicas odontológicas", "academias")
2. **Cidade** — onde buscar (ex.: "Imperatriz, MA")
3. **Volume alvo** — quantos leads quer (ex.: 30)

## Bootstrap de dependências

Antes de começar, verifique e instale o que faltar. **Nunca use sudo.** Se um comando precisar de sudo, pause e peça ao usuário para executar manualmente.

1. `agent-browser --version` — se falhar, instale: `npm i -g agent-browser && agent-browser install` (o install baixa o Chromium, o que resolve Chrome/Chromium também)
2. `python3 --version` — se não existir, pause e peça ao usuário (instalar Python de sistema geralmente exige sudo)
3. Dependências Python (openpyxl + reportlab) — detecte na ordem:
   - Se `~/.agents/skills/prospector/.venv/bin/python` existir, use-o (já vem com openpyxl; garanta o reportlab com: `uv pip install --python ~/.agents/skills/prospector/.venv/bin/python -r ~/.agents/skills/prospector/scripts/requirements.txt`)
   - Se `python3 -c "import openpyxl, reportlab"` funcionar, use o python3 do sistema
   - Senão, crie o venv da skill (sem sudo): `uv venv ~/.agents/skills/prospector/.venv && uv pip install --python ~/.agents/skills/prospector/.venv/bin/python -r ~/.agents/skills/prospector/scripts/requirements.txt`
   - Se `uv` não existir: `python3 -m pip install --user openpyxl reportlab` (se `pip` não existir, pause e peça ao usuário instalar `uv` ou `pip`)
4. Confirme que o agente tem permissão de escrever na pasta de trabalho (crie a pasta se necessário)

O script `montar_planilha.py` deve ser rodado com o python do venv da skill quando ele existir: `~/.agents/skills/prospector/.venv/bin/python montar_planilha.py ...` (senão, `python3 montar_planilha.py ...`).

## Fluxo de prospecção

### 1. Preparação

- Crie a pasta de trabalho: `leads/<nicho>/` na pasta atual do usuário (ou na indicada por ele)
- Abra o navegador: `agent-browser open "https://www.google.com/maps/search/<nicho+sanitizado>+<cidade+sanitizado>"` (espaços → `+`)

### 2. Loop de variações de busca

O Maps mostra ~5-10 resultados por busca e as buscas se repetem. Para saturar o mercado:

1. Extraia os resultados da busca atual (veja Extração abaixo)
2. Rode a próxima variação de busca (veja `references/variacoes-busca.md` para gerar sinônimos do nicho)
3. Repita até: (a) atingir o volume alvo, OU (b) 3 variações seguidas sem nenhuma empresa nova (mercado saturado)

Ao saturar antes do volume alvo, informe o usuário: "O mercado local parece ter ~X empresas no nicho; atingimos a saturação". Não invente leads para completar meta.

### 3. Extração

Use o script: `bash ~/.agents/skills/prospector/scripts/extrair_leads.sh` passando o output de `agent-browser read` via stdin:

```bash
agent-browser read | ~/.agents/skills/prospector/scripts/extrair_leads.sh
```

O script imprime `nome<TAB>telefone<TAB>endereco<TAB>categoria<TAB>termo` por empresa (separador TAB — nomes podem conter "|") e acumula em `leads_raw.txt` (append). Guarde também o termo de busca usado — útil para rastrear a fonte.

### 4. Leads sem nome

Algumas empresas aparecem com telefone mas sem nome ("Nenhuma avaliação"). Para identificar:

- Busque no output do `read` as linhas próximas do endereço/telefone (ex.: `grep -B8 "<telefone>"`), ou
- Abra o perfil: clique no link da empresa no snapshot e leia o painel de detalhes (`agent-browser read`), ou
- Procure o endereço no output com contexto maior (`grep -B12 "<endereço>"`)

### 5. Falsos positivos

Nem todo resultado pertence ao nicho (ex.: na busca "solar Imperatriz" apareceu uma engarrafadora de Coca-Cola). Regras:

- Confira a **categoria** do Maps ("Empresa de energia solar" vs "Fornecedor de equipamentos", etc.) — categorias relacionadas contam (fornecedor, instalador, serviço), categorias alheias descartam
- Em dúvida, abra o perfil da empresa para ver a categoria
- Descartados vão para `descartados.txt` com o motivo

### 6. Deduplicação

A mesma empresa aparece em várias variações de busca (patrocinado + orgânico). Deduplique por **telefone** (mais confiável que nome — nomes variam, ex.: "Lúmen" vs "Tervos" para o mesmo número). O script `montar_planilha.py` já faz isso, mas confira manualmente duplicatas óbvias de nome com telefones diferentes (caso raro — use o endereço para decidir).

### 7. Completar telefones faltantes

Se um lead não tem telefone no resultado da lista:

- Abra o perfil no Maps (clique no link da empresa, leia o painel)
- O painel mostra o telefone mesmo quando a lista não mostra
- Se mesmo o perfil não tiver, deixe vazio e marque `sem_telefone` na coluna de status

### 8. Escolher o formato de entrega

**Pergunte ao usuário o formato do documento de entrega** — ofereça: `xlsx`, `csv`, `pdf`. Nunca entregue os 3 formatos de uma vez; gere só o escolhido. O formato vale também para a versão validada (etapa 9), então pergunte **uma única vez** e reutilize a escolha.

> Se o usuário responder com algo vago ("tanto faz", "o melhor"), escolha o mais útil para o uso declarado: `xlsx` para quem vai abrir/editar em planilha, `csv` para importar em sistemas/CRM, `pdf` para leitura/impressão/relatório. Explique sua escolha.

### 9. Gerar o documento de entrega

```bash
# use o python do venv da skill se ele existir (ver Bootstrap)
~/.agents/skills/prospector/.venv/bin/python ~/.agents/skills/prospector/scripts/montar_planilha.py leads_raw.txt --formato xlsx
# ou, se o usuário escolheu outro formato: --formato csv | --formato pdf
# ou: python3 ~/.agents/skills/prospector/scripts/montar_planilha.py leads_raw.txt --formato xlsx
```

Gera **apenas** `leads.xlsx`, `leads.csv` ou `leads.pdf` na mesma pasta, conforme a escolha do usuário, deduplicados por telefone.

### 10. Validar os números no WhatsApp (opcional, recomendado)

Os números vêm do perfil da própria empresa no Google Maps (confiável como fonte), mas **não são validados** — um número pode estar inativo, mudou de dono, ou o WhatsApp pode não reconhecer. A validação real só acontece com o WhatsApp Web **logado**.

#### Reusar a sessão do WhatsApp do Chrome do usuário (recomendado)

O usuário provavelmente já tem o WhatsApp logado no Google Chrome dele. Em vez de escanear QR code de novo, o script pode reusar esse perfil. Fluxo:

1. **Identifique o perfil certo:** rode `agent-browser profiles` para listar os perfis do Chrome (ex.: `Default`, `Profile 2 (Suporte)`, `Profile 4 (ezequiel)`). Pergunte ao usuário **qual perfil tem o WhatsApp logado** — não adivinhe.
2. **Peça para fechar o Chrome:** o perfil fica **bloqueado enquanto o Chrome roda** — o agent-browser não consegue abrir o mesmo perfil em paralelo. Peça ao usuário: *"Feche o Google Chrome antes de eu rodar a validação. Depois pode reabrir."* Aguarde a confirmação antes de continuar.
3. **Rode o script com `--perfil`:** passe o nome exato do perfil (veja abaixo).

**Passo a passo que você deve executar:**
```bash
# 1. Listar os perfis e confirmar com o usuário qual tem o WhatsApp
agent-browser profiles

# 2. Após o usuário fechar o Chrome, rodar a validação com o perfil (mesmo --formato da etapa 8)
~/.agents/skills/prospector/.venv/bin/python ~/.agents/skills/prospector/scripts/validar_whatsapp.py leads.csv --formato xlsx --perfil "Profile 2"
```

> **Se o Chrome estiver aberto:** o script/agent-browser vai falhar ou mostrar sessão vazia. Pare, peça para fechar o Chrome e rode de novo. Nunca rode o script enquanto o Chrome estiver usando o perfil.

#### Alternativa: escanear o QR code uma vez

Se o usuário não quiser fechar o Chrome, ou não houver perfil logado:

1. Abra `https://web.whatsapp.com` com agent-browser e peça que o usuário escaneie o QR code (WhatsApp do celular → Aparelhos conectados → Conectar um aparelho)
2. Confirme a sessão antes de rodar o script
3. Rode o script **sem** `--perfil`

**Confirmando a sessão:** `agent-browser snapshot` deve mostrar a interface do WhatsApp (lista de conversas, "Pesquisar ou começar uma nova conversa"), não a tela de login. O script faz essa pré-checagem automaticamente e marca tudo como `nao_logado` se não houver sessão — sem gastar volume de validação à toa.

**Rode a validação:**
```bash
# use o python do venv da skill se ele existir (ver Bootstrap)
# passa o mesmo --formato escolhido na etapa 8
~/.agents/skills/prospector/.venv/bin/python ~/.agents/skills/prospector/scripts/validar_whatsapp.py leads.csv --formato xlsx --perfil "Profile 2"
```

Opções do script:
- `--perfil "<nome>"` — reusa o perfil do Chrome com o WhatsApp logado (precisa do Chrome fechado)
- `--limite N` — valida no máximo N números (ordem do CSV)
- `--amostra N [--seed X]` — valida N números aleatórios (amostragem)
- `--intervalo S` — pausa entre validações em segundos (default 4; aumenta se houver alerta anti-bot)
- `--formato csv|xlsx|pdf` — formato(s) de saída (default: os 3). Prefira o **mesmo formato escolhido na etapa 8**.
- `saida_prefixo` opcional como 2º argumento (default: `leads_validados`)

Gera `leads_validados.<formato>` com as colunas extras:
- `status_whatsapp`: `ativo` | `inativo` (dialog "o número X não está no WhatsApp") | `sem_numero` | `errado` (formato inválido) | `nao_logado`
- `nome_whatsapp`: o nome do perfil exibido no chat — **compare com o nome da empresa**: nomes iguais/semelhantes confirmam pertencimento; nomes estranhos (ex.: nome de pessoa quando a empresa é CNPJ) merecem conferência manual
- `validacao`: detalhe da checagem

**Limite de atenção**: validação automática dispara alerta anti-bot do WhatsApp em volume alto. Para lotes grandes (>50), valide por amostragem (`--amostra`) ou em rodadas espaçadas (`--intervalo`), e sempre informe o usuário dos riscos de bloqueio da conta dele.

Se o usuário não quiser logar, entregue a planilha com aviso de que os números **não foram validados** — origem confiável (Maps), mas atividade/dono não confirmados.

**Saídas da validação** (na mesma pasta do `leads.csv`, no formato escolhido):

- `leads_validados.csv` — CSV com colunas extras `status_whatsapp`, `nome_whatsapp`, `validacao` e `link_whatsapp`
- `leads_validados.xlsx` — planilha com link clicável do WhatsApp na coluna `link_whatsapp`
- `leads_validados.pdf` — relatório com cabeçalho, resumo por status e tabela com links clicáveis

Entregue **apenas o formato escolhido na etapa 8** (o `--formato` passado ao script).

A coluna `link_whatsapp` traz `https://wa.me/<numero>` **sem mensagem pré-definida** e só é preenchida para números com WhatsApp confirmado (`status_whatsapp = ativo`). Para números de 10 dígitos, a validação testa as variações de celular/fixo antes de classificar.

## Saída

**Colunas das planilhas:** `nome | telefone | endereco | categoria | busca (termo que encontrou) | status`

Status possíveis: `novo`, `duplicado` (removido), `descartado` (fora do nicho), `sem_telefone`, `sem_nome`.

**Relatório final** para o usuário (sempre):
- Total de leads únicos coletados
- Quantos descartados (falsos positivos) e quantos duplicados
- Caminho do(s) arquivo(s) de entrega gerado(s) no formato escolhido (`leads.xlsx`, `leads.csv` ou `leads.pdf`)
- Se a validação rodou: quantos ativos, quantos inativos, quantos com nome de perfil divergente do nome da empresa
- Se saturado antes do alvo, avisar o total real do mercado

## Saída de WhatsApp/contato

A planilha contém telefones prontos para uma ferramenta escolhida pelo usuário. A skill **não envia mensagens** e não deve oferecer automação de disparos. Se o usuário pedir mensagens, explique que isso está fora do escopo e entregue apenas os dados/roteiros, sem abrir um fluxo de envio.

## Troubleshooting

Veja `references/troubleshooting.md` para: captchas em buscadores, Instagram pedindo login, Maps não carregando, painel de detalhes não abrindo, deduplicação em casos estranhos, e problemas na validação de WhatsApp (sessão expirada, bloqueio, nome divergente).
