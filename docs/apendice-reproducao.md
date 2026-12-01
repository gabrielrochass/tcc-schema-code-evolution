# APÊNDICE A — Guia de Reprodução

Este apêndice detalha os passos necessários para reproduzir integralmente os resultados apresentados neste trabalho.

## A.1 Pré-requisitos

- Python 3.10 ou superior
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
pip install requests python-dotenv matplotlib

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
# Clonar os 124 repositórios do corpus (~10 min)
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

## A.7 Etapa 5 — Análise de co-evolução

```bash
python scripts/analyze_coevolution.py data/repos/ --batch \
    --output data/processed/coevolution.json

# Opcional: com filtro de outliers (commits com >50 arquivos)
python scripts/analyze_coevolution.py data/repos/ --batch \
    --max-commit-files 50 \
    --output data/processed/coevolution_filtered.json
```

**Saída:** `data/processed/coevolution.json` com 11.624 pares migration-commit e métricas de co-evolução

**Tempo estimado:** ~45 minutos (depende da velocidade de rede para fetch de blobs sob demanda)

## A.8 Etapa 6 — Geração de figuras

```bash
python scripts/generate_figures.py
```

**Saída:** 9 figuras em PDF e PNG em `results/figures/`

## A.9 Verificação dos resultados

Para verificar que os resultados reproduzidos são consistentes com os reportados:

```bash
python -c "
import json
with open('data/processed/coevolution.json') as f:
    data = json.load(f)
total = len(data)
coupled = sum(1 for r in data if r['code_files_changed'] > 0)
print(f'Pares: {total}')
print(f'Co-evoluidos: {coupled} ({coupled/total*100:.1f}%)')
# Esperado: ~11.624 pares, ~82.7% co-evolution ratio
"
```

## A.10 Estrutura dos artefatos

| Arquivo | Formato | Descrição |
|---------|---------|-----------|
| `data/raw/candidates_full.csv` | CSV | 416 repositórios Django minerados |
| `data/processed/corpus_classification.json` | JSON | Classificação manual (app/lib/exclude) |
| `data/processed/migrations.json` | JSON | Operações extraídas por migration |
| `data/processed/coevolution.json` | JSON | Pares migration-commit com métricas |
| `results/figures/*.pdf` | PDF | Figuras prontas para inclusão no documento |

Cada entrada em `coevolution.json` contém:

```json
{
  "repository": "nome_do_repo",
  "app": "nome_da_app_django",
  "migration": "0001_initial.py",
  "operations": [{"type": "CreateModel", "model": "Order", ...}],
  "operation_types": ["CreateModel"],
  "commit_sha": "abc123def456",
  "commit_date": "2024-01-15T10:30:00-03:00",
  "total_files_in_commit": 12,
  "code_files_changed": 8,
  "lines_added": 150,
  "lines_removed": 20,
  "total_churn": 170,
  "file_categories": {"model": 2, "view": 1, "test": 3, ...}
}
```
