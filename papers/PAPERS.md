# Papers de Referencia

Mapeamento dos papers citados no TCC, sua contribuicao e relacao com nosso trabalho.

---

## Visao Geral

```
NOSSO TCC usa cada paper assim:

  Motivacao (POR QUE importa)
  |-- Meurice et al. 2016 --- inconsistencias schema-codigo ocorrem e podem persistir
  +-- Liu et al. 2024 ------ bugs de schema sao 22,5% dos bugs de acesso a BD

  Base conceitual (COMO pensar)
  |-- Curino et al. 2008 --- operadores atomicos de mudanca de schema (SMOs)
  +-- Cleve et al. 2015 ---- historico de um schema real por quase 10 anos (OSCAR)

  Precedente metodologico (COMO fazer)
  |-- Qiu et al. 2013 ------ co-evolucao empirica em larga escala (nosso "baseline")
  |-- Lawrence & Adachi 2021 migrations Django como fonte (1 sistema)
  |-- Vassiliadis et al. 2023  escala + padroes temporais (195 projetos FOSS)
  +-- Meurice & Cleve 2014 - mineracao de schema via Git e SVN (DAHLIA)

  Contexto ORM (ONDE nos situamos)
  +-- Chen et al. 2016 ----- um dos poucos estudos empiricos sobre manutencao ORM

  LACUNA --> Ate onde sabemos, nao ha estudo assim em muitos projetos Django, por camada, apps vs libs
```

---

## Fichas Individuais

### 1. Qiu, Li e Su (2013) — Fundacao direta

| | |
|---|---|
| **Titulo** | An Empirical Analysis of the Co-evolution of Schema and Code in Database Applications |
| **Venue** | FSE 2013 |
| **Arquivo** | `An Empirical Analysis of the Co-evolution of Schema and Code in Database Applications.pdf` |
| **Contexto** | 10 apps open-source (muitas em PHP), mais de 160K revisoes em SVN |
| **Metodo** | Comparacao manual de versoes dos arquivos SQL + codigo alterado na mesma revisao |

**Achados-chave:**
- Schemas evoluem frequentemente ao longo do ciclo de vida
- Mudancas de schema induzem modificacoes significativas no codigo
- Adicao de tabelas/colunas teve o maior impacto estimado na maioria dos projetos; depois, refatoracoes estruturais
- Amostra manual de 146 revisoes (10%): ~72% com informacao util de co-change, ~27% sem
- Analise de co-change e viavel para assistir evolucao de BD

**Relacao com nosso TCC:**
Trabalho mais proximo do nosso — fazemos o "mesmo estudo" em contexto diferente (Django/ORM vs arquivos SQL, muitas apps PHP). Nossos diferenciais: classificacao por camada arquitetural, operacoes tipadas via AST, comparacao apps vs libs.

---

### 2. Meurice, Nagy e Cleve (2016) — Motivacao do problema

| | |
|---|---|
| **Titulo** | Detecting and Preventing Program Inconsistencies Under Database Schema Evolution |
| **Venue** | QRS 2016 |
| **Arquivo** | `Detecting and Preventing Program Inconsistencies Under Database Schema Evolution.pdf` |
| **Contexto** | 3 sistemas Java (JDBC, Hibernate, JPA): OpenMRS, Broadleaf, OSCAR |
| **Metodo** | Analise do historico + analise estatica com simulacao de mudancas (what-if) |

**Achados-chave:**
- Alguns acessos a tabelas/colunas removidas nunca sao corrigidos
- A adaptacao do codigo a uma mudanca de schema pode levar meses
- 130 mudancas avaliadas: 99% das recomendacoes corretas; em 5% das mudancas faltou uma

**Relacao com nosso TCC:**
Reforca *por que* co-evolucao importa — falta de sincronia pode causar falhas. Nosso RQ1 (co-evolution ratio) mede um lado disso: quantos commits com migration tambem alteram codigo. O que fica para commits posteriores nao e capturado.

---

### 3. Vassiliadis et al. (2023) — Escala e padroes temporais

| | |
|---|---|
| **Titulo** | Joint Source and Schema Evolution: Insights from a Study of 195 FOSS Projects |
| **Venue** | EDBT 2023 |
| **Arquivo** | `Joint Source and Schema Evolution - Vassiliadis et al 2023.pdf` |
| **Contexto** | 195 projetos FOSS, scripts SQL |
| **Metodo** | Analise temporal de historias de evolucao de schema |

**Achados-chave:**
- So cerca de 20% dos projetos evoluem schema e codigo lado a lado (progresso mensal acumulado, nao mesmo commit)
- Schemas mudam mais no inicio do projeto e depois estabilizam
- 98 dos 195 projetos fazem 75% da evolucao do schema nos primeiros 20% da vida
- Comportamentos diversos entre projetos

**Relacao com nosso TCC:**
Corrobora que co-evolucao nao e uniforme — projetos diferentes = padroes diferentes. Motiva diretamente nossa RQ3 (apps vs libs podem ter padroes distintos). Escala similar (195 vs 124 projetos), mas a medida de sincronia e diferente da nossa.

---

### 4. Curino, Moon e Zaniolo (2008) — Taxonomia de operacoes

| | |
|---|---|
| **Titulo** | Graceful Database Schema Evolution: the PRISM Workbench |
| **Venue** | VLDB 2008 |
| **Arquivo** | `The PRISM Workbench - Curino Moon Zaniolo 2008.pdf` (ATENCAO: o PDF local e outro artigo, a demo "The PRISM Workwench: Database Schema Evolution Without Tears", ICDE 2009; o artigo citado esta em http://www.vldb.org/pvldb/vol1/1453939.pdf) |
| **Contexto** | Sistema PRISM para gestao de evolucao de schema |
| **Metodo** | Operadores de Modificacao de Schema (SMOs) com mapeamento logico formal |

**Achados-chave:**
- Evolucao de schema pode ser modelada como sequencia de operacoes atomicas
- SMOs caracterizados por redundancia, preservacao de informacao e unicidade da inversa
- A partir dos SMOs, o sistema migra dados e reescreve consultas antigas

**Relacao com nosso TCC:**
Base conceitual pra nossa categorizacao de operacoes Django (CreateModel, AddField, etc.). Migrations Django tambem sao sequencias de operacoes. A divisao aditiva/destrutiva/modificacao e nossa, nao do PRISM. Citado na fundamentacao teorica.

---

### 5. Meurice e Cleve (2014) — DAHLIA — Precedente metodologico

| | |
|---|---|
| **Titulo** | DAHLIA: A Visual Analyzer of Database Schema Evolution |
| **Venue** | IEEE CSMR-WCRE 2014 |
| **Arquivo** | `DAHLIA - Meurice Cleve 2014.pdf` |
| **Contexto** | Ferramenta visual de analise de evolucao de schema |
| **Metodo** | Mineracao de historico Git ou SVN + comparacao de versoes sucessivas do schema |

**Achados-chave:**
- Extracao automatizada do historico de schema e viavel (13 tipos de mudanca, 4 sistemas)
- Visualizacao interativa auxilia compreensao de padroes de evolucao

**Relacao com nosso TCC:**
Valida nossa abordagem metodologica — tambem mineramos operacoes de schema do historico de versoes. Diferenca: eles comparam arquivos SQL, nos parsamos a AST de migrations Django.

---

### 6. Cleve et al. (2015) — Historico de um schema real

| | |
|---|---|
| **Titulo** | Understanding Database Schema Evolution: A Case Study |
| **Venue** | Science of Computer Programming, vol. 97 |
| **Arquivo** | `Understanding DB Schema Evolution - Cleve et al 2015.pdf` |
| **Contexto** | 1 sistema (OSCAR, prontuario eletronico, Canada), ~10 anos (2003-2013), 670 versoes do schema |
| **Metodo** | Comparacao automatizada de versoes dos arquivos SQL (16 tipos de mudanca) |

**Achados-chave:**
- Schema cresceu de 88 para 445 tabelas; tabelas raramente sao removidas
- A maioria das tabelas teve menos de 4 modificacoes
- O historico ajuda a entender estruturas substituidas e mantidas no schema

**Relacao com nosso TCC:**
Eles nao medem o efeito no codigo e apontam a ligacao entre banco e outros artefatos como pouco explorada. Nossa RQ2 olha para isso por camada Django, em 124 projetos.

---

### 7. Chen et al. (2016) — ORM como contexto

| | |
|---|---|
| **Titulo** | An Empirical Study on the Practice of Maintaining Object-Relational Mapping Code in Java Systems |
| **Venue** | MSR 2016 |
| **Arquivo** | `Maintaining ORM Code - Chen et al 2016.pdf` |
| **Contexto** | 4 sistemas Java/Hibernate: 3 open-source (Broadleaf, Devproof, JeeSite) e 1 industrial |
| **Metodo** | Analise de metricas de churn e complexidade em codigo ORM |

**Achados-chave:**
- Commits ORM sao mais complexos que commits de outro tipo de codigo
- Modelo de dados concentra 49% a 68% do churn de ORM nos 3 sistemas open-source
- Codigo ORM muda mais que o restante, mas configuracoes de desempenho raramente mudam

**Relacao com nosso TCC:**
Um dos poucos estudos empiricos sobre manutencao de codigo ORM. Mostra que commits com codigo ORM sao mais complexos. Nos olhamos outro ecossistema (Django) e partimos das mudancas de schema, por camada arquitetural.

---

### 8. Liu, Mondal e Chen (2024) — Consequencias praticas

| | |
|---|---|
| **Titulo** | An Empirical Study on the Characteristics of Database Access Bugs in Java Applications |
| **Venue** | ACM TOSEM 2024 |
| **Arquivo** | `Database Access Bugs - Liu Mondal Chen 2024.pdf` |
| **Contexto** | 423 bugs em 7 apps Java |
| **Metodo** | Classificacao manual de bugs de acesso a BD por causa raiz |

**Achados-chave:**
- 84,2% dos bugs sao de SQL, schema ou API; schema sozinho e 22,5% (95 de 423)
- Causas dos bugs de schema: violacao de restricoes (48,4%), tabela/coluna inexistente (21,1%)
- Configuracao incorreta de ORM e causa rara (10 de 423)

**Relacao com nosso TCC:**
Parte dos bugs de schema vem da co-evolucao, bem mais com JDBC (18 de 51) do que com Hibernate (2 de 44). Motiva o tema, mas sugere que com ORM o problema pode ser menor.

---

### 9. Lawrence e Adachi (2021) — Precedente com migrations Django

| | |
|---|---|
| **Titulo** | Assessing the Occurrence of Blocking Operations in Database Schema Evolution: A Case Study |
| **Venue** | VEM 2021 |
| **Arquivo** | Sem copia local: https://doi.org/10.5753/vem.2021.17209 |
| **Contexto** | 1 sistema industrial brasileiro em Django/PostgreSQL, 248 migrations, 1.499 operacoes atomicas |
| **Metodo** | `sqlmigrate` + categorias estendidas de Qiu et al. |

**Achados-chave:**
- Mais de 70% das operacoes sao adicoes
- Operacoes bloqueantes em 87,5% dos meses analisados

**Relacao com nosso TCC:**
Precedente mais proximo quanto a fonte de dados (migrations Django). Diferenca: 1 sistema, foco em disponibilidade do banco, sem analisar o codigo da aplicacao.

---

## Tabela Comparativa

| Aspecto | Qiu+ 2013 | Meurice+ 2016 | Vassiliadis+ 2023 | Cleve+ 2015 | Chen+ 2016 | **Nosso TCC** |
|---------|-----------|---------------|-------------------|-------------|------------|---------------|
| **Linguagem** | PHP (maioria) | Java | Misto | Java | Java | **Python** |
| **Fonte do schema** | Arquivos SQL | Historico do schema e mapeamentos ORM | Arquivos SQL | Arquivos SQL | Nao extrai schema | **Migrations Django** |
| **Escala** | 10 projetos | 3 sistemas | 195 projetos | 1 sistema | 4 sistemas | **124 projetos** |
| **Foco** | Co-evolucao | Inconsistencias | Padroes temporais | Evolucao do schema | Manutencao ORM | **Co-evolucao por camada** |
| **Extracao** | Comparacao manual | Analise estatica | Comparacao de versoes | Comparacao automatizada | Analise de codigo ORM | **AST de migrations** |
| **Classif. arquitetural** | Nao | Nao | Nao | Nao | Nao | **Sim (8 camadas)** |
| **Apps vs Libs** | Nao | Nao | Nao | Nao | Nao | **Sim (RQ3)** |
| **Operacao × camada** | Nao | Nao | Nao | Nao | Nao | **Sim (RQ2)** |
