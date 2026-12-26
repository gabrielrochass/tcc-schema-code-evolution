# 4 Metodologia

Este capítulo descreve a metodologia adotada para investigar a co-evolução entre schema e código em projetos Django open-source. O estudo segue uma abordagem empírica quantitativa baseada em Mineração de Repositórios de Software (MSR). A Seção 4.1 apresenta uma visão geral da pipeline de análise. A Seção 4.2 detalha o processo de seleção do corpus. A Seção 4.3 descreve a extração de dados. A Seção 4.4 define as métricas utilizadas. A Seção 4.5 discute as ameaças à validade.

---

## 4.1 Visão Geral

A pipeline de análise é composta por seis etapas sequenciais: (1) coleta de candidatos via GitHub Search API, (2) filtragem e classificação do corpus, (3) extração de operações de migration via parsing AST, (4) correlação de cada migration ao commit que a introduziu via Git, (5) classificação dos arquivos co-modificados por camada arquitetural Django e cálculo de métricas, e (6) análise agregada por tipo de operação, camada e grupo de projeto. A Figura 1 ilustra essa pipeline.

```mermaid
flowchart TD
    subgraph "1. Coleta"
        A["GitHub Search API\nBusca por projetos Django"] --> B["Verificacao automatica\nmanage.py + Django em deps"]
        B --> C["Classificacao\nmodulos, models, views, migrations"]
    end

    subgraph "2. Filtragem e Classificacao"
        C --> D{"migrations >= 15?"}
        D -->|Sim| E["131 candidatos"]
        D -->|Nao| F["Descartado"]
        E --> CL["Classificacao manual\napp / lib / exclude"]
        CL --> CV["Cross-validation automatizada\nclassify_repos.py (kappa = 0,63)"]
        CV --> E2["Corpus final: 124 repos\n86 apps + 38 libs"]
    end

    subgraph "3. Extracao"
        E2 --> G["Clone parcial\ngit clone --filter=blob:none"]
        G --> H["Parsing AST\ndas migrations"]
        H --> I["Operacoes extraidas\ntipo, modelo, campo"]
    end

    subgraph "4. Correlacao"
        I --> J["Historico das migrations\n(sem --follow)\ncommit que introduziu cada uma"]
        J --> K["git diff-tree\narquivos alterados"]
    end

    subgraph "5. Classificacao e Metricas"
        K --> L["Classificacao por camada\nDjango (model, view, admin...)"]
        L --> M["Metricas por commit\npresenca por camada, baseline,\namostra rotulada"]
    end

    subgraph "6. Analise"
        M --> N["Agregacao por tipo\nde operacao e camada"]
        N --> O["Segmentacao\napps vs bibliotecas"]
        O --> P["Respostas as RQs"]
    end

    style A fill:#3498db,color:#fff
    style E2 fill:#27ae60,color:#fff
    style F fill:#95a5a6,color:#fff
    style P fill:#27ae60,color:#fff
    style CV fill:#8e44ad,color:#fff
```

A pipeline é implementada por scripts Python, cada um responsável por uma ou mais etapas. A Tabela 1 resume a correspondência entre etapas, scripts e artefatos produzidos.

| Etapa | Script | Entrada | Saída |
|-------|--------|---------|-------|
| Coleta + Filtragem | `mine_repositories_full.py` | GitHub Search API | `candidates_full.csv` |
| Classificação | `classify_repos.py` | `candidates_full.json` + GitHub API | `corpus_classification_auto.json` |
| Extração | `extract_migrations.py` | Repositórios clonados | `migrations.json` |
| Ligação migration-commit | `analyze_coevolution.py` | Repositórios clonados | `coevolution.json` |
| Grupo de comparação | `sample_baseline.py` | Repositórios clonados | `baseline_commits.json` |
| Métricas e testes | `compute_metrics.py` | Arquivos JSON acima | `results/metrics.json`, `results/metrics.md` |
| Amostra e rotulagem | `sample_commits.py`, `label_with_llms.py`, `aggregate_labels.py` | `coevolution.json` e clones | `data/labels/`, `results/labels.json` |
| Figuras | `generate_figures.py` | Resultados acima | `results/figures/` |

Todos os scripts estão disponíveis no repositório do projeto e podem ser executados de forma independente ou sequencial, garantindo a reprodutibilidade dos resultados.

---

## 4.2 Seleção do Corpus

### 4.2.1 Critérios de inclusão

A seleção dos repositórios que compõem o corpus do estudo seguiu um processo de filtragem progressiva com critérios objetivos e verificáveis. A Figura 2 ilustra o funil de seleção.

```mermaid
flowchart LR
    A["GitHub Search API"] --> B["language:Python\nfork:false\nstars >= 20\npush nos ultimos 2 anos"]
    B --> C["Verificacao:\nmanage.py +\nDjango em deps"]
    C --> D["Classificacao:\nmodulos, models,\nviews, migrations"]
    D --> E["Filtro:\nmigrations >= 15"]

    style E fill:#27ae60,color:#fff
```

Para ser incluído no corpus, um repositório deve satisfazer simultaneamente os seguintes critérios: (1) ser um projeto Django real, verificado pela presença de `manage.py` e de Django como dependência em `requirements.txt` ou `pyproject.toml`; (2) ter Python como linguagem principal; (3) não ser um fork; (4) ter recebido push nos últimos dois anos, indicando atividade recente; (5) ter pelo menos 20 estrelas no GitHub, como filtro de projetos pessoais ou de teste, e não como medida de qualidade; (6) conter pelo menos 15 arquivos de migration, assegurando histórico suficiente de evolução de schema; e (7) possuir pelo menos uma app Django com migrations.

O limiar de 15 migrations foi escolhido para garantir que o repositório possua histórico suficiente de evolução de schema para análise, filtrando projetos com schema trivial ou estático. O valor é uma escolha do autor; a Seção 5.1.2 mostra que exigir 20, 30 ou 50 migrations quase não altera os resultados.

### 4.2.2 Processo de mineração

A coleta foi realizada por meio da GitHub Search API, utilizando a infraestrutura adaptada do projeto django-smells (TEIXEIRA; SILVA, 2026). O processo de mineração passou por duas iterações. A primeira versão (v1) utilizava uma estratégia de bucket-filling que parava ao preencher quotas de tamanho (Small/Medium/Large), avaliando apenas 300 candidatos em 3 páginas de resultados e identificando 17 repositórios elegíveis. Essa estratégia revelou-se insuficiente: a parada antecipada causava perda sistemática de repositórios com muitas migrations nas páginas posteriores.

A segunda versão (v2) adotou uma estratégia de full-scan sem parada antecipada, avaliando todas as 10 páginas de resultados (1.000 candidatos). Essa mudança resultou em um ganho de 7,7 vezes no tamanho do corpus: de 17 para 131 repositórios com 15 ou mais migrations. A v2 também incorporou retry com exponential backoff para lidar com erros de conexão da API do GitHub.

### 4.2.3 Classificação por natureza

Os 131 repositórios elegíveis foram classificados manualmente por sua natureza em três categorias: aplicação full-stack (app), biblioteca reutilizável (lib) ou projeto excluído (exclude). A classificação considerou o nome e descrição do repositório, o propósito do projeto, a presença de views, templates e admin (indicativos de aplicação completa versus componente reutilizável) e o padrão de uso (instalação via pip versus deploy independente).

Sete repositórios foram excluídos por serem projetos didáticos, demos ou tutoriais cujas migrations não representam evolução orgânica de schema. O corpus final contém 124 repositórios: 86 aplicações full-stack e 38 bibliotecas reutilizáveis, totalizando 11.855 migrations segundo a contagem feita na mineração. Nos clones analisados há 12.173 arquivos de migration, porque os projetos continuaram evoluindo entre as duas etapas e a mineração usava uma contagem mais simples.

### 4.2.4 Validação da classificação

Para reforçar a reprodutibilidade da classificação manual, foi implementado um classificador heurístico automatizado (`classify_repos.py`) com 9 regras baseadas em sinais estruturais do repositório: presença de artefatos de packaging (setup.py, pyproject.toml com build-system), artefatos de deploy (Dockerfile, Procfile), contagem de templates HTML, presença de `manage.py` na raiz, publicação no PyPI e keywords no nome do repositório.

A cross-validation entre a classificação manual e a automatizada obteve concordância de 82,4% (108 de 131 repositórios) e Cohen's kappa de 0,63, interpretado como concordância substancial segundo a escala de Landis e Koch (1977). Os 23 desacordos concentram-se em dois padrões estruturais explicáveis: bibliotecas com muitos templates (como django-allauth com 139 templates) que o classificador automatizado identifica como apps, e aplicações distribuídas como pacotes pip (como modoboa, sem `manage.py` na raiz) que o classificador identifica como libs. Esses desacordos refletem ambiguidades inerentes ao ecossistema Django, não inconsistência da classificação humana.

---

## 4.3 Extração de Dados

### 4.3.1 Extração de operações de migration

Cada repositório do corpus é clonado parcialmente com `git clone --filter=blob:none`, que preserva todo o histórico de commits sem baixar todos os blobs antecipadamente, economizando banda e espaço em disco.

As operações de migration são extraídas via parsing da Abstract Syntax Tree (AST) do Python. O parser localiza, em cada arquivo de migration, a classe que herda de `migrations.Migration`, acessa o atributo `operations` e extrai, para cada operação, seu tipo (CreateModel, AddField, etc.), o modelo afetado e o campo quando aplicável. A Figura 3 ilustra esse processo.

```mermaid
flowchart LR
    A["Arquivo .py\nde migration"] --> B["ast.parse()"]
    B --> C["Localizar classe\nMigration"]
    C --> D["Extrair lista\noperations = [...]"]
    D --> E["Para cada operacao:\ntipo, modelo, campo"]

    style A fill:#3498db,color:#fff
    style E fill:#27ae60,color:#fff
```

As operações extraídas são agrupadas em cinco categorias, conforme a Tabela 2.

| Categoria | Operações |
|-----------|-----------|
| Ciclo de vida do modelo | CreateModel, DeleteModel, RenameModel |
| Mudanças de campo | AddField, RemoveField, AlterField, RenameField |
| Índices e constraints | AddIndex, RemoveIndex, AddConstraint, RemoveConstraint |
| Metadados do modelo | AlterModelOptions, AlterModelTable, AlterModelManagers, AlterUniqueTogether, AlterIndexTogether, AlterOrderWithRespectTo |
| Customizadas | RunSQL, RunPython, SeparateDatabaseAndState |

Essa abordagem via AST é mais confiável do que a extração de SQL embutido utilizada em estudos anteriores (QIU; LI; SU, 2013), pois explora a estrutura canônica e padronizada das migrations Django, eliminando ambiguidades de parsing textual.

O extrator reconhece as operações padrão do Django. Operações próprias de extensões, como `AddIndexConcurrently`, ou de criação mais recente, como `RenameIndex`, não são reconhecidas. Das 12.173 migrations, 488 ficaram sem nenhuma operação reconhecida e não entram na análise. A maioria está vazia (281) ou usa só operações não reconhecidas (152); nas outras 55, o extrator não conseguiu ler a estrutura do arquivo.

### 4.3.2 Ligação entre migration e commit

Para cada migration, busca-se o commit que a introduziu. O histórico das pastas de migrations de cada repositório é lido uma única vez com `git log --full-history -M100% --diff-filter=ADR --name-status`, e a origem do arquivo é determinada por três regras:

1. vale a adição que iniciou a vida atual do arquivo; se ele foi apagado e recriado, conta a recriação;
2. mudanças de pasta ou de nome são seguidas somente quando o conteúdo é idêntico (`-M100%`);
3. se o Git falhar, o erro é registrado e a execução termina com falha, em vez de tratar o caso como ausência de dados.

O comando `git log --follow` não é usado. Ele associa arquivos por semelhança de conteúdo, com limiar padrão de 50%, e migrations são geradas a partir de um mesmo molde. No BookWyrm, por exemplo, a migration `0012_attachment`, criada em novembro de 2020 no commit `88e470571`, era ligada a um commit de fevereiro de 2020 que criou outra migration, `0004_tag`. Usado em uma versão anterior deste estudo, o comando produziu ligações diferentes em 30,2% dos casos (Seção 5.4).

Algumas situações tornam a origem duvidosa. Elas são marcadas nos dados, e as cinco primeiras retiram o commit da análise principal:

| Situação | Migrations | Tratamento |
|---|---|---|
| Movida e editada no mesmo commit | 345 | Excluída |
| Renumerada, em geral para resolver conflito | 236 | Excluída |
| Importação inicial do repositório | 166 | Excluída |
| Junção de migrations antigas (*squash*) | 98 | Excluída |
| Aparece apenas em commit de merge | 28 | Excluída |
| Apagada e recriada | 313 | Mantida |
| Adicionada em mais de um ramo | 157 | Mantida |

Uma migration pode ter mais de uma marca. As exclusões reduzem os commits de 7.429 para 7.114, e a Seção 5.4 mostra o efeito. Uma amostra aleatória de 30 ligações alteradas pela correção foi conferida por um segundo método, `git show`, sem divergências.

Para cada commit, `git diff-tree --root --name-only` lista os arquivos alterados. A opção `--root` é necessária para que o primeiro commit de um repositório não apareça como vazio. Linhas alteradas não são medidas, pois isso exigiria baixar o conteúdo dos arquivos e não é necessário para as métricas adotadas.

A definição operacional de co-evolução é a de mudança no mesmo commit: uma migration e outro arquivo co-evoluem quando ambos mudam no commit que introduziu a migration. É a definição mais comum em estudos de co-mudança (OLIVA; GEROSA, 2015) e a mais simples de reproduzir. Ela indica co-ocorrência, não causa.

### 4.3.3 Classificação de arquivos por camada

Cada arquivo é classificado por nome e caminho, na ordem da tabela. A primeira regra que se aplica define a camada.

| Ordem | Categoria | Critério |
|---|-----------|----------|
| 1 | migration | Dentro de uma pasta `migrations` |
| 2 | test | Pasta de testes (`tests`, `test_*`, `e2e` etc.) ou nome como `test_*.py`, `tests.py`, `conftest.py` |
| 3 | tradução | Pasta `locale` ou `locales`, ou arquivo `.po`/`.mo` |
| 4 | model, view, serializer, form, admin, url | Arquivo `.py` com o nome correspondente (`views.py`, `api_views.py`, `viewsets.py`) ou em pasta de mesmo nome |
| 5 | outros `.py` | Demais arquivos Python |
| 6 | template | Pasta `templates` ou extensão `.html`, `.jinja` e similares |
| 7 | frontend | Pasta `static` ou JavaScript, TypeScript, Vue e CSS |
| 8 | outros | Demais arquivos |

Testes são verificados antes das camadas do Django: `tests/views/test_login.py` é um teste, não uma view. Chamamos de **camadas dependentes** view, template, test, admin, serializer, form e url, que podem depender dos modelos.

---

## 4.4 Métricas e Análise

### 4.4.1 Métricas

A unidade de análise é o commit distinto. Contar por migration repetiria commits que criam várias de uma vez.

| Métrica | Descrição | RQ |
|---------|-----------|-----|
| **Co-evolution ratio** | Proporção de commits com migration que alteram ao menos um outro arquivo | RQ1, RQ3 |
| **Alcance** | Proporção que altera ao menos uma camada dependente | RQ1, RQ2, RQ3 |
| **Presença por camada** (principal) | Proporção de commits em que a camada aparece ao menos uma vez | RQ1, RQ2, RQ3 |
| **Soma de arquivos** (secundária) | Total de arquivos alterados por camada | RQ1 |
| **Spread** | Número de arquivos alterados, sem as migrations, nos commits que alteram algum outro arquivo | RQ1 |

A soma de arquivos é mantida para mostrar o efeito da forma de contar, já que é dominada por commits muito grandes. Pelo mesmo motivo, os resultados são refeitos só com commits de até 50 arquivos. Não há um corte padrão na literatura, e commits grandes podem conter mudanças relevantes (HINDLE; GERMAN; HOLT, 2008); por isso o corte é usado como teste de sensibilidade, não como filtro.

### 4.4.2 Comparações e testes

**Commits sem migration.** Para cada repositório foram sorteados até 600 commits sem merge, posteriores ao primeiro commit com migration, e mantidos os que alteram algum arquivo Python e nenhuma migration. Cada commit com migration foi pareado com um deles, do mesmo repositório e com o mesmo número de arquivos fora de models e migrations. Os dois lados precisam alterar ao menos um arquivo Python fora de models e migrations. Uma segunda versão exige também a mesma presença de models. Commits que só alteram models ficam fora da comparação.

**Incerteza.** Commits do mesmo projeto não são independentes. Os intervalos de 95% vêm de 2.000 reamostragens de repositórios inteiros, e o teste do pareamento é o de Wilcoxon sobre a diferença média de cada repositório com pelo menos cinco pares.

**Aplicações e bibliotecas.** Teste de Mann-Whitney bilateral sobre a proporção de cada repositório com pelo menos cinco commits, acompanhado da correlação parcial de postos que desconta o número de commits. A análise é repetida sem migrations de projetos de teste ou exemplo.

Os valores de p são corrigidos pelo método de Holm dentro de cada família de testes. As sementes aleatórias são fixas.

### 4.4.3 Rotulagem de uma amostra

Para investigar por que os arquivos mudaram, foram sorteados 100 commits da análise principal com até 30 arquivos, no máximo um por repositório, alternando view, teste e template. Em cada commit, um arquivo de cada uma dessas camadas foi sorteado, somando 195 arquivos.

O codebook (`docs/codebook.md`) define cinco rótulos: schema, mesma funcionalidade, mista, não relacionada e incerta. A pergunta de decisão é: *se a mudança de schema fosse retirada do commit, e todo o resto fosse mantido, esta alteração ainda faria sentido e funcionaria?* Um arquivo é contado como dependente do schema quando recebe o rótulo schema ou mista.

Quatro modelos de linguagem de fornecedores diferentes rotularam todos os arquivos com o mesmo texto, sem ver as respostas uns dos outros. O rótulo final é o de mais da metade dos avaliadores. A concordância é medida pelo α de Krippendorff, por kappa e por AC1. Modelos, parâmetros, custos e falhas estão em `docs/rotulagem-llm.md`.

Concordância entre modelos não garante que os rótulos estejam corretos (BALTES et al., 2025), e a capacidade dos modelos de substituir pessoas varia conforme a tarefa (AHMED et al., 2025). Por isso está prevista a rotulagem de 20 commits pelo autor, sem acesso às respostas: 10 sorteados e 10 em que os modelos mais divergiram, sem identificação de grupo. Só os 10 sorteados servem para estimar a concordância geral. Há precedente de verificação manual em estudos da área: Qiu, Li e Su (2013) examinaram 146 revisões, 10% do total.

---

## 4.5 Ameaças à Validade

### 4.5.1 Validade de construto

A principal ameaça à validade de construto é a definição de co-evolução como same-commit. Essa definição pode superestimar o acoplamento quando um commit contém mudanças não relacionadas à migration (kitchen-sink commits), ou subestimá-lo quando o código é adaptado em commits posteriores. A primeira ameaça é real: estudos sobre correções de bugs em Java mostram que commits com mudanças misturadas são comuns, com estimativas que variam conforme a definição (HERZIG; ZELLER, 2013; HERBOLD et al., 2022). Ela é tratada pela contagem por presença, pela comparação com commits sem migration e pela amostra rotulada. A segunda não é tratada. O valor medido, portanto, não é limite inferior nem superior da co-evolução real.

A rotulagem depende do julgamento sobre o que é consequência do schema. Os rótulos atuais vêm apenas de modelos de linguagem, que recebem diffs cortados quando muito longos (20 dos 100 commits tiveram algum corte) e podem compartilhar vieses. Um dos modelos também auxiliou na redação do codebook; os resultados sem ele são reportados.

### 4.5.2 Validade interna

A classificação de arquivos por camada é baseada em heurísticas de nomenclatura. Projetos que não seguem as convenções padrão do Django podem ser classificados incorretamente. No entanto, as convenções utilizadas são amplamente adotadas e recomendadas pela documentação oficial do Django, minimizando esse risco.

A co-ocorrência no mesmo commit não prova que um arquivo mudou por causa do schema. A comparação com commits sem migration controla o repositório e o número de arquivos, mas não outros fatores, como o tipo de tarefa. Ela também exclui commits que só alteram models e os que não encontraram par.

A ligação entre migration e commit pode falhar em arquivos movidos com edição, que são marcados e excluídos. Uma revisão independente do código, feita por outro agente de IA, refez os principais cálculos e levou a correções antes da versão final.

### 4.5.3 Validade externa

O corpus é composto exclusivamente por projetos Django open-source hospedados no GitHub, o que pode não ser representativo de software industrial ou de projetos que utilizam outros frameworks ORM. Os critérios de seleção (mínimo de 20 estrelas e 15 migrations) introduzem um viés em favor de projetos mais populares e com histórico mais longo, excluindo projetos pequenos ou recém-criados. Essas limitações são consistentes com as de estudos anteriores na área (KALLIAMVAKOU et al., 2014) e são inerentes à abordagem de MSR baseada em repositórios públicos.

### 4.5.4 Confiabilidade

A classificação manual dos repositórios em apps e libs foi realizada por um único classificador (o autor deste trabalho) e validada por um classificador heurístico automatizado com concordância substancial (kappa = 0,63). Não houve um segundo avaliador humano. Todos os scripts da pipeline são open-source e disponíveis no repositório do projeto, permitindo reprodução independente dos resultados.

---

## 4.6 Reprodutibilidade

A reprodutibilidade é uma preocupação central deste trabalho. A pipeline foi projetada para ser reproduzível por terceiros. As métricas e figuras exigem só Python e as bibliotecas de `requirements.txt`; a mineração e a rotulagem usam serviços externos, e por isso seus resultados estão arquivados. Esta seção detalha as decisões de design que viabilizam essa reprodutibilidade e os artefatos disponibilizados.

### 4.6.1 Design da pipeline para reprodução

Cada etapa é um script Python independente, com entrada e saída em JSON, que pode ser executado e inspecionado isoladamente. As versões das bibliotecas estão fixadas em `requirements.txt`. O commit analisado de cada repositório está gravado em `coevolution.json`, e `clone_corpus.py` faz o checkout desse commit, de modo que uma nova execução parte do mesmo histórico.

O clone parcial (`git clone --filter=blob:none`) preserva o histórico sem baixar o conteúdo de todas as versões. A ligação entre migrations e commits usa apenas a árvore de arquivos e funciona sem rede depois do clone. Só a rotulagem precisa baixar conteúdo, e apenas dos commits sorteados.

Testes automatizados (`tests/`) cobrem as regras de ligação em repositórios sintéticos, commits conhecidos do BookWyrm e do Healthchecks e o classificador de camadas.

### 4.6.2 Artefatos disponibilizados

| Artefato | Caminho |
|----------|---------|
| Scripts e testes | `scripts/`, `tests/` |
| Classificação do corpus | `data/processed/corpus_classification.json` |
| Operações extraídas | `data/processed/migrations.json` |
| Ligações, marcas e arquivos de cada commit | `data/processed/coevolution.json` |
| Commits sem migration | `data/processed/baseline_commits.json` |
| Dados da versão anterior, para comparação | `data/processed/legacy/` |
| Amostra e respostas dos modelos | `data/labels/` |
| Métricas, rótulos agregados e figuras | `results/` |

### 4.6.3 Instruções de reprodução

O Apêndice A traz o passo a passo. As métricas e figuras podem ser refeitas só com os arquivos do repositório, sem clonar o corpus. As respostas dos modelos de linguagem estão arquivadas porque uma nova consulta pode não devolver exatamente o mesmo texto.

### 4.6.4 Extensibilidade

A pipeline foi projetada para ser extensível a outros contextos. Para aplicá-la a um corpus diferente (por exemplo, projetos de outro framework ORM), basta substituir o script de mineração e adaptar a classificação de arquivos por camada. As etapas de ligação e de cálculo de métricas dependem do Django apenas pelo nome da pasta de migrations, pelo reconhecimento das operações e pela classificação de camadas.

Para adicionar novas métricas ou dimensões de análise, o formato JSON dos artefatos intermediários permite processamento direto com ferramentas padrão (Python, pandas, jq). Os dados de cada commit incluem a lista completa de arquivos alterados, o que permite testar outra classificação de camadas sem acessar os repositórios.
