# Plano de trabalho do TCC

**Título provisório:** Dinâmica dos acidentes de trânsito na Bahia: uma análise das relações entre frota de veículos, características socioeconômicas e condições territoriais.

**Recorte:** Bahia, de jan/2018 a jul/2026, nas escalas de município × mês e município × ano.

> Este documento parte do diagnóstico que rodei nos arquivos de `docs/` (RENAEST de 12/11/2026 e Senatran de out/2026) e das orientações em `docs/orientacoes.pdf`. Os números abaixo saíram dos scripts em `scripts/00_diagnostico/`.

---

## 1. Diagnóstico das bases baixadas

### 1.1 Inventário

| Arquivo | Tamanho | Registros | Grão (o que é 1 linha) | Chave |
|---|---|---|---|---|
| `Acidentes_DadosAbertos` | 2,8 GB | 8.866.615 (BA: 339.337) | 1 acidente | `num_acidente`, `chv_localidade`, `codigo_ibge` |
| `Vitimas_DadosAbertos` | 1,9 GB | 13.524.029 (BA: 369.987) | 1 envolvido | `num_acidente`, `chv_localidade` |
| `TipoVeiculo_DadosAbertos` | 348 MB | 10.647.100 | 1 tipo de veículo por acidente | `num_acidente` |
| `Localidade_DadosAbertos` | 47 MB | 576.491 (BA: 43.054) | município × mês | `chv_localidade` |
| `Frota_por_uf_e_tipo_..._Outubro_2026.xlsx` | 31 KB | 27 UFs + regiões | UF (**só out/2026**) | nome da UF |
| `Frota_por_municipio_e_tipo_Outubro_2026.xlsx` | 737 KB | 5.572 municípios (BA: 417) | município (**só out/2026**) | **UF + nome**, sem código IBGE |
| IBGE | — | — | — | **Ainda não baixado** |

**Como a chave `chv_localidade` é formada:** UF + código IBGE de 7 dígitos + AAAAMM. Exemplo: `BA2927408202401` é Salvador em jan/2024. Essa chave é a espinha dorsal da integração (ver seção 2).

### 1.2 Achados importantes (para discutir com o orientador)

1. **A base de acidentes da Bahia tem uma quebra estrutural em 2025.** Até fev/2025 a média é de cerca de 4.000 a 5.000 acidentes por mês. A partir de mar/2025 cai para cerca de 800, e em 2026 para cerca de 300 a 700.

   | Ano | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 (jan–jul) |
   |---|---|---|---|---|---|---|---|---|---|
   | Acidentes BA | 48.684 | 43.543 | 30.773 | 41.190 | 48.914 | 55.866 | 49.818 | 17.626 | 2.923 |
   | Óbitos BA | 3.191 | 3.031 | 2.585 | 3.503 | 1.716 | 1.416 | 1.762 | 259 | 108 |

   Isso é quase certamente uma mudança no **envio ou na coleta** de dados, não uma queda real. Uma hipótese a verificar é o novo modelo de coleta do RENAEST, que entrou em teste em 2024. A queda de óbitos a partir de 2022 também é suspeita. **Consequência:** a série temporal confiável provavelmente vai só até 2024 ou fev/2025, e o período posterior precisa ser tratado como incompleto. Recomendo validar os óbitos contra o **SIM/DATASUS** (CID-10 V01–V89, por município de ocorrência).

2. **A tabela `Localidade` do RENAEST já traz população, frota total e frota circulante por município e mês.** Ela tem exatamente 103 meses (jan/2018 a jul/2026), o mesmo período que o orientador pediu, e 418 entradas para a BA (417 municípios + "NAO INFORMADO"). Isso facilita muito a integração, porque a frota mensal já vem pronta para o denominador das taxas.
   - **Porém a população dessa tabela é incoerente.** Salvador aparece com 2,89 mi em jan/2018 e cai para 2,15 mi em jul/2026, variando mês a mês. Para comparação, o Censo 2022 contou cerca de 2,42 mi. **Use a população do IBGE, não a do RENAEST.**
   - A frota do RENAEST é **próxima, mas não idêntica** à do Senatran. A `frota_total` do RENAEST fica sistematicamente acima: +4,5% em jan/2018, diferença que cai de forma suave até +0,5% em 2026. Só 0,1% dos pares município-mês coincidem exatamente. A diferença provavelmente vem de definição ou data de corte diferentes, mas a origem é a mesma (RENAVAM). **Use uma única fonte de frota em todo o trabalho**; a recomendação é o Senatran, que é a publicação oficial e traz o detalhamento por tipo.

3. **A base do Senatran é um retrato de um único mês (out/2026).** Para montar a série jan/2018 a jul/2026 é preciso baixar os 103 arquivos mensais de cada tipo (UF e município). O arquivo municipal **não tem código IBGE**, então o cruzamento é por nome. Na BA, 4 nomes divergem do RENAEST:

   | Senatran | RENAEST | IBGE (oficial) |
   |---|---|---|
   | DIAS D'AVILA | DIAS D AVILA | Dias d'Ávila |
   | LAGEDO DO TABOCAL | LAJEDO DO TABOCAL | Lajedo do Tabocal |
   | MUQUEM DO SAO FRANCISCO | MUQUEM DE SAO FRANCISCO | Muquém do São Francisco |
   | SANTA TERESINHA | SANTA TEREZINHA | Santa Terezinha |

   O cruzamento com o código IBGE já está automatizado em `scripts/01_frota/03_padronizar_frota.py` para o Brasil inteiro. As correspondências não exatas ficam registradas em `dados/finais/frota/correspondencia_municipios_senatran_ibge.csv`.

   O ganho do Senatran sobre o RENAEST é a **frota por tipo de veículo**. A proporção de motocicletas é uma variável central para o Nordeste.

4. **O preenchimento das variáveis de condição na BA é muito pior que a média nacional.** Valores "NAO INFORMADO" ou "DESCONHECIDO":
   - `tp_cruzamento`, `tp_curva`, `lim_velocidade`: **100 %** sem informação. Descarte.
   - `ind_cantcentral` 99,99 %, `ind_guardrail` 97,8 %, `cond_meteorologica` 92,6 %, `cond_pista` 89,8 %, `tp_pista` 88,5 %, `ind_acostamento` 88 %, `tp_pavimento` 83,8 %, `tp_acidente` 80 %.
   - `fase_dia` 41 % e `hora_acidente` 41 % (valor `999999`).
   - `tp_rodovia`: 41 % sem informação, mas é a variável de via **mais aproveitável**. Taxa de letalidade: estadual 8,4 %, federal 6,5 %, municipal 1,6 %. Recomendo **manter** (é o ponto (4) "Discutir" do orientador).
   - O preenchimento **muda de ano para ano**. Por exemplo, `cond_meteorologica` é 0 % em 2018–2021 e `tp_rodovia` sobe de 32 % para 78 %. Comparações temporais dessas variáveis precisam ser feitas com cuidado.
   - **Latitude/longitude:** só 9 % dos registros da BA têm coordenada válida (o resto é `-0000000000`). Isso confirma a orientação (2): a análise espacial deve ser feita no nível **município** via `codigo_ibge` + malha do IBGE.

5. **Indicadores de gravidade:**
   - `qtde_acidente` é **sempre 1**. É um contador e não serve como variável explicativa.
   - `qtde_acid_com_obitos` é **binário** (0/1). São 16.344 acidentes fatais, ou 4,8 %, e é a melhor variável-resposta para a questão de gravidade.
   - Há 9.280 acidentes com `qtde_envolvidos = 0`. É uma inconsistência a tratar.

6. **Base de vítimas da BA:** `faixa_idade` 86 % sem informação, `genero` 32 %, `tp_envolvido` 83 %, `susp_alcool` 93 %, `equip_seguranca` 98,5 %. Ela serve para descrever o perfil das vítimas (sexo e gravidade da lesão são os campos mais úteis), mas **não sustenta** cálculo de taxas por faixa etária.

---

## 2. Como unificar as bases (respondendo às duas perguntas do orientador)

### 2.1 "Integra FROTA com IBGE ou IBGE com FROTA?"

**Nenhum dos dois diretamente.** O mais sólido é um **modelo dimensional (esquema estrela)**. As duas bases se ligam a dimensões comuns, e não uma à outra:

```
                 dim_municipio (IBGE)                      dim_tempo
                 codigo_ibge (7 díg.) PK                   ano, mes, ano_mes PK
                 nome, uf, regiao_metropolitana,           trimestre, flag_pandemia,
                 mesorregiao/reg. intermediária,           flag_quebra_serie
                 população (por ano), escolaridade,
                 sexo/idade, PIB, etc.
                        │                                       │
       ┌────────────────┼──────────────────────┬────────────────┤
       │                │                      │                │
fato_acidente     fato_vitima          fato_frota_mensal   (fato_obito_SIM
(1 linha/acidente) (1 linha/envolvido)  (município×mês×     — validação)
codigo_ibge,       num_acidente →       tipo_veiculo)
ano_mes, ...       fato_acidente        codigo_ibge, ano_mes
```

**A tabela-mestra de análise** (painel) é **município × mês**, que pode ser agregada para **município × ano**:

| codigo_ibge | ano_mes | n_acidentes | n_acid_fatais | n_obitos | n_feridos | frota_total | frota_moto | pct_moto | populacao | taxa_obitos_100mil_hab | taxa_acid_10mil_veic | ...variáveis IBGE |

- **Chave universal:** `codigo_ibge` (7 dígitos) + período. O RENAEST já usa essa chave, e o IBGE também. O Senatran entra **após** receber o código IBGE pelo cruzamento de nomes (normalizar maiúsculas e acentos e aplicar a tabela de exceções da seção 1.2).
- A `Localidade` do RENAEST pode servir de "esqueleto" do painel, porque já tem todas as combinações município × mês.

### 2.2 "Como vincular dados temporais com o IBGE, que não tem o mesmo período?"

Cada tipo de variável do IBGE tem uma periodicidade, e cada uma recebe um tratamento:

| Variável | Fonte | Periodicidade | Tratamento proposto |
|---|---|---|---|
| População total | IBGE – Estimativas populacionais (SIDRA 6579) + Censo 2022 | Anual (há lacunas no pós-censo; verificar quais anos existem) | Atribuir a mesma população a todos os meses do ano. Se faltar algum ano, interpolar linearmente entre os anos vizinhos. |
| População por sexo e faixa etária | Censo 2022 (SIDRA 9514); opcional: estimativas do Ministério da Saúde/DATASUS por município, sexo e idade (anuais) | Censo: pontual; MS: anual | Pontual → usar como **estrutura fixa** (ex.: % de homens de 15–29 anos). Se as estimativas anuais do MS estiverem disponíveis, usá-las. |
| Escolaridade | Censo 2022 – nível de instrução de pessoas com 25 anos ou mais (SIDRA 10061, confirmar o nível municipal); alfabetização | Pontual (2022; também 2010) | **Covariável estrutural fixa** do município. Opcional: interpolar 2010→2022 (justificar no texto). |
| Renda/PIB | PIB dos Municípios (SIDRA 5938) | Anual (defasagem de ~2 anos) | Usar o ano disponível mais próximo, ou a média do período. |
| Malha municipal | IBGE (via pacote `geobr`) | 2020/2022 | Mapas, vizinhança espacial (Moran/LISA). |

**Argumento metodológico:** características socioeconômicas mudam lentamente. Por isso, nos modelos **transversais** (município como unidade), elas podem entrar como **covariáveis fixas**, tendo 2022 como ano de referência, que cai no meio da série. A variação temporal fica com acidentes e frota, que são mensais. Há dois desenhos possíveis:

- **(a) Transversal:** taxa média 2018–2024 por município ~ variáveis do Censo 2022.
- **(b) Painel anual:** taxa por município-ano ~ frota, população e % de motos (variáveis que mudam no tempo) + covariáveis fixas do Censo. É possível usar efeitos aleatórios ou um modelo de contagem com offset.

> Atenção à **falácia ecológica** (Robinson, 1950): as correlações com o IBGE falam sobre **municípios**, não sobre indivíduos. Escreva assim: "municípios com menor escolaridade apresentam taxas maiores", e não "pessoas com menor escolaridade se acidentam mais".

---

## 3. Por onde começar: sequência de execução

A ordem segue a do orientador, com as tarefas detalhadas.

### Etapa 0. Organização do projeto (1–2 dias)
- Estrutura de pastas: `docs/` (originais, **nunca editar**), `dados/brutos/`, `dados/intermediarios/`, `dados/finais/`, `scripts/`, `figuras/`, `texto/`.
- Ferramenta: **Python 3.14** (decidido em 10/12/2026). As bibliotecas estão no `requirements.txt`; as das próximas etapas já estão listadas e comentadas, prontas para ativar. Os equivalentes às ferramentas de R do orientador são: `skimr` → `df.describe()` / `ydata-profiling`; `sidrar` → `scripts/02_ibge/01_baixar_sidra.py`; `geobr`/`sf` → `geopandas`; `spdep` → `libpysal` + `esda`.
- Repositório no GitHub: o `.gitignore` deixa de fora os dados de origem (RENAEST, planilhas do Senatran, downloads brutos) e as bases nacionais grandes, que são todos reproduzíveis pelos scripts. Ficam versionados os scripts, a documentação e as bases finais pequenas (recorte BA, UF, IBGE e relatórios): 29 arquivos, cerca de 9 MB.
- **Primeiro passo técnico:** converter os 4 CSVs do RENAEST para Parquet e filtrar a BA uma única vez. As consultas seguintes ficam muito mais rápidas.
- Versionar os scripts (git) e manter um **dicionário de dados** (planilha com variável, origem, tipo, % preenchido e decisão tomada).

### Etapa 1. Consolidar a frota do Senatran (2018–2026) ✅ concluída em 10/12/2026

> **Situação:** os 206 arquivos mensais foram baixados, padronizados e unificados (`scripts/01_frota/`, ver o README da pasta). As bases ficaram em `dados/finais/frota/`:
> - 103 meses × 27 UFs, e 103 meses × 5.571 municípios com código IBGE;
> - a Bahia tem 417 municípios em todos os meses;
> - a soma dos municípios bate 100% com o total por UF.
>
> Achados:
> - O **arquivo oficial de UF de fev/2024 está com defeito na fonte**: valores embaralhados entre as UFs e total Brasil igual ao de dez/2023. Esse mês foi reconstruído pela soma dos municípios (coluna `fonte = soma_municipios`).
> - Os arquivos de jan a mai/2019 às vezes vêm como página HTML; o download agora valida o conteúdo e baixa de novo.
> - Na Bahia, a proporção de motos (motocicleta + motoneta + ciclomotor) sobe de 36,4% (jul/2018) para 38,8% (jul/2026).

Passos executados:
1. Baixar os arquivos mensais de jan/2018 a jul/2026 (UF e município) das páginas anuais "Frota de Veículos" do gov.br/transportes. O portal dados.transportes.gov.br só traz arquivos por marca/modelo, de ~130 MB por mês, e não foi usado.
2. Escrever **uma função de leitura** que lide com as variações entre anos: linhas de cabeçalho diferentes (no arquivo atual o cabeçalho está na linha 3 e repetido na 4), nomes de colunas com e sem acento (`AUTOMÓVEL`/`AUTOMOVEL`, `CHASSI PLATAF`), formatos `.xls`/`.xlsx`/`.csv` e encoding latin1.
3. Gerar o **formato longo**: `ano | mes | uf | municipio | tipo_veiculo | qtde`.
4. Atribuir o `codigo_ibge` (normalização de nomes + tabela de exceções). **Validar** que os 417 municípios da BA aparecem em todos os 103 meses.
5. Conferir a frota total do Senatran contra a `frota_total` da `Localidade` do RENAEST, mês a mês.
6. Criar as variáveis derivadas: frota de motos (motocicleta + motoneta + ciclomotor), % de motos, veículos por 1.000 habitantes (taxa de motorização).

### Etapa 2. Diagnosticar e preparar a base de acidentes
1. Filtrar a BA e aplicar as exclusões do orientador: (1) `end_acidente` e `bairro_acidente`; (2) lat/long; (3) `num_end`, `cep`, `km`, `hora` (manter `fase_dia`), `ind_guardrail`, `ind_cantcentral`, `ind_acostamento`; e mais as 100 % vazias (`tp_cruzamento`, `tp_curva`, `lim_velocidade`).
2. Recodificar "NAO INFORMADO"/"DESCONHECIDO"/"DESCONHECIDAS" como `NA`.
3. Fazer uma **tabela de completude por ano** para cada variável. Ela entra no TCC como figura e justifica as escolhas.
4. **Investigar a quebra de 2025** com a série mensal. Definir o **período de análise** (proposta: jan/2018 a dez/2024 ou fev/2025) e documentar a decisão.
5. Validar os óbitos com o SIM/DATASUS (BA, por ano e município). Isso mede o sub-registro, que é discussão obrigatória em trabalhos com RENAEST.
6. Juntar `Vitimas` (sexo, gravidade, tipo de envolvido) e `TipoVeiculo` (indicador "acidente envolveu moto") via `num_acidente`.
7. Tratar inconsistências como `qtde_envolvidos = 0` e códigos IBGE `0`/"NAO INFORMADO".

### Etapa 3. Obter e preparar os dados do IBGE ✅ concluída em 10/12/2026

> **Situação:** 7 tabelas do SIDRA foram baixadas pela API para os 417 municípios da BA (`scripts/02_ibge/`, ver o README). As bases ficaram em `dados/finais/ibge/`:
> - `dim_municipio_BA.csv`: território, Censo 2022 (sexo, idade, urbanização, instrução, alfabetização) e PIB per capita, sem nenhum valor faltante;
> - `populacao_pib_BA_2018_2026.csv`: painel município × ano;
> - `sexo_idade_BA_censo2022.csv`: grupos quinquenais.
>
> Achados sobre a população:
> - As **estimativas oficiais de 2018–2021 superestimam a população** (BA 14,99 mi em 2021 contra 14,14 mi no Censo 2022; Salvador 2,90 contra 2,42 mi). A série para análise (`pop_analise`) usa interpolação entre os Censos de 2010 e 2022 nesses anos.
> - 2023 não tem estimativa oficial e foi interpolado.
> - **Há uma quebra de cerca de 5% entre 2022 (Censo) e 2024 (estimativa com ajuste de cobertura).**
> - A população do RENAEST por município diverge cada vez mais do IBGE a partir de 2023 (mediana de 9% em 2026). Fica confirmado que ela não deve ser usada.

Passos executados:
- Baixar pelo SIDRA (pacote `sidrar` em R, ou a API do SIDRA) para os 417 municípios da BA:
  - população anual (estimativas + Censo 2022);
  - população por sexo e idade (Censo 2022, tabela 9514);
  - nível de instrução de pessoas com 25 anos ou mais e taxa de alfabetização (Censo 2022);
  - opcionais: PIB per capita, grau de urbanização, IDHM (Atlas Brasil, de 2010; é antigo, então avalie se compensa usar).
- Montar a `dim_municipio` com `codigo_ibge` e as variáveis derivadas: % de homens de 15–29 anos, % sem instrução ou com fundamental incompleto, % com nível superior, etc.

### Etapa 4. Integrar todas as bases
- Agregar os acidentes para município × mês e fazer o *left join* com a frota (município × mês) e com o IBGE (município, e município × ano para a população).
- Checagens de integridade: número de linhas esperado (417 × 103), nenhum `codigo_ibge` sem correspondência, e totais conferindo antes e depois do join.
- Salvar a base unificada em Parquet e CSV, com o dicionário de dados.

### Etapa 5. Análises por questão de pesquisa

**Q1. Evolução temporal e padrões espaciais**
- Séries mensais: absolutas e **taxas** (acidentes por 10 mil veículos e óbitos por 100 mil habitantes).
- Decomposição STL (tendência e sazonalidade) e tendência por Mann-Kendall + inclinação de Sen.
- Efeito da pandemia em 2020 por **série temporal interrompida**.
- Mapas coropléticos por município, com **taxas suavizadas por Bayes empírico**. Isso é essencial porque muitos municípios pequenos têm taxas instáveis.
- Autocorrelação espacial: **I de Moran** global e **LISA** (*clusters* alto-alto/baixo-baixo).
- Comparar a RMS (Região Metropolitana de Salvador) com o interior (o campo `regiao_metropolitana` já existe).

**Q2. Condições associadas a acidentes mais graves**
- Variável-resposta: `acidente_fatal` (0/1) = `qtde_acid_com_obitos`. Métricas complementares: óbitos por acidente e feridos por acidente.
- Bivariada: letalidade (%) por categoria (`tp_rodovia`, `fase_dia`, `dia_semana`, `tp_acidente`, envolvimento de moto, ano), qui-quadrado e V de Cramér.
- Multivariada: **regressão logística** (razões de chance). Use apenas o subconjunto com as variáveis preenchidas e discuta o viés de seleção.
- Nível municipal: **regressão de Poisson/binomial negativa** para o número de óbitos, com offset log(população) ou log(frota).

**Q3. Vulnerabilidade dos usuários em relação ao sistema viário**
- Usuários vulneráveis: pedestres (atropelamentos e `tp_envolvido`), motociclistas (TipoVeiculo + % de motos na frota) e uso de capacete (com a ressalva de que o preenchimento é baixo).
- Tipo de via (`tp_rodovia`) × letalidade, cruzando com a malha rodoviária se der tempo (BRs e BAs).
- Condições meteorológicas e de pista: **análise apenas descritiva** e restrita a 2022 em diante, deixando explícita a limitação de preenchimento.
- Relação social (IBGE): correlação e regressão no nível municipal entre taxas e escolaridade, estrutura etária/sexo e motorização. Discutir a falácia ecológica.

### Etapa 6. Interpretação e redação
- Discutir os resultados à luz do referencial (lei de Smeed, abordagem Sistema Seguro, motocicletização no Nordeste).
- **A seção de limitações é obrigatória**: sub-registro, quebra de 2025, completude variável, população do RENAEST, falácia ecológica e MAUP.

### Ordem sugerida para começar **nesta semana**
1. Mostrar ao orientador os achados 1 (quebra de 2025), 2 (população incoerente do RENAEST) e 4 (completude). Eles mudam o escopo das questões Q2 e Q3.
2. Converter os CSVs para Parquet e criar o recorte da BA.
3. Automatizar o download e a padronização do Senatran (é a tarefa mais trabalhosa e sem dependências).
4. Em paralelo, baixar população e Censo 2022 no SIDRA.

---

## 4. Referencial teórico sugerido

Organizei as referências por eixo do trabalho. **Confira cada uma no original antes de citar** (ano, volume e páginas), seguindo a ABNT.

### 4.1 Trânsito como problema de saúde pública e políticas
- WORLD HEALTH ORGANIZATION. *Global status report on road safety 2023*. Geneva: WHO, 2023.
- PEDEN, M. et al. (ed.). *World report on road traffic injury prevention*. Geneva: WHO, 2004.
- ONU. Resolução A/RES/74/299 – *Improving global road safety* (Década de Ação pela Segurança no Trânsito 2021–2030), 2020.
- OECD/ITF. *Zero Road Deaths and Serious Injuries: Leading a Paradigm Shift to a Safe System*. Paris: OECD Publishing, 2016. (Abordagem **Sistema Seguro**)
- BRASIL. Lei nº 13.614, de 11 de janeiro de 2018. Cria o **PNATRANS** (Plano Nacional de Redução de Mortes e Lesões no Trânsito).
- CONTRAN. Resolução nº 808/2020. Dispõe sobre o **RENAEST** (base legal: CTB, art. 19). Use-a para descrever a fonte de dados.

### 4.2 Modelos explicativos dos acidentes
- HADDON JR., W. A logical framework for categorizing highway safety phenomena and activity. *Journal of Trauma*, v. 12, n. 3, p. 193–207, 1972. (**Matriz de Haddon**: humano × veículo × ambiente, o que estrutura bem as questões Q2 e Q3)
- SMEED, R. J. Some statistical aspects of road safety research. *Journal of the Royal Statistical Society, Series A*, v. 112, n. 1, p. 1–34, 1949. (**Lei de Smeed**: óbitos × frota × população, que é a base para relacionar frota e acidentes)
- KOPITS, E.; CROPPER, M. Traffic fatalities and economic growth. *Accident Analysis & Prevention*, v. 37, n. 1, p. 169–178, 2005. (Relação entre motorização, renda e mortalidade, a "curva de Kuznets" do trânsito)

### 4.3 Contexto brasileiro e nordestino
- BACCHIERI, G.; BARROS, A. J. D. Acidentes de trânsito no Brasil de 1998 a 2010: muitas mudanças e poucos resultados. *Revista de Saúde Pública*, v. 45, n. 5, p. 949–963, 2011.
- MORAIS NETO, O. L. et al. Mortalidade por acidentes de transporte terrestre no Brasil na última década: tendência e aglomerados de risco. *Ciência & Saúde Coletiva*, v. 17, n. 9, p. 2223–2236, 2012.
- CARVALHO, C. H. R. *Mortes por acidentes de transporte terrestre no Brasil: análise dos sistemas de informação do Ministério da Saúde*. Texto para Discussão 2212. Brasília: IPEA, 2016. (Sub-registro e comparação entre fontes)
- IPEA; PRF. *Acidentes de trânsito nas rodovias federais brasileiras: caracterização, tendências e custos para a sociedade*. Brasília: IPEA, 2015.
- VASCONCELLOS, E. A. *Políticas de transporte no Brasil: a construção da mobilidade excludente*. Barueri: Manole, 2013. (Motocicletização e desigualdade na mobilidade)
- Busque também por "acidentes de motocicleta Bahia" e "Feira de Santana" na SciELO e no Google Acadêmico. Há bastante produção da UEFS e da UFBA sobre o tema, o que ajuda a contextualizar a Bahia.

### 4.4 Métodos: qualidade e integração de dados
- WANG, R. Y.; STRONG, D. M. Beyond accuracy: what data quality means to data consumers. *Journal of Management Information Systems*, v. 12, n. 4, p. 5–33, 1996. (Dimensões de qualidade: completude, consistência, atualidade)
- KIMBALL, R.; ROSS, M. *The Data Warehouse Toolkit*. 3. ed. Indianapolis: Wiley, 2013. (Modelo dimensional/esquema estrela para a integração)
- WICKHAM, H. Tidy Data. *Journal of Statistical Software*, v. 59, n. 10, 2014.
- LITTLE, R. J. A.; RUBIN, D. B. *Statistical Analysis with Missing Data*. 3. ed. Hoboken: Wiley, 2019. (Dados faltantes MCAR/MAR/MNAR, para justificar o tratamento do "NAO INFORMADO")
- CHAPMAN, P. et al. *CRISP-DM 1.0: Step-by-step data mining guide*. SPSS, 2000. (Opcional, como moldura da metodologia)

### 4.5 Métodos: análise temporal, espacial e de gravidade
- CLEVELAND, R. B. et al. STL: a seasonal-trend decomposition procedure based on loess. *Journal of Official Statistics*, v. 6, n. 1, p. 3–73, 1990.
- MANN, H. B. Nonparametric tests against trend. *Econometrica*, v. 13, n. 3, p. 245–259, 1945; SEN, P. K. Estimates of the regression coefficient based on Kendall's tau. *JASA*, v. 63, n. 324, p. 1379–1389, 1968.
- BERNAL, J. L.; CUMMINS, S.; GASPARRINI, A. Interrupted time series regression for the evaluation of public health interventions: a tutorial. *International Journal of Epidemiology*, v. 46, n. 1, p. 348–355, 2017. (Pandemia de 2020)
- HYNDMAN, R. J.; ATHANASOPOULOS, G. *Forecasting: principles and practice*. 3. ed. Melbourne: OTexts, 2021.
- ANSELIN, L. Local Indicators of Spatial Association—LISA. *Geographical Analysis*, v. 27, n. 2, p. 93–115, 1995.
- ASSUNÇÃO, R. M. et al. Mapas de taxas epidemiológicas: uma abordagem Bayesiana. *Cadernos de Saúde Pública*, v. 14, n. 4, p. 713–723, 1998. (Suavização de taxas em municípios pequenos)
- LORD, D.; MANNERING, F. The statistical analysis of crash-frequency data: a review and assessment of methodological alternatives. *Transportation Research Part A*, v. 44, n. 5, p. 291–305, 2010. (Poisson/binomial negativa)
- SAVOLAINEN, P. T. et al. The statistical analysis of highway crash-injury severities: a review and assessment of methodological alternatives. *Accident Analysis & Prevention*, v. 43, n. 5, p. 1666–1676, 2011. (Modelos de gravidade, logit)
- ROBINSON, W. S. Ecological correlations and the behavior of individuals. *American Sociological Review*, v. 15, n. 3, p. 351–357, 1950. (**Falácia ecológica**)
- OPENSHAW, S. *The Modifiable Areal Unit Problem*. CATMOG 38. Norwich: Geo Books, 1984. (MAUP)
- PEREIRA, R. H. M.; GONÇALVES, C. N. *geobr: download official spatial data sets of Brazil*. Pacote R (IPEA).

---

## 5. Pontos para levar à próxima reunião com o orientador

1. **Período de análise:** a quebra de mar/2025 na BA inviabiliza 2025–2026 para tendência? Proposta: análise principal 2018–2024 e 2025–2026 só descritivo, com ressalva.
2. **População:** trocar a `qtde_habitantes` do RENAEST pela do IBGE (feito: `pop_analise`). Pontos a validar:
   - (a) interpolar 2018–2021 entre os Censos, em vez de usar as estimativas oficiais, que superestimam;
   - (b) como tratar a quebra de cerca de 5% entre 2022 e 2024. Opções: assumir como limitação; usar taxas só até 2022; ou fazer análise de sensibilidade com as duas séries.
3. **Frota:** a consolidação do Senatran está pronta. A `frota_total` do RENAEST fica entre 0,5% e 4,5% acima (diferença sistemática). Proposta: usar só o Senatran como fonte de frota, para manter a consistência e ter o detalhamento por tipo.
4. **Q2 e Q3:** com 80–100 % de "NAO INFORMADO" nas condições de via e clima na BA, convém **reorientar a Q3** para usuários vulneráveis (moto e pedestre) e tipo de rodovia, deixando clima e pista como análise exploratória limitada.
5. **`tp_rodovia`:** manter. É a variável de via com melhor preenchimento e mostra diferença clara de letalidade.
6. **Incluir o SIM/DATASUS** como base de validação de óbitos.
