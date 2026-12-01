# 6 Conclusão

Este trabalho investigou empiricamente os padrões de co-evolução entre schema de banco de dados e código de aplicação em 124 projetos Django open-source, analisando 11.624 pares migration-commit que contêm 34.345 operações de schema. A análise combinou parsing AST de migrations Django com dados de histórico Git para quantificar o grau de acoplamento, mapear a propagação por camada arquitetural e comparar aplicações full-stack com bibliotecas reutilizáveis. Esta seção resume as contribuições, discute as limitações e propõe direções para trabalhos futuros.

---

## 6.1 Contribuições

### 6.1.1 Pipeline reprodutível para análise de co-evolução

A contribuição principal deste trabalho é uma pipeline completa, open-source e reprodutível para mineração, extração e análise de co-evolução schema-código em projetos Django. A pipeline é composta por scripts Python independentes que processam desde a busca de repositórios na GitHub Search API até a geração de métricas e figuras, com artefatos intermediários em formato JSON que permitem inspeção, validação e extensão por terceiros.

A reprodutibilidade da pipeline foi demonstrada na prática: todo o processo — desde o clone de 124 repositórios até a geração dos resultados finais — executa em aproximadamente 90 minutos em uma máquina doméstica, sem dependências externas além de Python e Git. Os artefatos intermediários (classificação do corpus, operações extraídas, pares migration-commit) são disponibilizados no repositório do projeto, permitindo tanto a reprodução completa quanto a reutilização parcial dos dados.

A pipeline é extensível a outros contextos: para aplicá-la a um corpus diferente ou a outro framework com mecanismo de migrations estruturado (como Ruby on Rails ou Laravel), basta adaptar o script de mineração e a classificação de arquivos por camada. As etapas de correlação e cálculo de métricas são genéricas.

### 6.1.2 Caracterização empírica da co-evolução em Django

Aplicando a pipeline ao corpus de 124 projetos, o estudo produziu a primeira caracterização quantitativa de co-evolução schema-código no ecossistema Django. Os resultados — obtidos a partir de 11.624 pares migration-commit — demonstram que:

- **Co-evolução é a norma (RQ1):** 82,7% dos commits com migration também alteram código (mediana per-repo 90,3%), consideravelmente mais alto do que o observado em projetos genéricos por Vassiliadis et al. (2023). O fluxo `models.py → makemigrations → commit` do Django cria um acoplamento temporal natural.

- **Impacto vai além das camadas clássicas (RQ2):** testes (16,3%) e arquivos Python auxiliares (21,1%) são mais co-modificados que views (5,4%) ou admin (1,7%). Operações destrutivas co-evoluem mais com testes; `CreateModel` gera maior spread (53 arquivos).

- **Bibliotecas têm acoplamento mais forte (RQ3):** contrariamente à hipótese, libs apresentam ratio de 91,6% versus 81,8% das apps, com ~28% das mudanças dedicadas a testes (vs ~16% em apps). O ratio mede acoplamento intra-repositório, e libs têm escopo mais restrito.

Esses números são um snapshot do corpus analisado e estão sujeitos às limitações da definição same-commit (Seção 4.5). Seu valor reside em demonstrar o tipo de análise que a pipeline viabiliza e em fornecer uma primeira referência quantitativa para o ecossistema Django.

---

## 6.2 Limitações

As limitações deste estudo, discutidas em detalhe na Seção 4.5, são sintetizadas a seguir.

### 6.2.1 Definição de co-evolução

A definição same-commit utilizada neste estudo é a mais simples e reprodutível, mas possui limitações conhecidas. Commits com muitas alterações não relacionadas (kitchen-sink commits) podem inflar o co-evolution ratio, enquanto adaptações de código feitas em commits posteriores à migration não são capturadas. A análise com filtro de outliers (máximo 50 arquivos por commit) mostrou que o ratio se mantém em 84,3%, sugerindo que o efeito dos kitchen-sink commits é moderado.

### 6.2.2 Classificação heurística de camadas

A classificação de arquivos por camada é baseada em padrões de nomenclatura e pode ser imprecisa em projetos que não seguem as convenções padrão do Django. Arquivos em categorias como `other_python` (21,1% das ocorrências) não são classificados por camada específica, limitando a granularidade da análise.

### 6.2.3 Representatividade do corpus

O corpus é composto exclusivamente por projetos open-source hospedados no GitHub com pelo menos 20 estrelas e 15 migrations, o que introduz viés em favor de projetos mais populares e maduros. Os resultados podem não ser generalizáveis para projetos industriais, projetos pequenos ou projetos que utilizam outros frameworks ORM.

### 6.2.4 Causalidade

O estudo mede correlação temporal (co-ocorrência no mesmo commit), não causalidade. O fato de um arquivo ser alterado no mesmo commit que uma migration não prova que a alteração foi motivada pela mudança de schema. Essa limitação é compartilhada com estudos anteriores na área (QIU; LI; SU, 2013).

---

## 6.3 Trabalhos Futuros

Os resultados deste estudo abrem diversas direções para investigação futura:

1. **Análise temporal.** Investigar como o co-evolution ratio varia ao longo do ciclo de vida dos projetos — se a co-evolução é mais forte no início (quando o schema está em formação) e diminui à medida que o schema estabiliza, como sugerido por Vassiliadis et al. (2023).

2. **Janela temporal expandida.** Relaxar a definição same-commit para incluir adaptações de código em commits próximos (por exemplo, nos 3 commits seguintes à migration), quantificando a co-evolução tardia que a definição atual não captura.

3. **Análise qualitativa.** Complementar a análise quantitativa com inspeção manual de uma amostra de commits para classificar os tipos de adaptação de código (correção de referências, adição de funcionalidade, refactoring) e verificar a precisão da definição same-commit.

4. **Outros frameworks ORM.** Replicar o estudo em outros ecossistemas com mecanismos de migration estruturados, como Ruby on Rails (Active Record Migrations), Laravel (Eloquent Migrations) ou Alembic (SQLAlchemy), para verificar se os padrões observados são específicos do Django ou generalizáveis a frameworks ORM modernos.

5. **Ferramentas de suporte.** Utilizar os padrões identificados (como a forte co-evolução entre operações destrutivas e testes) para desenvolver ferramentas que alertem desenvolvedores quando uma mudança de schema pode exigir atualização em camadas específicas da aplicação.

6. **Análise de acoplamento total em bibliotecas.** Investigar o impacto de mudanças de schema de bibliotecas nos projetos que as consomem, medindo o acoplamento *total* (intra-repo + inter-repo) que este estudo captura apenas parcialmente.
