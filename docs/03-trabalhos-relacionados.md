# 3 Trabalhos Relacionados

Este capítulo revisa a literatura sobre co-evolução entre schema e código em aplicações de banco de dados. A Seção 3.1 apresenta os estudos empíricos que investigaram esse fenômeno. A Seção 3.2 discute abordagens de detecção e prevenção de inconsistências causadas por evolução de schema. A Seção 3.3 examina trabalhos sobre evolução de schema. A Seção 3.4 apresenta estudos sobre práticas de acesso a banco de dados e ORM. Por fim, a Seção 3.5 posiciona este trabalho em relação à literatura existente por meio de uma tabela comparativa.

---

## 3.1 Estudos Empíricos de Co-evolução Schema-Código

### 3.1.1 Qiu, Li e Su (2013)

Qiu, Li e Su (2013) apresentam o que descrevem como a primeira análise empírica abrangente da co-evolução entre schema de banco de dados e código de aplicação. Os autores analisaram dez aplicações open-source populares, como MediaWiki, Joomla! e PrestaShop, somando mais de 160 mil revisões em repositórios SVN. Muitas dessas aplicações são escritas em PHP, e o schema foi obtido principalmente de arquivos `.sql` versionados; em alguns projetos, de comandos SQL embutidos em arquivos PHP.

As principais contribuições e achados do estudo foram:

- **Frequência de mudanças de schema:** os schemas evoluem com frequência ao longo do ciclo de vida da aplicação, com distribuições similares de tipos de mudança entre os projetos.
- **Impacto no código:** cada mudança atômica de schema é acompanhada, em média, de cerca de 10 a 100 linhas de código alteradas. As transformações (adição de tabelas, colunas e visões) apresentaram o maior impacto estimado na maioria dos projetos, seguidas pelas refatorações estruturais (como remoções, renomeações e mudanças de tipo).
- **Análise de co-change:** a análise de co-mudança pode ser uma abordagem viável para automatizar ou assistir a evolução de aplicações de banco de dados.

Os autores compararam manualmente versões sucessivas dos arquivos de schema e mediram o código alterado na mesma revisão. Para avaliar esse critério, examinaram à mão uma amostra aleatória de 146 revisões (10%): cerca de 72% traziam informação útil de co-mudança, e cerca de 27% não. Essa validação é um precedente direto para este trabalho, que também usa a co-ocorrência no mesmo commit como indício de co-evolução. A diferença está na fonte das mudanças de schema: aqui, elas são formalizadas pelas migrations do Django, o que dispensa a comparação manual de arquivos SQL.

### 3.1.2 Vassiliadis et al. (2023)

Vassiliadis et al. (2023) realizaram um estudo de co-evolução em maior escala, analisando 195 projetos FOSS (Free and Open Source Software) hospedados no GitHub. O trabalho focou na relação temporal entre evolução de schema e evolução do código-fonte, utilizando um dataset previamente construído de histórias de evolução de schema, extraídas de arquivos SQL. Os autores comparam, mês a mês, o progresso acumulado do schema com o do projeto, medido em arquivos alterados.

Os principais achados foram:

- **Comportamentos diversos:** os projetos exibem padrões variados de co-evolução, e apenas cerca de 20% evoluem schema e código lado a lado.
- **Avanço precoce do schema:** a grande maioria dos schemas concentra mudanças no início do ciclo de vida do projeto. Em 98 dos 195 projetos, 75% da evolução do schema ocorreu nos primeiros 20% do tempo de vida.
- **Perda de ritmo:** após cerca de cinco anos de projeto, os schemas tendem a evoluir menos ativamente.

Essa medida difere da adotada aqui: ela compara ritmos mensais ao longo da vida do projeto, e não a co-mudança em um mesmo commit. Os valores dos dois estudos, portanto, não são diretamente comparáveis. Os autores também observam que o papel do ORM na co-evolução entre código e schema ainda não está claro, questão à qual este trabalho busca contribuir.

Esse estudo é relevante para o presente trabalho porque demonstra que a co-evolução schema-código não é um fenômeno uniforme — projetos diferentes exibem padrões distintos, o que motiva a investigação de fatores que possam explicar essa variação (como a natureza do projeto, conforme proposto na RQ3 deste trabalho).

---

## 3.2 Detecção de Inconsistências Schema-Código

### 3.2.1 Meurice, Nagy e Cleve (2016)

Meurice, Nagy e Cleve (2016) abordaram o problema da co-evolução schema-código sob a perspectiva da detecção e prevenção de inconsistências. Enquanto Qiu, Li e Su (2013) focaram na caracterização empírica do fenômeno, Meurice, Nagy e Cleve propuseram uma abordagem apoiada por ferramenta, baseada em análise estática, para sistemas Java que acessam o banco de dados com JDBC, Hibernate ou JPA. A abordagem:

- Analisa o histórico do sistema para identificar como o código foi adaptado a remoções e renomeações de tabelas e colunas.
- Simula mudanças futuras de schema (análise *what-if*) e determina os trechos de código que seriam afetados.
- Recomenda as modificações necessárias para evitar inconsistências.

Na análise histórica de três sistemas (OpenMRS, Broadleaf Commerce e OSCAR), os autores observaram que a adaptação do código pode levar meses e que alguns acessos a elementos removidos nunca são corrigidos. Na avaliação com 130 mudanças de schema, 99% das recomendações da ferramenta estavam corretas, e em 5% das mudanças faltou uma recomendação.

O estudo mostra que parte da adaptação ocorre fora do commit que altera o schema, limitação que também se aplica à definição same-commit deste trabalho. A abordagem é específica para Java, e Django não foi investigado.

### 3.2.2 Meurice e Cleve (2014) — DAHLIA

Meurice e Cleve (2014) desenvolveram DAHLIA (*DAtabase ScHema EvoLutIon Analysis*), uma ferramenta de análise visual que minera o histórico de evolução de schema a partir de repositórios de software e permite sua análise interativa. DAHLIA compara as versões sucessivas dos arquivos SQL do projeto, em repositórios Git ou SVN, e identifica 13 tipos de mudança atômica, como criação e remoção de tabelas, colunas, índices e chaves. Os autores aplicaram a ferramenta a quatro sistemas open-source: OSCAR, MediaWiki, TikiWiki e PrestaShop.

A ferramenta é relevante para este trabalho porque demonstra a viabilidade da extração automatizada de operações de schema a partir do histórico de versões, embora em um contexto diferente (arquivos SQL versionados, em vez de migrations Django).

---

## 3.3 Evolução de Schema

### 3.3.1 Cleve et al. (2015)

Cleve et al. (2015) analisaram a evolução do banco de dados do OSCAR, um sistema open-source de prontuário eletrônico usado em clínicas do Canadá. O estudo cobre quase dez anos (2003 a 2013) e 670 versões do schema, que cresceu de 88 para 445 tabelas. O histórico foi reconstruído de forma automatizada, a partir dos arquivos SQL versionados, com o reconhecimento de 16 tipos de mudança.

Os autores observaram que:

- Tabelas raramente são removidas, para manter a compatibilidade e evitar o impacto de uma refatoração do schema sobre os dados e os programas.
- O schema é globalmente estável: a maioria das tabelas sofreu menos de quatro modificações.
- O histórico ajuda a entender o schema atual, por exemplo ao revelar estruturas que foram substituídas, mas mantidas no banco.

O estudo não mede a propagação das mudanças para o código, e os próprios autores apontam a ligação entre a evolução do banco e a dos demais artefatos como um tema pouco explorado. A RQ2 deste trabalho aborda essa ligação no contexto Django, ao investigar quais camadas são alteradas junto com o schema.

### 3.3.2 Curino, Moon e Zaniolo (2008) — PRISM

Curino, Moon e Zaniolo (2008) desenvolveram o PRISM workbench, um sistema de apoio ao administrador de banco de dados na evolução de schema. O usuário descreve a evolução como uma sequência de Operadores de Modificação de Schema (SMOs), que representam mudanças atômicas, como criar, renomear ou dividir uma tabela e adicionar ou remover uma coluna. A partir deles, o sistema analisa a preservação de informação, migra os dados e reescreve consultas antigas para o novo schema.

O foco do PRISM é a gestão, e não a análise empírica, da evolução de schema. O trabalho é relevante porque trata a evolução como uma sequência de operações atômicas bem definidas. As migrations do Django usam uma representação semelhante: cada uma contém uma lista explícita de operações tipadas (CreateModel, AddField, etc.).

### 3.3.3 Lawrence e Adachi (2021)

Lawrence e Adachi (2021) conduziram um estudo de caso sobre operações bloqueantes, isto é, mudanças de schema que impedem leituras ou escritas concorrentes enquanto são executadas. O sistema estudado é uma aplicação web de uma empresa brasileira, escrita em Python com Django e PostgreSQL. A partir de 248 arquivos de migration criados desde 2015, os autores usaram o comando `sqlmigrate` do Django para obter os comandos SQL correspondentes e extraíram 1.499 operações atômicas, classificadas com uma extensão das categorias de Qiu, Li e Su (2013).

Mais de 70% das operações foram adições de elementos ao banco, e houve ao menos uma operação bloqueante em 87,5% dos meses analisados. Entre os trabalhos revisados, este é o precedente mais próximo quanto à fonte de dados, pois também usa migrations Django para estudar a evolução de schema. As diferenças estão no escopo e na pergunta: o estudo examina um único sistema industrial e a disponibilidade do banco de dados, sem analisar as mudanças no código da aplicação.

---

## 3.4 Acesso a Banco de Dados e ORM

### 3.4.1 Chen et al. (2016)

Chen et al. (2016) realizaram um estudo empírico sobre a prática de manutenção de código ORM (Object-Relational Mapping) em quatro sistemas Java que utilizam Hibernate: três open-source (Broadleaf Commerce, Devproof Portal e JeeSite) e um sistema industrial de grande porte. Os autores mediram a densidade e a frequência de mudança do código ORM, bem como a complexidade dos commits que o modificam.

Os principais achados relevantes para este trabalho foram:

- Commits que modificam código ORM são mais complexos e mais espalhados do que os demais: alteram mais linhas e mais arquivos.
- Código ORM muda com mais frequência que o restante do código, sobretudo modelos de dados e consultas. Configurações de desempenho raramente mudam.
- Nos três sistemas open-source, o modelo de dados concentra a maior parte das linhas de código ORM alteradas (49% a 68%).

Esse estudo complementa a perspectiva deste trabalho ao examinar a evolução sob a ótica do ORM, embora em um ecossistema diferente (Java/Hibernate, em vez de Python/Django) e sem partir das mudanças de schema.

### 3.4.2 Liu, Mondal e Chen (2024)

Liu, Mondal e Chen (2024) conduziram um estudo empírico sobre as características de bugs de acesso a banco de dados em aplicações Java. Os autores analisaram 423 bugs em sete aplicações open-source de grande porte, classificando-os em categorias de causa raiz.

Bugs de schema representam 22,5% do total (95 de 423). Sua causa mais comum é a violação de restrições do banco (48,4%); tabelas ou colunas inexistentes, em parte por causa da evolução do schema, respondem por 21,1%. Este último caso é bem mais frequente com JDBC (18 de 51 bugs de schema) do que com Hibernate (2 de 44). Os autores sugerem que o ORM reduz o problema porque basta atualizar o mapeamento uma vez, em vez de cada consulta. O resultado reforça a relevância de estudar a coordenação entre schema e código e, ao mesmo tempo, indica que em ecossistemas com ORM, como o Django, seus efeitos podem ser diferentes dos observados com SQL escrito à mão.

---

## 3.5 Posicionamento deste Trabalho

A tabela a seguir posiciona este trabalho em relação aos estudos empíricos revisados, destacando as diferenças em contexto, escala, metodologia e foco.

| Aspecto | Qiu et al. (2013) | Cleve et al. (2015) | Meurice et al. (2016) | Chen et al. (2016) | Lawrence e Adachi (2021) | Vassiliadis et al. (2023) | **Este trabalho** |
|---------|-------------------|---------------------|-----------------------|--------------------|--------------------------|---------------------------|-------------------|
| **Contexto** | PHP (maioria) | OSCAR (Java) | Java (JDBC, Hibernate, JPA) | Java (Hibernate) | Python/Django | Projetos diversos | **Python/Django** |
| **Fonte do schema** | Arquivos SQL | Arquivos SQL | Histórico do schema e mapeamentos ORM | Não extrai schema | Migrations Django | Arquivos SQL | **Migrations Django** |
| **Escala** | 10 projetos | 1 sistema | 3 sistemas | 4 sistemas | 1 sistema | 195 projetos | **124 projetos** |
| **Foco** | Co-evolução | Evolução do schema | Inconsistências | Manutenção de código ORM | Operações bloqueantes | Padrões temporais | **Co-evolução por camada** |
| **Extração** | Comparação manual | Comparação automatizada | Análise estática | Análise de código ORM | `sqlmigrate` | Comparação de versões | **AST de migrations** |
| **Analisa o código da aplicação** | Sim | Não | Sim | Sim | Não | Sim | **Sim** |
| **Camadas do framework** | Não | Não | Não | Não | Não | Não | **Sim (8 camadas)** |
| **Apps vs Libs** | Não | Não | Não | Não | Não | Não | **Sim (RQ3)** |

### 3.5.1 Contribuições diferenciais

Até onde sabemos, este trabalho se diferencia da literatura revisada em quatro aspectos:

1. **Ecossistema Django.** Não encontramos estudo anterior que investigue a co-evolução schema-código em um conjunto amplo de projetos Django. Os estudos de co-evolução revisados analisaram aplicações majoritariamente PHP (QIU; LI; SU, 2013), sistemas Java (MEURICE; NAGY; CLEVE, 2016) ou projetos diversos com arquivos SQL (VASSILIADIS et al., 2023). Lawrence e Adachi (2021) usaram migrations Django, mas em um único sistema e sem analisar o código da aplicação.

2. **Classificação por camada arquitetural.** Os arquivos alterados junto com as migrations são classificados por seu papel na arquitetura do framework (model, view, admin, serializer, form, template, test, URL). Os estudos de co-evolução revisados não distinguiram o código dessa forma.

3. **Cruzamento operação × camada.** A análise cruza o tipo de operação de migration (CreateModel, AddField, RemoveField, etc.) com as camadas alteradas no mesmo commit. Qiu, Li e Su (2013) estimaram o impacto por categoria de mudança, mas em linhas de código, sem distinguir camadas.

4. **Comparação apps vs bibliotecas.** A segmentação do corpus em aplicações full-stack e bibliotecas reutilizáveis permite investigar se os padrões de co-evolução variam com a natureza do projeto, comparação que não encontramos nos trabalhos revisados.
