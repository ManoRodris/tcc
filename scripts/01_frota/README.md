# Etapa 1: Consolidação da frota (Senatran), jan/2018 a jul/2026

Pipeline reprodutível que gera as bases únicas de frota por **UF** e por **município** a partir dos arquivos mensais publicados pelo Senatran.

## Fonte

Páginas anuais "Frota de Veículos" do Ministério dos Transportes/Senatran:
`https://www.gov.br/transportes/pt-br/assuntos/transito/conteudo-Senatran/frota-de-veiculos-<ano>`

Em cada mês há dois arquivos usados aqui:
- **Frota por UF e tipo de veículo**
- **Frota por município e tipo de veículo**

Os nomes e formatos variam muito entre os anos (`.xls`, `.xlsx`, um `.csv` em jul/2025, nomes com e sem separadores, "Maro" no lugar de "Março" etc.). Os scripts tratam essas variações.

> O portal dados.transportes.gov.br (conjunto RENAVAM) traz arquivos por **marca/modelo/ano**, de ~130 MB por mês. Eles não são os arquivos por tipo e não foram usados.

## Como executar (a partir da pasta `TCC/`)

```powershell
# 1. (opcional) atualizar as páginas anuais salvas em dados/brutos/senatran_paginas/<ano>.html
# 2. listar os links mensais (gera o manifesto)
python -I scripts/01_frota/01_listar_links.py dados/brutos/senatran_paginas dados/brutos/senatran/manifesto.csv
```

```powershell
# 3. baixar (pode ser reexecutado; pula arquivos já válidos e rebaixa respostas HTML)
python -I scripts/01_frota/02_baixar_arquivos.py dados/brutos/senatran/manifesto.csv dados/brutos/senatran 201801 202607
```

```powershell
# 4. padronizar, atribuir código IBGE e gerar as bases únicas
python -I scripts/01_frota/03_padronizar_frota.py dados/brutos/senatran dados/brutos/ibge/municipios_ibge.json dados/finais/frota docs/renaest_dabertos_20261112/Localidade_DadosAbertos_20261112.csv
```

A lista oficial de municípios (`municipios_ibge.json`) vem da API de localidades do IBGE:
`https://servicodados.ibge.gov.br/api/v1/localidades/municipios`

## Saídas (`dados/finais/frota/`, separador `;`)

| Arquivo | Conteúdo |
|---|---|
| `frota_uf_2018_2026_largo.csv` | ano, mes, nivel (BRASIL/REGIAO/UF), uf, uma coluna por tipo, total |
| `frota_uf_2018_2026_longo.csv` | ano, mes, nivel, uf, tipo_veiculo, qtde |
| `frota_municipio_2018_2026_largo.csv` | ano, mes, uf, codigo_ibge, municipio_senatran, municipio_ibge, tipos…, total |
| `frota_municipio_2018_2026_longo.csv` | ano, mes, uf, codigo_ibge, municipio_senatran, tipo_veiculo, qtde |
| `frota_municipio_BA_2018_2026_largo.csv` | recorte da Bahia |
| `correspondencia_municipios_senatran_ibge.csv` | nome Senatran → código IBGE, com o método usado |
| `relatorio_padronizacao.txt` | checagens: municípios por mês, nomes sem código, UF × soma dos municípios |

## Decisões de padronização

- **Tipos de veículo**: os nomes de coluna foram unificados. Por exemplo, `CHASSI PLATAF` vira `CHASSI PLATAFORMA`, `MICRO-ONIBUS` vira `MICROONIBUS`, `SEMI-REBOQUE` vira `SEMIRREBOQUE`, `TRATOR ESTEI` vira `TRATOR ESTEIRA` e `SIDE-CAR` vira `SIDECAR`.
- **Código IBGE**: o casamento é feito em etapas, e o método fica registrado:
  1. `exato_ibge`: nome normalizado (maiúsculas, sem acento, sem apóstrofo ou hífen) igual ao do IBGE.
  2. `excecao_manual`: grafias antigas ou municípios renomeados (tabela `EXCECOES_NOMES` no script). Exemplos: Lagedo do Tabocal → Lajedo do Tabocal (BA); Santa Teresinha → Santa Terezinha (BA); Parati → Paraty; Embu → Embu das Artes.
  3. `nome_renaest`: grafia igual à da tabela Localidade do RENAEST, que já traz o código.
  4. `prefixo_truncado`: o Senatran corta nomes em 30 caracteres.
  5. `similaridade`: difflib ≥ 0,85 dentro da UF. **Conferir** essas linhas no arquivo de correspondência.
- "MUNICIPIO NAO INFORMADO" (veículos sem município) fica com `codigo_ibge` vazio, mas entra nos totais da UF.
