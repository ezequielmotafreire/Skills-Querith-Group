#!/usr/bin/env bash
# extrair_leads.sh — extrai "nome<TAB>telefone<TAB>endereco<TAB>categoria" do output do Google Maps
# Uso: agent-browser read | extrair_leads.sh [termo_de_busca]
# Separador é TAB (nomes de empresa podem conter "|", mas nunca TAB).
#
# Formato típico do output (linhas uma por linha):
#   Nome da Empresa
#   Nome da Empresa          (repetido)
#   4,9                      (nota — ignorada)
#   Categoria · endereço     (categoria separada do endereço por "·")
#   Aberto · Fecha 22:00     (horário — sem telefone às vezes)
#   Fechado · Abre ... · (99) 99999-9999   (horário com telefone)
#
# Regras:
#  - Nome: linha que começa com maiúscula/dígito, sem "·", sem horário/telefone, curta e sem marcadores de UI
#  - Categoria/endereço: linha com "·" que não é horário; primeira parte = categoria, resto = endereço
#  - Telefone: "(XX) XXXXX-XXXX" em qualquer linha
#  - Imprime o lead acumulado quando encontra telefone, ou quando um novo nome aparece (leads sem telefone)
set -u

TERMO="${1:-}"

awk -v termo="$TERMO" '
function imprimir() {
    if (nome != "" && (categoria != "" || endereco != "")) {
        print nome "\t" telefone "\t" endereco "\t" categoria (termo != "" ? "\t" termo : "")
    }
    nome = ""; telefone = ""; endereco = ""; categoria = ""
}

# nome: maiúscula/dígito no início, sem separadores de dados, sem nota (ex.: "4,9")
$0 ~ /^[[:alpha:][:digit:]FT&]/ && $0 !~ /·|\([0-9]{2}\)|Fechado|Aberto|Fecha|^[-. ]|Website|Rotas|Salvos|Recentes|Classifica|Compartilhar|Resultados|Saiba mais|Aproveite|Atualizar|Voltar|Arraste|Nenhuma avaliação|Ver fotos|Visão geral|Sobre|Fazer login|Baixar o|Mostrar|Diminuir|Aumentar|Pesquisar|Foto de/ && $0 !~ /^[0-9],[0-9]+$/ && length($0) > 2 {
    # linha repetida = confirmação do mesmo nome; nome novo = fecha o lead anterior
    if ($0 != nome) {
        imprimir()
    }
    nome = $0
    next
}

# categoria e endereço: "Categoria · endereço" (não é horário)
$0 ~ /·/ && $0 !~ /^[[:space:]]*Fechado|^[[:space:]]*Aberto|^[[:space:]]*Fecha|—/ {
    split($0, partes, "·")
    categoria = partes[1]
    gsub(/^[[:space:]]+|[[:space:]]+$/, "", categoria)
    endereco = ""
    for (i = 2; i <= length(partes); i++) {
        v = partes[i]
        gsub(/^[[:space:]]+|[[:space:]]+$/, "", v)
        # partes sem letras ASCII são emojis/ícones do Maps — descarte (não use faixas À-ÿ no regex:
        # o mawk as interpreta por bytes e casa os ícones PUA)
        if (v ~ /[A-Za-z]/) {
            endereco = endereco (endereco == "" ? "" : " · ") v
        }
    }
    next
}

# telefone em qualquer linha (ex.: "Fechado · Abre ter. às 08:00 · (99) 99999-9999")
$0 ~ /\([0-9]{2}\) [0-9-]+/ {
    telefone = $0
    sub(/^.*· /, "", telefone)
    imprimir()
    next
}

END { imprimir() }
' | sort -u
