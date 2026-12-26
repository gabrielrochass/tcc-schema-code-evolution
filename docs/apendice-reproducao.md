# APÊNDICE A — Guia de Reprodução

Este apêndice detalha os passos necessários para reproduzir integralmente os resultados apresentados neste trabalho.

## A.1 Pré-requisitos

- Python 3.12 ou superior (testado com 3.13)
- Git 2.25 ou superior (com suporte a `--filter=blob:none`)
- Token de acesso pessoal do GitHub (para a etapa de mineração)
- Aproximadamente 7 GB de espaço em disco (para os repositórios clonados)
- Conexão com a internet

## A.2 Instalação

```bash
# Clonar o repositório do projeto
git clone https://github.com/gabrielrochass/tcc-schema-code-evolution.git
cd tcc-schema-code-evolution

# Instalar dependências Python
pip install -r requirements.txt

# Configurar token do GitHub (necessário apenas para mineração)
echo "GITHUB_TOKEN=seu_token_aqui" > .env
```

## A.3 Etapa 1 — Mineração de repositórios (opcional)

Esta etapa consulta a GitHub Search API para identificar projetos Django candidatos. O resultado já está disponível em `data/raw/candidates_full.csv` e `data/raw/candidates_full.json`, portanto pode ser pulada para reprodução dos resultados.

```bash
# Dry run (estimar chamadas à API)
python scripts/mine_repositories_full.py --dry-run

# Executar mineração completa (~25 min)
python scripts/mine_repositories_full.py --output data/raw/candidates_full.csv
```

**Saída:** `data/raw/candidates_full.csv` (416 repositórios verificados)

## A.4 Etapa 2 — Classificação do corpus (opcional)

A classificação manual está disponível em `data/processed/corpus_classification.json`. A classificação automatizada pode ser reproduzida:

```bash
python scripts/classify_repos.py
```

**Saída:** `data/processed/corpus_classification_auto.json`, `data/processed/classification_report.json`

## A.5 Etapa 3 — Clone dos repositórios

```bash
# Clonar os 124 repositórios e fazer checkout do commit analisado no estudo
python scripts/clone_corpus.py

# Verificar que todos foram clonados
ls data/repos/ | wc -l  # deve retornar 124
```

**Saída:** 124 diretórios em `data/repos/`, totalizando ~7 GB

## A.6 Etapa 4 — Extração de operações de migration

```bash
python scripts/extract_migrations.py data/repos/ --batch \
    --output data/processed/migrations.json
```

**Saída:** `data/processed/migrations.json` com 12.173 migrations e 34.345 operações extraídas via AST

## A.7 Etapa 5 — Ligação, grupo de comparação e métricas

```bash
python scripts/analyze_coevolution.py data/repos --batch \
    --output data/processed/coevolution.json
python scripts/sample_baseline.py --output data/processed/baseline_commits.json
python scripts/compute_metrics.py
```

**Saída:** 11.685 migrations ligadas a 7.429 commits; 29.112 commits sem migration; `results/metrics.json` e `results/metrics.md`.

A ligação levou cerca de um minuto e meio na máquina do autor e não usa a rede. O último comando depende só dos arquivos JSON e pode ser executado sem clonar o corpus.

## A.8 Etapa 6 — Rotulagem (opcional)

As respostas estão em `data/labels/raw/`. Para refazer a agregação:

```bash
python scripts/aggregate_labels.py
```

Esse comando lê os diffs dos commits sorteados e baixa o conteúdo que faltar. Consultar os modelos de novo exige `OPENROUTER_API_KEY` no `.env`, tem custo e pode gerar respostas diferentes. Os detalhes estão em `docs/rotulagem-llm.md`.

## A.9 Etapa 7 — Figuras

```bash
python scripts/generate_figures.py
```

**Saída:** 13 figuras em PDF e PNG em `results/figures/`.

## A.10 Verificação

```bash
python -m unittest discover tests
git diff --stat results/metrics.md
```

Os testes devem passar e o segundo comando não deve mostrar diferenças. Os testes com commits reais são pulados se o corpus não estiver clonado.

## A.11 Estrutura de `coevolution.json`

| Chave | Conteúdo |
|---|---|
| `repositories` | Commit analisado (`head`) e migrations sem operação reconhecida, por repositório |
| `errors` | Repositórios em que o Git falhou (nenhum nesta execução) |
| `migrations` | Repositório, app, arquivo, commit de origem, operações e marcas (`flags`) |
| `commits` | Data, mensagem, número de pais e lista completa de arquivos alterados |

As marcas estão descritas no início de `scripts/analyze_coevolution.py`.
