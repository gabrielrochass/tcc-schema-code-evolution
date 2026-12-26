# TCC - Schema-Code Co-Evolution in Django Projects

Repositorio do Trabalho de Conclusao de Curso sobre co-evolucao entre esquemas de banco de dados e codigo de aplicacao em projetos Django.

## Objetivo

Investigar empiricamente como mudancas de schema (via Django migrations) se relacionam com mudancas no codigo de aplicacao em projetos open-source.

## Perguntas de Pesquisa

- **RQ1:** Qual o grau de acoplamento entre mudancas de schema e mudancas no codigo de aplicacao nos commits de projetos Django open-source?
- **RQ2:** Quais camadas da arquitetura Django sao mais frequentemente co-modificadas em resposta a evolucoes de schema, e como essa distribuicao se relaciona com o tipo de operacao de migration realizada?
- **RQ3:** Os padroes de co-evolucao observados diferem entre aplicacoes Django full-stack e bibliotecas reutilizaveis?

## Principais resultados

- 11.685 migrations ligadas a 7.429 commits, em 122 repositorios com dados.
- 88,6% dos commits com migration alteram outros arquivos; 67,6% alcancam uma camada dependente de models.
- Admin, form, test e serializer aparecem mais do que em commits comparaveis sem migration. Para view, template e url nao ha evidencia consistente de diferenca.
- Preliminar: quatro LLMs consideram que ~59% dos arquivos de view, teste e template mudaram ao menos em parte por causa do schema. Falta a validacao humana.

Todos os numeros: [results/metrics.md](results/metrics.md). Decisoes e alternativas: [docs/relatorio-decisoes.md](docs/relatorio-decisoes.md).

## Pipeline

```
mine_repositories_full.py   busca no GitHub e filtros
classify_repos.py           confere a classificacao app/lib
clone_corpus.py             clone parcial, no commit analisado
extract_migrations.py       operacoes das migrations (AST)
analyze_coevolution.py      liga cada migration ao commit de origem
sample_baseline.py          commits sem migration, para comparacao
compute_metrics.py          metricas e testes -> results/metrics.*
sample_commits.py           sorteia commits para rotulagem
label_with_llms.py          rotulos de LLMs (OpenRouter, pago)
aggregate_labels.py         concordancia e planilha humana
generate_figures.py         figuras
```

`classify_files.py` define as camadas. `mine_repositories.py` e a primeira versao da mineracao, mantida como registro.

## Como usar

```bash
pip install -r requirements.txt

# So metricas e figuras, com os dados do repositorio
python scripts/compute_metrics.py
python scripts/generate_figures.py

# Desde o clone (~7 GB)
python scripts/clone_corpus.py
python scripts/extract_migrations.py data/repos --batch --output data/processed/migrations.json
python scripts/analyze_coevolution.py data/repos --batch --output data/processed/coevolution.json
python scripts/sample_baseline.py --output data/processed/baseline_commits.json

# Testes
python -m unittest discover tests
```

Chaves vao no `.env`, que nao e versionado: `GITHUB_TOKEN` (mineracao) e `OPENROUTER_API_KEY` (rotulagem). Passo a passo: [docs/apendice-reproducao.md](docs/apendice-reproducao.md).

## Estrutura

```
docs/            capitulos (00 a 07), apendice, codebook, relatorio de decisoes
  latex/         versao LaTeX (DESATUALIZADA, ver aviso abaixo)
  reuniao/       notas para o orientador
  versions/      PDFs compilados
  proposal/      proposta oficial
  rascunhos/     ideias e notas antigas
papers/          artigos e fichamentos
scripts/ tests/  pipeline e testes
data/raw/        resultado da mineracao
data/processed/  dados da analise (legacy/ guarda a versao anterior)
data/labels/     amostra, respostas das LLMs e planilha humana
results/         metricas, rotulos agregados e figuras
```

**Aviso:** `docs/latex/monografia.tex` e anterior a correcao dos dados. Nao copiar para o Overleaf.

## Referencias

Lista completa em [docs/07-referencias.md](docs/07-referencias.md). A mineracao foi adaptada de [STAR-RG/django-smells](https://github.com/STAR-RG/django-smells).
