# Variações de busca

O Google Maps mostra ~5-10 resultados por termo, e termos diferentes revelam empresas diferentes do mesmo mercado. Para saturar o nicho, rode múltiplas variações.

## Como gerar variações

1. **Sinônimos do serviço**: para cada palavra-chave do nicho, pense em como o cliente chamaria o serviço:
   - energia solar → `placa solar`, `fotovoltaica`, `painel solar`, `instalador solar`, `usina solar`, `gerador solar`, `energia renovavel`
   - clínicas → `dentista`, `odontologia`, `clinica odontologica`, `ortodontista`, `implantodontia`
   - academias → `academia`, `ginastica`, `musculacao`, `crossfit`, `personal trainer`
   - restaurantes → `restaurante`, `lanchonete`, `pizzaria`, `hamburgueria`, `churrascaria`, `delivery`
   - salões → `salão de beleza`, `cabeleireiro`, `barbearia`, `estetica`, `manicure`
2. **Papel no mercado**: além de quem vende direto, busque fornecedores, instaladores, serviços relacionados, distribuidores:
   - `fornecedor <nicho>`, `instalador <nicho>`, `servico de <nicho>`, `loja de <nicho>`
3. **Palavras da categoria do Maps**: o Maps rotula categorias ("Empresa de energia solar", "Fornecedor de equipamentos a energia solar"). Use esses rótulos como termos.
4. **Termos genéricos**: às vezes um termo amplo (`solar`, `clínica`) revela empresas que os termos específicos não mostram. Cuidado: termo amplo também traz falsos positivos (veja SKILL.md, passo 5).

## Ordem recomendada

1. Termo principal (`<nicho> <cidade>`)
2. Sinônimos do serviço (um por busca)
3. Papel no mercado (fornecedor, instalador, serviço)
4. Termo genérico (último — mais ruído)

## Critério de parada

Pare quando 3 variações seguidas não trouxerem nenhuma empresa nova. O mercado está saturado — informe ao usuário em vez de continuar buscando.

## Fonte dos dados

Os telefones vem do texto do painel de resultados do Maps (`agent-browser read`). Endereços aparecem na mesma linha da categoria. Leads sem telefone na lista podem ter telefone no painel de detalhes do perfil (abra a empresa e leia o painel).
