# Troubleshooting

Sintomas que já foram observados na prática e como resolver.

## Buscadores com captcha (Google, DuckDuckGo, Bing, Yandex)

**Sintoma**: página "sorry", "Are you not a robot?", desafio de pato do DuckDuckGo, "Resolva o desafio abaixo" do Bing.

**Causa**: todos os buscadores gerais detectam automação e bloqueiam. Não é erro da skill.

**Solução**: usar apenas o Google Maps (`google.com/maps/search/...`), que funciona sem login e sem captcha. Se o usuário insistir em um buscador, explique que o Maps é a fonte confiável — buscadores são perda de tempo em automação.

## Instagram pedindo login

**Sintoma**: `instagram.com/explore/search` redireciona para `/accounts/login/`.

**Solução**: pular Instagram. A skill não usa Instagram. O Maps já cobre o mercado local.

## Maps não carrega ou mostra "visualização limitada"

**Sintoma**: mapa vazio, painel lateral "Esta é uma visualização limitada do Google Maps", ou resultados sumindo.

**Solução**:
- Espere 3-5s após `open` antes de ler (o Maps renderiza assíncrono)
- Reabra a URL da busca (`agent-browser open "https://www.google.com/maps/search/..."`)
- Se aparecer "Fazer login", siga sem login — a visualização limitada ainda mostra a lista de resultados com telefones

## Leads sem nome no texto

**Sintoma**: no output do `read` a empresa tem telefone e endereço mas o nome não aparece (linha "Nenhuma avaliação" ou nome duplicado da empresa anterior).

**Solução**: procure no output o contexto do endereço ou telefone:
```bash
agent-browser read | grep -B8 "<telefone-ou-endereco>"
```
Ou abra o perfil: snapshot → clique no link da empresa → `agent-browser read` mostra o painel com o nome. O nome também costuma aparecer em minúsculas (ex.: "solar imperatriz - mac solar") e o awk do extrair_leads não captura — capture manualmente nesses casos.

## Falsos positivos (fora do nicho)

**Sintoma**: resultado que não pertence ao nicho (ex.: "Solar BR Coca-Cola" apareceu em busca de energia solar; "Florescer Negócios" patrocinado se passando por "Star Nova Energia Solar").

**Solução**: sempre conferir a **categoria** no output ("Empresa de energia solar", "Fornecedor de equipamentos...", etc.). Categorias de fornecedor/serviço contam; categorias alheias descartam. Em dúvida, abra o perfil. Registre no `descartados.txt` com motivo.

## Patrocinado duplicando empresa orgânica

**Sintoma**: mesma empresa aparece 2x (uma com "Patrocinado", uma orgânica) com o mesmo telefone.

**Solução**: normal — a deduplicação por telefone resolve. Não descarte nenhuma das duas no meio da coleta.

## Telefone ausente na lista mas presente no perfil

**Sintoma**: resultado sem telefone na lista de resultados.

**Solução**: abra o perfil da empresa (clique no link → painel de detalhes). O painel mostra o telefone que a lista omite. Se nem o perfil tiver, deixe vazio e marque `sem_telefone`.

## Mercado saturado antes da meta

**Sintoma**: variações de busca repetem as mesmas empresas.

**Solução**: não invente leads. Informe o usuário do total real (~X empresas) e sugira expandir o raio (cidades vizinhas) ou o nicho (fornecedores, instaladores).

## agent-browser não instalado

**Sintoma**: `command not found: agent-browser`.

**Solução**: `npm i -g agent-browser && agent-browser install`. Se o npm não existir, o usuário precisa instalar Node.js manualmente (pode exigir sudo — pause e peça).

## Validação de WhatsApp

### `nao_logado` em todos os números

**Causa**: sessão do WhatsApp Web expirou ou nunca foi criada.

**Solução**: use `--perfil "<nome>"` com o perfil do Chrome que tem o WhatsApp logado (o Chrome precisa estar fechado). Ou abra `https://web.whatsapp.com` no navegador da automação e peça ao usuário para escanear o QR code. Só depois rode o `validar_whatsapp.py` de novo.

### `ativo` mas `nome_whatsapp` vazio

**Causa**: o chat abriu mas a extração do nome do header falhou (layout diferente, nome como StaticText aninhado).

**Solução**: confira manualmente abrindo o número no navegador e lendo o header do chat. O nome no perfil do Maps serve como referência.

### Número marcado `inativo` mas o negócio existe

**Possibilidades**: o número mudou (comum em pequenos negócios), o WhatsApp não reconhece o formato, ou é um fixo que não usa WhatsApp. Confira o número no perfil do Maps antes de descartar; marque para conferência manual em vez de remover silenciosamente.

### Nome do perfil divergente do nome da empresa

**Causa provável**: número pessoal de funcionário, dono usa o WhatsApp pessoal, ou o número mudou de dono. Não descarte — o dono pode responder de um número pessoal. Sinalize no relatório para o usuário decidir.

### Bloqueio/alerta anti-bot do WhatsApp

**Causa**: volume alto de validações em sequência.

**Sintoma**: página de captcha, mensagem "número temporariamente bloqueado", ou a validação passa a retornar `inativo` para tudo.

**Solução**: pare, valide por amostragem ou em lotes espaçados, e avise o usuário que a conta dele pode ser sinalizada. Não insista.

## Chrome/Chromium ausente

**Sintoma**: erro ao abrir a primeira página.

**Solução**: `agent-browser install` baixa o Chromium. Se já houver Google Chrome no sistema, o agent-browser o usa.

## Perfil do Chrome bloqueado ao usar --perfil

**Sintoma**: o agent-browser não abre o perfil ou o WhatsApp aparece sem sessão quando o Chrome está aberto.

**Causa**: o Chrome bloqueia o perfil enquanto está rodando; o agent-browser não consegue abrir o mesmo perfil em paralelo.

**Solução**: peça ao usuário para fechar o Chrome antes de rodar com `--perfil`. Depois da validação, ele pode reabrir.
