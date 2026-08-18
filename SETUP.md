# Setup — OpenCode (reprodução em outro PC)

> Guia para reconstruir o ambiente OpenCode do Ezequiel em uma máquina nova.
> Versão verificada em 17/ago/2026.

## Ambiente atual (referência)

| Item | Valor |
| --- | --- |
| OpenCode | `1.18.18` |
| Binário | `~/.opencode/bin/opencode` |
| Node | `v24.18.1` |
| npm | `11.16.0` |
| Providers logados | `deepseek`, `openai` |

---

## 1. Caminho rápido (recomendado): copiar o ambiente

O jeito mais fiel é copiar os diretórios de um backup/pendrive da máquina atual:

```bash
# config global (opencode.jsonc + commands + plugin)
cp -r ~/.config/opencode ~/.config/

# skills auto-carregadas pelo opencode (vindas de ~/.claude e ~/.agents)
cp -r ~/.claude/skills ~/.claude/
cp -r ~/.agents/skills ~/.agents/

# projeto (config, commands, AGENTS.md, skills de projeto)
#   -> copiar a pasta do projeto (ex.: Opencode/) inteira
```

O plugin **superpowers** é baixado de novo automaticamente no primeiro start
(fica em `~/.cache/opencode/packages/`).

---

## 2. Instalação do OpenCode

```bash
curl -fsSL https://opencode.ai/install | bash
# instala em ~/.opencode/bin/opencode (adicione ao PATH se não estiver)
opencode --version
```

Requisitos: Node ≥ 20, npm, git.

---

## 3. Login nos providers

O OpenCode guarda as chaves em `~/.local/share/opencode/auth.json` — não
copiar esse arquivo entre máquinas; fazer login de novo:

```bash
opencode auth login
# selecionar "deepseek" e colar a API key
# selecionar "openai" e colar a API key
```

Verificação: `opencode auth list` deve mostrar `deepseek` e `openai`.

---

## 4. Config global — `~/.config/opencode/opencode.jsonc`

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "plugin": ["superpowers@git+https://github.com/obra/superpowers.git"]
}
```

Comandos globais em `~/.config/opencode/command/`:

- `brandkit.md` — identidade visual (⚠️ depende da skill `brand-designer`,
  que foi **removida**; manter apenas se reinstalar a skill)
- `prospector.md` — prospecção de leads no Google Maps

---

## 5. Plugin superpowers

```bash
opencode plugin add superpowers@git+https://github.com/obra/superpowers.git
```

Traduz as skills do `obra/superpowers` (brainstorming, systematic-debugging,
test-driven-development, writing-plans, etc.).

---

## 6. Skills instaladas de repositórios

O OpenCode **carrega automaticamente** skills de `~/.claude/skills/` e
`~/.agents/skills/`. As instalações abaixo usam o CLI `skills`:

```bash
# anthropics/skills → docx, pdf, pptx, xlsx, mcp-builder, skill-creator, frontend-design
npx skills add anthropics/skills

# vercel-labs/agent-skills → deploy-to-vercel, vercel-cli-with-tokens,
#   vercel-composition-patterns, vercel-optimize, vercel-react-best-practices,
#   vercel-react-native-skills, vercel-react-view-transitions
npx skills add vercel-labs/agent-skills

# vercel-labs/skills → find-skills, web-design-guidelines, writing-guidelines
npx skills add vercel-labs/skills

# andrej-karpathy (5 variações)
npx skills add opendemon/andrej-karpathy-skill
npx skills add alchaincyf/karpathy-skill
npx skills add duolahypercho/andrej-karpathy-skills
npx skills add szkocot/andrej-karpathy-skills
npx skills add learnprompt/andrej-karpathy-skills

# caveman suite (caveman, caveman-commit, caveman-review, caveman-help,
#   caveman-compress, cavecrew)
npx skills add JuliusBrussee/caveman

# task-observer (one skill to rule them all)
npx skills add rebelytics/one-skill-to-rule-them-all

# agent-browser (automação de navegador)
npm i -g agent-browser
npx skills add agent-browser

# impeccable e ui-ux-pro-max (via marketplace find-skills)
npx skills find impeccable
npx skills find ui-ux-pro-max
```

---

## 7. Skills próprias (GitHub)

As skills criadas por você estão em
[github.com/ezequielmotafreire/Skills-Querith-Group](https://github.com/ezequielmotafreire/Skills-Querith-Group)
(público). Para restaurar:

```bash
git clone https://github.com/ezequielmotafreire/Skills-Querith-Group.git

# prospector → pasta de skills globais
cp -r Skills-Querith-Group/prospector ~/.agents/skills/

# business-plan → pasta de skills do projeto (ou ~/.agents/skills se preferir global)
cp -r Skills-Querith-Group/business-plan <projeto>/.agents/skills/
```

Ambiente Python do prospector (o `.venv` não vai para o git — recriar):

```bash
cd ~/.agents/skills/prospector
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
```

---

## 8. Config e comandos do projeto

Arquivos da pasta do projeto (ex.: `Opencode/`):

| Arquivo | Papel |
| --- | --- |
| `opencode.json` | Config do projeto (hoje só `$schema`) |
| `AGENTS.md` | Regras do agente: skills sempre mostrando busca antes de instalar, não usar sudo, não iniciar Git por padrão, paletas próprias em projetos visuais, planilhas em `~/Downloads` |
| `.opencode/command/business-plan.md` | Comando `/business-plan` |
| `.opencode/commands/find-skills.md` | Comando `/find-skills` |
| `.claude/skills/`, `.agents/skills/` | Skills do projeto (karpathy, docx, pdf, pptx, xlsx, vercel-*, etc.) |
| `SETUP.md` | Este arquivo |

---

## 9. Checklist de verificação (na máquina nova)

```bash
opencode --version                # 1.18.18
opencode auth list                # deepseek, openai
ls ~/.claude/skills ~/.agents/skills   # skills presentes
opencode                          # abrir e checar /skills e /mcp
```

Ao abrir o OpenCode:

- Plugin superpowers carregado (sem erro de plugin no start)
- Skills aparecem listadas
- `/prospector`, `/business-plan`, `/find-skills`, `/brandkit` funcionam
- Teste rápido: `npx skills` resolve sem erro

---

## 10. Notas

- `brand-designer` foi **removida** (qualidade abaixo do esperado). O comando
  global `brandkit.md` ainda a referencia — decidir se reinstala a skill ou
  apaga o comando.
- As skills instaladas vivem em `~/.claude/skills` e `~/.agents/skills`
  (auto-load). Não há necessidade de configurar `skills.paths` no
  `opencode.json`.
- Chaves de API **nunca** devem ser copiadas entre máquinas — sempre
  `opencode auth login` de novo.
