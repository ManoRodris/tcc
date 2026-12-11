# Etapa 3: Dados do IBGE (Bahia)

## Como executar (a partir da pasta `TCC/`)

```powershell
python -I scripts/02_ibge/01_baixar_sidra.py dados/brutos/ibge/sidra 29
```

```powershell
python -I scripts/02_ibge/02_montar_ibge.py dados/brutos/ibge/sidra dados/brutos/ibge/municipios_ibge.json docs/renaest_dabertos_20261112/Localidade_DadosAbertos_20261112.csv dados/finais/ibge
```

```powershell
python -I scripts/02_ibge/03_comparar_pop_renaest.py docs/renaest_dabertos_20261112/Localidade_DadosAbertos_20261112.csv dados/finais/ibge/populacao_pib_BA_2018_2026.csv dados/finais/ibge/comparacao_pop_renaest_ibge.txt
```

O argumento `29` é o código IBGE da Bahia. Trocando-o, o mesmo download serve para outra UF.

## Tabelas do SIDRA usadas

| Arquivo | Tabela | Conteúdo | Período |
|---|---|---|---|
| `pop_estimada` | 6579 | População residente estimada | 2018–2021, 2024–2026 (não há estimativa em 2022 e 2023) |
| `censo2022_pop` | 4709 | Censo 2022: população, variação absoluta desde 2010 (compatibilizada) e taxa de crescimento | 2022 |
| `sexo_idade` | 9514 | Censo 2022: população por sexo e grupo quinquenal de idade | 2022 |
| `instrucao` | 10061 | Censo 2022: pessoas de 25 anos ou mais por nível de instrução | 2022 |
| `alfabetizacao` | 9543 | Censo 2022: taxa de alfabetização (15 anos ou mais) por sexo | 2022 |
| `urbanizacao` | 9923 | Censo 2022: população urbana e rural | 2022 |
| `pib` | 5938 | PIB municipal a preços correntes (mil R$) | 2018–2023 (último divulgado) |

## Saídas (`dados/finais/ibge/`, separador `;`)

### `dim_municipio_BA.csv`: 1 linha por município (417)

| Coluna | Descrição |
|---|---|
| `codigo_ibge`, `municipio`, `uf` | identificação (código de 7 dígitos, chave de integração) |
| `regiao_intermediaria`, `regiao_imediata` | divisão regional do IBGE (2017), útil para agregar e mapear |
| `regiao_metropolitana` | município da RM, conforme a tabela Localidade do RENAEST |
| `pop_censo2022`, `pop_censo2010` | população nos Censos (2010 compatibilizada com a malha de 2022) |
| `tx_cresc_anual_2010_2022` | crescimento geométrico anual (%) |
| `pct_homens`, `razao_sexo` | composição por sexo (razão = homens por 100 mulheres) |
| `pct_0_14`, `pct_15_29`, `pct_30_59`, `pct_60_mais` | estrutura etária (% da população) |
| `pct_homens_15_29` | % da população formada por homens de 15 a 29 anos, o grupo de maior risco no trânsito |
| `pct_homens_18_59_aprox` | homens de 20 a 59 anos (aproximação de 18–59 com grupos quinquenais) |
| `razao_dependencia` | (0–14 + 65 ou mais) / 15–64 × 100 |
| `pct_urbana` | % da população em situação urbana |
| `pct_sem_instr_fund_incompleto` … `pct_superior_completo` | nível de instrução das pessoas de 25 anos ou mais (%) |
| `tx_alfabetizacao`, `_homens`, `_mulheres` | taxa de alfabetização de pessoas de 15 anos ou mais (%) |
| `pib_per_capita_medio_2018_2023` | média do PIB per capita (R$ correntes) |

### `populacao_pib_BA_2018_2026.csv`: município × ano (417 × 9)

| Coluna | Descrição |
|---|---|
| `pop_estimativa_oficial` | estimativa oficial do IBGE (Censo em 2022; vazio em 2023) |
| `pop_analise` | **série recomendada para as taxas** (ver abaixo) |
| `fonte_pop_analise` | origem de cada valor de `pop_analise` |
| `pib_mil_reais`, `pib_per_capita_reais` | PIB e PIB per capita (sobre `pop_analise`); vazio de 2024 em diante |

### `sexo_idade_BA_censo2022.csv`

População por município, sexo e grupo quinquenal, para calcular taxas por idade e sexo e para padronização etária.

## Decisões e ressalvas sobre a população

1. **As estimativas oficiais de 2018–2021 superestimam a população.** Elas são projeções a partir do Censo 2010 e ficaram acima do Censo 2022: a Bahia aparece com 14,99 mi em 2021 contra 14,14 mi no Censo, e Salvador com 2,90 mi contra 2,42 mi. Por isso, em `pop_analise` os anos de 2018–2021 são interpolados geometricamente entre os Censos de 2010 e 2022.
2. **2023 não tem estimativa oficial.** O valor é interpolado entre o Censo 2022 e a estimativa de 2024.
3. **Há uma quebra entre 2022 e 2024.** As estimativas de 2024 em diante incorporam o ajuste de cobertura pós-censo do IBGE e ficam cerca de 5% acima do Censo 2022 (BA: 14,14 → 14,85 mi; Salvador: 2,42 → 2,57 mi). Taxas por habitante calculadas para 2024–2026 ficam um pouco "diluídas" em relação a 2018–2022. Discuta isso com o orientador e cite na seção de limitações.
4. **A população da tabela Localidade do RENAEST não deve ser usada.** No total da Bahia ela acompanha as estimativas oficiais, mas por município diverge cada vez mais a partir de 2023 (mediana de 9% em 2026, máximo de 130%) e muda de valor todo mês. Ver `comparacao_pop_renaest_ibge.txt`.
5. **As variáveis do Censo 2022 entram como características fixas do município.** O ano de referência é 2022, que fica no meio da série. Isso responde à pergunta do orientador sobre o descompasso temporal (ver o plano, seção 2.2).
