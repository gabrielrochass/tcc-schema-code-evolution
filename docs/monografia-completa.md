# RESUMO

Sistemas de software que utilizam bancos de dados relacionais dependem de um esquema cuja evolução frequentemente exige adaptações no código da aplicação. No Django, essa evolução é registrada em migrations, arquivos Python que descrevem as operações de schema. Como o framework gera migrations a partir dos modelos, é esperado que os dois mudem juntos; sabe-se menos sobre o que mais muda e por quê. Este trabalho apresenta um estudo de Mineração de Repositórios de Software com 124 projetos Django open-source (86 aplicações e 38 bibliotecas), em que 11.685 migrations foram ligadas aos 7.429 commits que as introduziram. Na análise principal, 88,6% desses commits alteram outros arquivos e 67,6% alcançam ao menos uma camada dependente dos modelos, como testes (40,2%), views (33,1%) e templates (30,8%). Em comparação com commits de mesmo tamanho sem migration, admin, formulários, testes e serializers aparecem mais; para views, templates e URLs não há evidência consistente de diferença. Em uma amostra de 195 arquivos de view, teste e template, quatro modelos de linguagem consideraram que cerca de 59% mudaram ao menos em parte por causa do schema, resultado preliminar ainda sem validação humana. Não há evidência de diferença no grau geral de acoplamento entre aplicações e bibliotecas. O trabalho contribui com uma pipeline reprodutível e indica, de forma ainda preliminar, que mudar no mesmo commit não equivale a mudar por causa do schema.

**Palavras-chave:** co-evolução; evolução de schema; Django; migrations; mineração de repositórios de software.

---

# ABSTRACT

Software systems that rely on relational databases depend on a schema whose evolution frequently requires changes to the application code. In Django, this evolution is recorded in migrations, Python files that describe schema operations. Because the framework generates migrations from the models, the two are expected to change together; less is known about what else changes and why. This work presents a Mining Software Repositories study of 124 open-source Django projects (86 applications and 38 libraries), in which 11,685 migrations were linked to the 7,429 commits that introduced them. In the main analysis, 88.6% of these commits change other files and 67.6% reach at least one layer that depends on the models, such as tests (40.2%), views (33.1%) and templates (30.8%). Compared with commits of the same size without migrations, admin, forms, tests and serializers appear more often; for views, templates and URLs there is no consistent evidence of a difference. In a sample of 195 view, test and template files, four large language models judged that about 59% changed at least partly because of the schema, a preliminary result not yet validated by a human. There is no evidence that the overall degree of coupling differs between applications and libraries. The work contributes a reproducible pipeline and suggests, still preliminarily, that changing in the same commit is not the same as changing because of the schema.

**Keywords:** co-evolution; schema evolution; Django; migrations; mining software repositories.


---

# 1 Introdução

Sistemas de software que utilizam bancos de dados relacionais dependem de um esquema (schema) que define a estrutura das tabelas, colunas, tipos de dados e restrições de integridade. Esse esquema não é estático: ao longo do ciclo de vida de uma aplicação, mudanças nos requisitos de negócio, correções de defeitos e otimizações de desempenho frequentemente exigem alterações na estrutura do banco de dados. Quando o schema muda — novas tabelas são criadas, campos são adicionados, colunas são removidas — o código da aplicação que interage com esses dados frequentemente precisa ser adaptado para refletir a nova estrutura. Esse fenômeno de modificação coordenada entre a estrutura do banco de dados e o código que a utiliza é denominado co-evolução schema-código (QIU; LI; SU, 2013).

A co-evolução schema-código é um problema relevante para a manutenção de software. Ao analisar o histórico de três sistemas Java, Meurice, Nagy e Cleve (2016) observaram que a adaptação do código a uma mudança de schema pode levar meses ou nunca ser concluída, deixando no código acessos a tabelas e colunas que já não existem e que podem causar falhas. Liu, Mondal e Chen (2024), por sua vez, estudaram 423 bugs de acesso a banco de dados em sete aplicações Java: 22,5% deles são bugs de schema e, somados aos bugs de consultas SQL e de uso de APIs, chegam a 84,2% do total. Entre os bugs de schema, 21,1% decorrem de tabelas ou colunas inexistentes, situação que os autores associam à evolução conjunta da aplicação e do banco de dados.

Apesar da relevância desse problema, a literatura existente sobre co-evolução schema-código apresenta lacunas importantes. Os estudos empíricos de maior escala (QIU; LI; SU, 2013; VASSILIADIS et al., 2023) extraíram as mudanças de schema principalmente de arquivos SQL versionados, sem foco em frameworks que adotam o padrão ORM (Object-Relational Mapping). Nesses frameworks, a interação com o banco de dados é mediada por uma camada de abstração, e as mudanças de schema podem ser formalizadas por mecanismos específicos, como as migrations. Vassiliadis et al. (2023) reconhecem que o papel do ORM na co-evolução entre código e schema ainda não está claro.

O ecossistema Django, um dos frameworks de desenvolvimento web mais adotados na linguagem Python, representa uma oportunidade particularmente favorável para o estudo empírico de co-evolução schema-código. Desde a versão 1.7, o Django disponibiliza um sistema de migrations: arquivos Python gerados automaticamente a partir de alterações nas definições de modelo (`models.py`) que descrevem, de forma estruturada e tipada, as operações de evolução do schema relacional. Essa padronização confere três propriedades que viabilizam a análise sistemática em larga escala. Primeiro, as mudanças de schema são rastreáveis como arquivos versionados no sistema de controle de versão (Git), o que permite associar cada migration ao commit que a introduziu. Segundo, as operações de schema são estruturadas e passíveis de extração automatizada via parsing da Abstract Syntax Tree (AST) do Python, sem necessidade de executar o código ou instalar dependências do projeto. Terceiro, o fluxo de trabalho usual é bem definido: o desenvolvedor altera `models.py`, o comando `makemigrations` gera a migration, e o commit registra ambas as mudanças junto com eventuais adaptações no restante do código.

Além disso, a arquitetura do Django organiza o código da aplicação em camadas com responsabilidades bem definidas — models, views, admin, serializers, forms, templates, URLs e testes — cada uma com um grau distinto de acoplamento com o schema do banco de dados. Essa separação arquitetural permite uma análise mais granular do que a oferecida por estudos anteriores de co-evolução, que, até onde sabemos, não distinguiram o código por camada arquitetural do framework: é possível identificar não apenas se o código foi co-modificado com o schema, mas especificamente quais camadas da arquitetura foram afetadas.

## 1.1 Objetivo

Este trabalho tem como objetivo investigar empiricamente os padrões de co-evolução entre schema de banco de dados e código de aplicação em projetos Django open-source, utilizando uma abordagem de Mineração de Repositórios de Software (MSR). Especificamente, o estudo busca caracterizar o grau de acoplamento entre mudanças de schema e mudanças no código, mapear como essas mudanças propagam pelas camadas da arquitetura Django e verificar se a natureza do projeto (aplicação full-stack versus biblioteca reutilizável) influencia os padrões observados.

## 1.2 Perguntas de Pesquisa

Três perguntas de pesquisa guiam a investigação, construindo uma narrativa progressiva que parte da quantificação do fenômeno, avança para sua decomposição por camada e tipo de operação, e conclui com a análise de fatores que podem explicar variações nos padrões observados:

**RQ1: Qual o grau de acoplamento entre mudanças de schema e mudanças no código de aplicação nos commits de projetos Django open-source?**

Esta pergunta mede o co-evolution ratio: a proporção de commits que introduzem migrations e que também alteram outros arquivos. Como a mudança conjunta de models e migrations é esperada em um framework com ORM, a pergunta se desdobra em outra: **quando entra uma migration, o que mais muda, em especial views, testes e templates, e quanto disso acontece por causa do schema?** A hipótese é que a maioria dos commits com migration também altera `models.py` (pois `makemigrations` parte de mudanças no modelo), mas uma parcela relevante não alcança camadas downstream como views, admin e testes, indicando acoplamento parcial.

**RQ2: Quais camadas da arquitetura Django são mais frequentemente co-modificadas em resposta a evoluções de schema, e como essa distribuição se relaciona com o tipo de operação de migration realizada?**

Esta pergunta cruza duas dimensões: a camada arquitetural afetada (model, view, admin, serializer, form, template, test, URL) e o tipo de operação de migration (CreateModel, AddField, RemoveField, AlterField, entre outros). A hipótese é que operações de ciclo de vida do modelo (CreateModel, DeleteModel) afetam mais camadas do que operações pontuais de campo (AddField, AlterField), pois a criação de um novo modelo frequentemente demanda views, URLs, admin e testes correspondentes.

**RQ3: Os padrões de co-evolução observados diferem entre aplicações Django full-stack e bibliotecas reutilizáveis?**

Esta pergunta compara as métricas de RQ1 e RQ2 entre dois grupos: aplicações full-stack (que possuem o ciclo completo de models, views, templates e admin) e bibliotecas reutilizáveis (que expõem models mas cujo código downstream reside em projetos de terceiros). A hipótese é que bibliotecas apresentam co-evolution ratio menor, pois mudanças de schema em libs propagam para código fora do repositório analisado.

## 1.3 Contribuições

Este trabalho oferece quatro contribuições:

1. **Caracterização empírica do acoplamento schema-código em Django.** Medição de quais camadas mudam nos commits que introduzem migrations em 124 projetos Django open-source, comparação com commits sem migration e exame, em uma amostra, do motivo das mudanças.

2. **Mapeamento da propagação por camada arquitetural.** Identificação de quais camadas da arquitetura Django (model, view, admin, serializer, form, template, test, URL) são mais frequentemente afetadas por mudanças de schema, cruzada com o tipo de operação de migration.

3. **Comparação entre aplicações e bibliotecas.** Segmentação do corpus em 86 aplicações full-stack e 38 bibliotecas reutilizáveis para investigar se a natureza do projeto influencia os padrões de co-evolução.

4. **Pipeline reprodutível.** Disponibilização de scripts open-source para mineração de repositórios Django, extração de operações de migration via AST, ligação ao commit de origem e cálculo de métricas, permitindo reprodução e extensão dos resultados.

## 1.4 Estrutura do Documento

O restante deste documento está organizado da seguinte forma. A Seção 2 apresenta a fundamentação teórica, cobrindo evolução de schema, o sistema de migrations do Django, Mineração de Repositórios de Software e o conceito de co-evolução schema-código. A Seção 3 revisa os trabalhos relacionados e posiciona este estudo em relação à literatura existente. A Seção 4 detalha a metodologia, incluindo o processo de seleção do corpus, a pipeline de extração e análise, e as métricas utilizadas. A Seção 5 apresenta os resultados obtidos para cada pergunta de pesquisa. Por fim, a Seção 6 discute as conclusões, limitações e direções para trabalhos futuros.


---

# 2 Fundamentação Teórica

Este capítulo apresenta os conceitos fundamentais que sustentam a investigação proposta. A Seção 2.1 discute a evolução de schemas de banco de dados e seus desafios. A Seção 2.2 detalha o framework Django e seu sistema de migrations, que constitui o objeto de análise deste trabalho. A Seção 2.3 introduz a Mineração de Repositórios de Software como abordagem metodológica. Por fim, a Seção 2.4 define co-evolução schema-código e situa o conceito na literatura.

---

## 2.1 Evolução de Schema de Banco de Dados

Sistemas de software que utilizam bancos de dados relacionais dependem de um esquema (schema) que define a estrutura das tabelas, colunas, tipos de dados, restrições de integridade e índices. Esse esquema não é estático: ao longo do ciclo de vida de uma aplicação, mudanças nos requisitos de negócio, correções de bugs e otimizações de desempenho frequentemente exigem alterações na estrutura do banco de dados. O tema é estudado há décadas: já em 1992 havia uma bibliografia anotada dedicada à evolução de schema (RODDICK, 1992).

A evolução de schema refere-se ao processo de modificar o esquema de um banco de dados enquanto se preserva a integridade dos dados existentes e a compatibilidade com o código da aplicação que o utiliza (CURINO; MOON; ZANIOLO, 2008). Esse processo envolve operações como criação e remoção de tabelas, adição e remoção de colunas, alteração de tipos de dados e modificação de restrições de integridade.

A importância da evolução de schema para a engenharia de software reside no fato de que o esquema do banco de dados serve como um contrato implícito entre a camada de persistência e as demais camadas da aplicação. Quando esse contrato é alterado — por exemplo, ao renomear uma coluna ou remover uma tabela — todo o código que depende da estrutura anterior pode ser afetado. Se essas dependências não forem atualizadas de forma coordenada, o resultado são inconsistências que podem causar falhas nos programas (MEURICE; NAGY; CLEVE, 2016).

Curino, Moon e Zaniolo (2008) definem Operadores de Modificação de Schema (*Schema Modification Operators*, SMOs), que representam mudanças atômicas, e os caracterizam quanto à redundância, à preservação de informação e à unicidade da operação inversa. Para discutir o efeito das operações sobre o código, este trabalho adota uma classificação própria, mais simples:

- **Operações aditivas:** criam novos elementos no schema sem afetar os existentes (ex.: adicionar uma nova tabela ou coluna). Essas operações geralmente são retrocompatíveis.
- **Operações destrutivas:** removem elementos do schema (ex.: remover uma coluna ou tabela). Essas operações podem causar inconsistências no código que referenciava os elementos removidos.
- **Operações de modificação:** alteram propriedades de elementos existentes (ex.: mudar o tipo de uma coluna, renomear uma tabela). O impacto depende da natureza da modificação.

Em sistemas tradicionais, a evolução de schema era frequentemente gerenciada por meio de scripts SQL executados manualmente pelos administradores de banco de dados. Essa abordagem é propensa a erros e dificulta a rastreabilidade das mudanças. Frameworks modernos de desenvolvimento web, como Django, Ruby on Rails e Laravel, introduziram sistemas de migrations que formalizam e automatizam esse processo, tornando as mudanças de schema versionáveis e reprodutíveis.

---

## 2.2 Django e o Sistema de Migrations

### 2.2.1 O framework Django

Django é um framework de desenvolvimento web em Python que segue o padrão arquitetural Model-View-Template (MVT), uma variação do Model-View-Controller (MVC). Lançado em 2005 e mantido pela Django Software Foundation, o framework é amplamente adotado tanto em projetos open-source quanto em aplicações comerciais, sendo utilizado por organizações como Mozilla, Instagram e Pinterest (DJANGO SOFTWARE FOUNDATION, 2024).

A arquitetura de uma aplicação Django é organizada em camadas com responsabilidades bem definidas:

- **Models (`models.py`):** definem a estrutura dos dados como classes Python. Cada classe de modelo corresponde a uma tabela no banco de dados, e cada atributo da classe corresponde a uma coluna. O ORM (Object-Relational Mapping) do Django traduz essas definições declarativas em operações SQL.
- **Views (`views.py`):** contêm a lógica de negócio que processa requisições HTTP e retorna respostas. Views acessam os dados através dos models.
- **Templates (`.html`):** definem a apresentação visual dos dados ao usuário.
- **Admin (`admin.py`):** fornece uma interface administrativa gerada automaticamente para gerenciar os dados dos models.
- **Forms (`forms.py`):** definem a validação e o processamento de formulários, frequentemente vinculados a models específicos.
- **Serializers (`serializers.py`):** utilizados em APIs REST (via Django REST Framework), convertem objetos de modelo em representações JSON e vice-versa.
- **URLs (`urls.py`):** mapeiam URLs para views.

Essa separação em camadas é relevante para este estudo porque cada camada possui um grau diferente de acoplamento com o schema do banco de dados. Models são diretamente vinculados ao schema; views, admin e serializers dependem dos models e, portanto, são indiretamente afetados por mudanças de schema; templates e URLs tipicamente têm acoplamento mais fraco.

### 2.2.2 O sistema de migrations do Django

O sistema de migrations do Django foi introduzido na versão 1.7 (2014) e constitui o mecanismo oficial para gerenciar a evolução do schema de banco de dados. O fluxo de trabalho típico segue três etapas:

1. O desenvolvedor altera as definições em `models.py` (adiciona um campo, cria um modelo, etc.).
2. O comando `python manage.py makemigrations` detecta automaticamente as diferenças entre os models e o estado atual do schema, gerando um arquivo de migration.
3. O comando `python manage.py migrate` aplica as migrations pendentes ao banco de dados.

Cada migration é um arquivo Python com uma estrutura canônica e padronizada:

```python
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('app_name', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='order',
            name='status',
            field=models.CharField(max_length=20, default='pending'),
        ),
    ]
```

A lista `operations` contém as operações de schema a serem aplicadas. O Django define um conjunto finito de tipos de operação, que podem ser agrupados em categorias:

| Categoria | Operações | Descrição |
|-----------|-----------|-----------|
| Ciclo de vida do modelo | `CreateModel`, `DeleteModel` | Criação e remoção de tabelas |
| Mudanças de campo | `AddField`, `RemoveField`, `AlterField`, `RenameField` | Adição, remoção e modificação de colunas |
| Índices e constraints | `AddIndex`, `RemoveIndex`, `AddConstraint`, `RemoveConstraint` | Gerenciamento de índices e restrições |
| Metadados | `AlterModelOptions`, `AlterModelTable`, `RenameModel`, `AlterUniqueTogether`, `AlterIndexTogether` | Propriedades do modelo que não alteram colunas diretamente |
| Customizadas | `RunSQL`, `RunPython`, `SeparateDatabaseAndState` | Operações arbitrárias definidas pelo desenvolvedor |

Essa estrutura padronizada é especialmente relevante para estudos empíricos porque permite a extração automatizada das operações de schema via parsing da Abstract Syntax Tree (AST) do Python, sem necessidade de executar o código ou instalar as dependências do projeto.

### 2.2.3 Migrations como artefatos de evolução de schema

As migrations do Django possuem propriedades que as tornam particularmente adequadas para o estudo de evolução de schema:

1. **Rastreabilidade:** como arquivos versionados no Git, cada migration pode ser associada ao commit que a introduziu, que registra a data e os outros arquivos modificados na mesma mudança. Um mesmo commit pode introduzir várias migrations.
2. **Parseabilidade:** a estrutura canônica do arquivo de migration permite a extração de operações via AST sem ambiguidade.
3. **Causalidade explícita:** o fluxo `models.py → makemigrations → migration` estabelece uma relação causal clara entre mudanças no modelo e operações de schema.
4. **Granularidade:** cada operação dentro de uma migration corresponde a uma mudança atômica no schema (um campo adicionado, uma tabela criada, etc.).

Essas propriedades distinguem as migrations do Django de abordagens anteriores baseadas na comparação de versões de arquivos SQL. Em Qiu, Li e Su (2013), por exemplo, a identificação das mudanças de schema exigiu a análise manual das diferenças entre revisões. Lawrence e Adachi (2021) já exploraram essa vantagem: extraíram as operações de schema de um sistema Django a partir de seus arquivos de migration e relatam que essa etapa foi relativamente simples graças ao mecanismo do framework.

---

## 2.3 Mineração de Repositórios de Software

Mineração de Repositórios de Software (MSR — Mining Software Repositories) é uma área de pesquisa em engenharia de software que utiliza técnicas de análise de dados para extrair informações úteis dos artefatos produzidos durante o desenvolvimento de software (HASSAN, 2008). Esses artefatos incluem sistemas de controle de versão (como Git), rastreadores de bugs, listas de e-mail, revisões de código e documentação.

O objetivo da MSR é transformar repositórios de software — que são fundamentalmente registros históricos de decisões de desenvolvimento — em fontes de evidência empírica sobre práticas, padrões e problemas de engenharia de software. A área consolidou-se ao longo das últimas duas décadas, com uma conferência dedicada (MSR — Mining Software Repositories) e aplicações em diversas subáreas da engenharia de software.

### 2.3.1 Técnicas utilizadas neste trabalho

Este estudo emprega três técnicas de MSR que são aplicadas de forma combinada:

**Análise de commits via Git.** O histórico de commits de um repositório registra cada modificação feita ao longo do tempo, incluindo quais arquivos foram alterados e a mensagem associada pelo desenvolvedor. A partir desse histórico, é possível identificar o commit que introduziu um arquivo específico (como uma migration) e listar todos os arquivos alterados em um dado commit.

**Parsing de AST (Abstract Syntax Tree).** A AST é uma representação estruturada do código-fonte que preserva sua semântica sintática. Em Python, o módulo `ast` da biblioteca padrão permite analisar arquivos `.py` e extrair informações estruturadas sem executar o código. No contexto deste trabalho, o parsing de AST é utilizado para extrair as operações de cada migration (tipo de operação, modelo afetado, campo quando aplicável) de forma confiável e automatizada.

**Classificação heurística de arquivos.** Os arquivos alterados em cada commit são classificados por seu papel na arquitetura Django com base em padrões de nomenclatura e caminho. Por exemplo, arquivos em diretórios `/migrations/` são classificados como migrations, arquivos nomeados `models.py` ou dentro de `/models/` são classificados como models, e assim por diante. Essa abordagem segue convenções amplamente adotadas no ecossistema Django.

### 2.3.2 Plataforma GitHub como fonte de dados

O GitHub é uma plataforma de hospedagem de código-fonte amplamente utilizada em projetos open-source. Para estudos de MSR, o GitHub oferece uma API de busca que permite filtrar repositórios por linguagem, número de estrelas, data de atividade e outros critérios, além de APIs para acessar a árvore de arquivos e o conteúdo de repositórios sem necessidade de clone completo.

A utilização de projetos open-source hospedados no GitHub como corpus de estudo é uma prática consolidada na literatura de engenharia de software empírica, embora apresente ameaças à validade conhecidas, como a presença de muitos projetos inativos, de repositórios pessoais e de repositórios que não são usados para desenvolvimento de software (KALLIAMVAKOU et al., 2014). Além disso, projetos open-source podem não ser representativos de software industrial.

---

## 2.4 Co-evolução Schema-Código

### 2.4.1 Definição

Co-evolução schema-código refere-se ao fenômeno pelo qual mudanças na estrutura do banco de dados (schema) e mudanças no código da aplicação ocorrem de forma coordenada ao longo do tempo. Quando o schema evolui — por exemplo, com a adição de um novo campo em uma tabela — o código que interage com essa tabela frequentemente precisa ser adaptado para refletir a mudança: novos formulários, consultas atualizadas, interfaces administrativas modificadas, testes ajustados.

A coordenação entre schema e código é essencial para a manutenção da consistência do sistema. Qiu, Li e Su (2013) estimaram que cada mudança atômica de schema é acompanhada, em média, de cerca de 10 a 100 linhas de código alteradas na mesma revisão. Meurice, Nagy e Cleve (2016) encontraram, em sistemas Java, acessos a tabelas e colunas já removidas que permaneceram no código, às vezes por anos.

### 2.4.2 Dimensões da co-evolução

A co-evolução schema-código pode ser analisada sob múltiplas dimensões:

**Acoplamento temporal.** Mede se mudanças de schema e mudanças no código ocorrem no mesmo commit, na mesma janela temporal, ou de forma desacoplada. Um alto grau de acoplamento temporal sugere que os desenvolvedores reconhecem e tratam a dependência entre schema e código como parte de uma mesma unidade lógica de trabalho.

**Amplitude de propagação (spread).** Mede quantos arquivos de código são alterados junto com uma mudança de schema. Uma mudança que afeta apenas `models.py` tem spread baixo; uma que requer adaptações em views, admin, serializers e testes tem spread alto.

**Profundidade arquitetural.** Identifica quais camadas da arquitetura são afetadas por uma mudança de schema. Em uma aplicação Django, espera-se que `models.py` seja quase sempre co-modificado (pois é a origem causal da migration), mas o grau de propagação para camadas mais distantes (views, templates, testes) pode variar.

**Impacto por tipo de operação.** Diferentes tipos de operação de schema podem ter impactos distintos na aplicação. Intuitivamente, operações de ciclo de vida (como `CreateModel`) devem afetar mais camadas do que operações pontuais (como `AlterField`), pois a criação de um novo modelo frequentemente exige views, URLs, admin e testes correspondentes.

### 2.4.3 Operacionalização neste estudo

Neste trabalho, a unidade de análise é o commit distinto que introduz ao menos uma migration: um commit que introduz várias migrations é contado uma única vez. A co-evolução é operacionalizada da seguinte forma: schema e código da aplicação são considerados co-evoluídos quando o commit que introduz a migration também altera arquivos de código. Essa definição — denominada same-commit co-evolution — é simples e reprodutível, embora possua limitações reconhecidas: mudanças no código podem ocorrer em commits posteriores à migration, e commits com muitas alterações não relacionadas (kitchen-sink commits) podem inflar artificialmente as métricas de co-evolução. Essas limitações são discutidas como ameaças à validade na Seção 4.5.

A métrica central derivada dessa operacionalização é o **co-evolution ratio**: a proporção dos commits distintos que introduzem migrations e que também alteram pelo menos um arquivo fora do diretório de migrations. Essa métrica quantifica o grau de acoplamento entre mudanças de schema e mudanças no código da aplicação.


---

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


---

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


---

# 5 Resultados

Este capítulo responde às três perguntas de pesquisa a partir de 11.685 migrations ligadas ao commit que as introduziu, em 122 repositórios. A unidade de análise é o commit distinto: um commit que cria três migrations conta uma vez. São 7.429 commits, dos quais 7.114 compõem a análise principal, depois das exclusões descritas na Seção 4.3.2.

Dois dos 124 repositórios do corpus não produziram dados. O `django-postgres-extra` tem três arquivos em pastas de migrations, nenhum com operações reconhecidas, e o `testhub_platform` não tem nenhum arquivo de migration na versão analisada. Ao todo, 488 migrations do corpus não têm operações reconhecidas pelo extrator e ficaram de fora.

Todos os valores são gerados por `scripts/compute_metrics.py` e estão em `results/metrics.md`. Os intervalos de confiança de 95% foram obtidos por reamostragem de repositórios inteiros, porque commits de um mesmo projeto tendem a se parecer.

---

## 5.1 RQ1: Grau de Acoplamento Schema-Código

*Qual o grau de acoplamento entre mudanças de schema e mudanças no código de aplicação nos commits de projetos Django open-source?*

### 5.1.1 Co-evolution ratio

Em 88,6% dos commits que introduzem migrations (IC 95%: 86,6–90,3), algum outro arquivo também muda. Entre os 117 repositórios com pelo menos cinco commits, a mediana é de 91,7%, com intervalo interquartil de 83,6% a 97,4%.

Esse valor alto é esperado e não deve ser lido como o achado principal. No Django, a migration costuma ser gerada a partir de uma alteração em models, e os dois arquivos seguem juntos para o commit: models aparece em 79,2% dos casos. O número indica, sobretudo, que o framework está sendo usado como foi projetado.

A pergunta mais informativa é o que muda além disso:

| Alcance da mudança | % dos commits |
|---|---|
| Algum arquivo além da migration | 88,6% |
| Algum arquivo além de migration e models | 75,7% |
| Alguma camada dependente (view, template, test, admin, serializer, form ou url) | 67,6% (IC 95%: 63,8–71,3) |

Entre os commits que alteram algum outro arquivo, a mediana é de cinco arquivos, sem contar migrations, e a média é de 14,2, puxada por poucos commits muito grandes.

### 5.1.2 O que muda junto, e como a contagem altera a resposta

A Figura 5 compara duas formas de medir a presença de cada camada.

| Camada | % dos commits em que aparece | IC 95% | % da soma de arquivos |
|---|---|---|---|
| model | 79,2% | 76,0–82,1 | 9,8% |
| outros `.py` | 53,2% | 48,5–57,5 | 18,5% |
| test | 40,2% | 32,6–47,7 | 13,1% |
| view | 33,1% | 28,5–38,0 | 5,4% |
| template | 30,8% | 25,3–36,9 | 10,7% |
| outros | 22,4% | 19,2–26,4 | 13,4% |
| admin | 22,2% | 18,1–26,0 | 2,6% |
| frontend | 15,2% | 11,3–19,5 | 17,3% |
| url | 14,1% | 11,8–16,8 | 1,7% |
| form | 12,0% | 9,4–15,2 | 1,3% |
| serializer | 11,4% | 7,8–14,7 | 1,6% |
| tradução | 2,8% | 1,2–5,0 | 4,7% |

As duas contagens levam a conclusões diferentes. Pela soma de arquivos, testes superam models. Pela presença por commit, models lidera com folga e testes aparecem em quatro de cada dez commits. A soma é sensível a commits gigantes: um único commit que altera 200 testes pesa mais do que dezenas de commits comuns. A presença não tem esse problema e por isso é a medida principal deste trabalho.

O resultado é estável. Considerando apenas commits com até 50 arquivos, nenhuma camada varia mais de 2,1 pontos percentuais. Exigir 20, 30 ou 50 migrations por repositório, em vez de 15, altera a presença de models, test, view, template e admin em no máximo 1,2 ponto.

### 5.1.3 Comparação com commits sem migration

Uma camada pode aparecer junto com migrations apenas porque muda com frequência em qualquer commit. Para verificar isso, cada commit com migration foi pareado com um commit sem migration do mesmo repositório e com o mesmo número de arquivos fora de models e migrations. Foram formados 3.458 pares (Figura 12).

| Camada | Com migration | Sem migration | Diferença (p.p.) | IC 95% | p (Holm) |
|---|---|---|---|---|---|
| admin | 25,8% | 6,0% | +19,8 | 15,5 a 23,9 | < 0,001 |
| form | 14,7% | 7,0% | +7,6 | 5,0 a 10,6 | < 0,001 |
| test | 46,8% | 40,6% | +6,2 | 2,7 a 9,9 | < 0,001 |
| serializer | 11,8% | 7,1% | +4,7 | 2,1 a 7,9 | 0,006 |
| template | 32,3% | 29,2% | +3,1 | 0,1 a 6,2 | 0,28 |
| view | 39,4% | 38,9% | +0,4 | −2,1 a 3,5 | 0,21 |
| url | 12,9% | 14,1% | −1,2 | −3,5 a 1,1 | 0,65 |

Admin, form, test e serializer aparecem mais em commits com migration do que em commits comparáveis. Para view, template e url não há evidência consistente de diferença. Em template, o intervalo de confiança fica pouco acima de zero, mas o teste corrigido não é significativo.

Quando o pareamento também exige que os dois commits alterem (ou não) models, só admin mantém diferença positiva clara (+11,7 p.p.; IC 95%: 8,5 a 15,3), e view passa a ser menos frequente nos commits com migration (−6,4 p.p.; IC 95%: −9,6 a −3,1). Parte do que se observa em testes, formulários e serializers parece, portanto, acompanhar qualquer mudança em models, e não especificamente a migration.

### 5.1.4 Quanto disso é por causa do schema

A co-ocorrência não diz por que um arquivo mudou. Para investigar o motivo, foram sorteados 100 commits, no máximo um por repositório, e neles 195 arquivos de view, teste e template. Quatro modelos de linguagem de fornecedores diferentes classificaram cada arquivo, de forma independente, segundo o codebook da Seção 4.4.3.

> **Resultado preliminar.** Os rótulos abaixo vêm apenas dos modelos de linguagem. A validação por uma pessoa, em 20 commits e às cegas, ainda não foi feita.

| Camada | Arquivos | Dependem do schema, ao menos em parte | IC 95% |
|---|---|---|---|
| view | 70 | 58,8% | 47,1–70,6 |
| test | 63 | 57,1% | 44,4–69,8 |
| template | 62 | 60,0% | 48,3–73,3 |
| **Total** | **195** | **58,6%** | **49,7–67,6** |

As porcentagens consideram os 191 arquivos em que houve maioria sobre depender ou não do schema. Segundo os modelos, cerca de seis em cada dez arquivos mudaram ao menos em parte por causa do schema. Os demais vieram no mesmo commit por pertencerem à mesma funcionalidade ou sem relação com ela. Os intervalos das três camadas se sobrepõem, e a amostra não permite afirmar que elas diferem entre si.

Os avaliadores concordaram bem na pergunta de dois lados, "depende ou não do schema" (α de Krippendorff = 0,90), e menos na escolha entre os cinco rótulos (α = 0,76). O resultado muda pouco quando se retira qualquer um dos quatro modelos (57,9% a 59,3%). Concordância entre modelos, porém, pode refletir vieses compartilhados e não prova que os rótulos estejam corretos (BALTES et al., 2025).

Uma verificação mecânica aponta na mesma direção: 75,9% dos arquivos considerados dependentes citam, nas linhas alteradas, um modelo ou campo da migration, contra 20,3% dos demais.

### 5.1.5 Discussão

A hipótese da RQ1 se confirma na maior parte: quase todos os commits com migration alteram algo mais, e cerca de um terço não alcança nenhuma camada dependente. O acoplamento com models é forte e esperado. Além dele, o quadro é menos direto do que a co-ocorrência sugere: uma view que aparece ao lado de uma migration, por exemplo, não é por si só sinal de propagação, já que não há evidência de que views mudem mais nesses commits do que em commits comparáveis sem migration.

Os dois resultados são compatíveis. A comparação com commits sem migration mede se a camada aparece *mais* do que o normal; a rotulagem mede se *aquela* alteração usa o que mudou no schema. Uma view pode depender do campo novo e, ainda assim, commits sem migration alterarem views com a mesma frequência por outros motivos.

Não é possível comparar diretamente essas porcentagens com as de estudos anteriores. Qiu, Li e Su (2013) também usam a mudança na mesma revisão, mas medem linhas alteradas. Vassiliadis et al. (2023) comparam o progresso mensal acumulado de schema e código por projeto, não a mudança no mesmo commit.

---

## 5.2 RQ2: Propagação por Camada e Tipo de Operação

*Quais camadas da arquitetura Django são mais frequentemente co-modificadas em resposta a evoluções de schema, e como essa distribuição se relaciona com o tipo de operação de migration realizada?*

A tabela mostra em que proporção dos commits com cada operação cada camada aparece (Figura 7). Um commit com várias operações conta uma vez em cada uma.

| Operação | Commits | Alguma camada dependente | model | view | test | template | admin |
|---|---|---|---|---|---|---|---|
| AddField | 3.013 | 78,2% | 90,6% | 41,6% | 42,6% | 41,6% | 26,1% |
| AlterField | 2.757 | 59,0% | 76,0% | 28,3% | 33,9% | 28,9% | 17,2% |
| CreateModel | 1.680 | 81,1% | 83,8% | 44,3% | 49,5% | 36,2% | 43,0% |
| RemoveField | 642 | 77,9% | 85,0% | 43,0% | 46,0% | 36,3% | 33,6% |
| DeleteModel | 214 | 78,5% | 78,5% | 46,3% | 51,4% | 31,8% | 44,9% |

Outras operações estão em `results/metrics.md`. Três padrões se destacam:

- **`AlterField` fica mais restrita.** Só 59,0% dos commits alcançam uma camada dependente, contra 78% a 81% nas outras operações da tabela. Entre os commits que contêm apenas esse tipo de operação, a proporção cai para 44,6%.
- **Criar ou apagar um modelo envolve mais o admin** (43,0% e 44,9%, contra 17,2% a 35,9% nas operações de campo).
- **Renomear tem alcance amplo.** `RenameModel` (84,4% de 64 commits) e `RenameField` (83,6% de 220) têm as maiores proporções, mas com menos casos.

A hipótese de que operações de ciclo de vida do modelo alcançam mais camadas do que operações de campo se confirma só em parte. `CreateModel` e `DeleteModel` ficam próximas de `AddField` e `RemoveField`. O contraste maior é o de `AlterField`, que alcança menos camadas dependentes do que adicionar, remover ou renomear campos e criar ou apagar modelos. `AlterModelOptions` fica em nível parecido (60,3%). Uma explicação possível, não testada aqui, é que muitas alterações de campo tratam de detalhes internos, como tamanho máximo ou texto de ajuda. Essas comparações são descritivas: os grupos se sobrepõem e não foi aplicado teste de hipótese.

---

## 5.3 RQ3: Aplicações e Bibliotecas

*Os padrões de co-evolução observados diferem entre aplicações Django full-stack e bibliotecas reutilizáveis?*

A comparação usa a proporção de cada repositório com pelo menos cinco commits (81 aplicações e 36 bibliotecas), com teste de Mann-Whitney bilateral e correção de Holm para dez métricas. Como bibliotecas têm menos migrations e o tamanho se correlaciona com o co-evolution ratio (Spearman ρ = −0,25; p = 0,008), a tabela inclui a correlação parcial de postos, que desconta o número de commits.

| Métrica | Aplicações (mediana) | Bibliotecas (mediana) | p (Holm) | r parcial | p parcial |
|---|---|---|---|---|---|
| algum outro arquivo | 90,8% | 93,4% | 0,084 | 0,09 | 0,34 |
| alguma camada dependente | 71,4% | 77,9% | 0,33 | 0,00 | 0,98 |
| view | 37,5% | 2,3% | < 0,001 | −0,50 | < 0,001 |
| url | 16,1% | 0,0% | < 0,001 | −0,48 | < 0,001 |
| template | 30,8% | 7,7% | < 0,001 | −0,34 | < 0,001 |
| test | 29,3% | 66,7% | < 0,001 | 0,38 | < 0,001 |

**Não há evidência de que o grau geral de acoplamento seja diferente.** A hipótese de que bibliotecas teriam proporção menor não se confirma, e a pequena diferença a favor delas desaparece quando se desconta o tamanho.

**O que muda é o tipo de arquivo.** Aplicações alteram mais views, URLs e templates; bibliotecas, mais testes. Parte disso vem de migrations que pertencem a projetos de teste ou exemplo dentro das bibliotecas. Sem elas, restam 27 bibliotecas, e as diferenças em view (p = 0,002), url (p = 0,012) e serializer (p = 0,007) se mantêm, enquanto as de test e template deixam de ser significativas após a correção (p = 0,060 em ambas).

---

## 5.4 Efeito da Correção da Extração

Uma versão anterior desta análise usava `git log --follow` para achar o commit de cada migration. Esse comando segue arquivos por semelhança de conteúdo, e migrations são muito parecidas entre si. Das 11.596 migrations comparáveis, 3.506 (30,2%) estavam ligadas a outro commit. A tabela aplica uma mudança por vez.

| Etapa | n | Algum outro arquivo | Alguma camada dependente | model | test | view | template |
|---|---|---|---|---|---|---|---|
| Versão anterior | 11.624 | 82,7% | 64,6% | 73,8% | 40,4% | 33,9% | 32,6% |
| 1. Ligação corrigida | 11.685 | 83,2% | 66,5% | 75,2% | 43,9% | 37,5% | 34,5% |
| 2. Uma linha por commit | 7.429 | 86,6% | 65,7% | 77,9% | 40,4% | 32,3% | 28,8% |
| 3. Exclusões | 7.114 | 88,6% | 67,0% | 79,8% | 41,0% | 32,5% | 29,0% |
| 4. Classificador revisado | 7.114 | 88,6% | 67,6% | 79,2% | 40,2% | 33,1% | 30,8% |

A conclusão geral da RQ1 resiste à correção. O efeito nos projetos individuais é maior: no BookWyrm, o co-evolution ratio passa de 90,0% para 80,3%, somadas todas as etapas. Em contrapartida, duas conclusões anteriores não se sustentam: a de que testes mudam mais do que models e a de que bibliotecas são mais acopladas do que aplicações.

---

## 5.5 Resumo dos Resultados

| RQ | Achado principal |
|----|-----------------|
| **RQ1** | 88,6% dos commits com migration alteram outros arquivos e 67,6% alcançam uma camada dependente. Admin, form, test e serializer aparecem mais do que em commits comparáveis; para view, template e url não há evidência consistente de diferença. Segundo os modelos de linguagem, cerca de 59% dos arquivos de view, teste e template dependem do schema (preliminar). |
| **RQ2** | Models lidera em presença (79,2%), seguida por testes (40,2%), views (33,1%) e templates (30,8%). `AlterField` alcança menos camadas dependentes do que adicionar, remover ou renomear campos e criar ou apagar modelos. |
| **RQ3** | Não há evidência de que o grau geral de acoplamento difira entre aplicações e bibliotecas. Diferem os arquivos envolvidos, principalmente views e URLs. |


---

# 6 Conclusão

Este trabalho investigou a co-evolução entre schema de banco de dados e código de aplicação em 124 projetos Django open-source. A análise ligou 11.685 migrations aos 7.429 commits que as introduziram, mediu quais camadas mudam nesses commits, comparou-os com commits sem migration e examinou, em uma amostra, por que os arquivos mudaram.

---

## 6.1 Contribuições

### 6.1.1 Pipeline reprodutível

A principal contribuição é uma pipeline aberta que vai da busca de repositórios às tabelas e figuras. O commit analisado em cada repositório está registrado, os dados intermediários estão disponíveis, falhas do Git são reportadas em vez de ignoradas e casos duvidosos são marcados. Duas execuções seguidas da ligação entre migrations e commits, sobre os mesmos clones, produziram arquivos idênticos.

O trabalho também documenta uma armadilha metodológica: `git log --follow` atribuiu a outro commit 30,2% das migrations comparáveis. Outros estudos que acompanham arquivos gerados a partir de um mesmo molde podem estar sujeitos ao mesmo problema.

### 6.1.2 Caracterização da co-evolução em Django

- **RQ1.** Em 88,6% dos commits com migration algum outro arquivo muda. Isso é esperado em um framework com ORM. Além de models, 67,6% alcançam ao menos uma camada dependente. Em relação a commits comparáveis sem migration, admin, form, test e serializer aparecem mais; para view, template e url não há evidência consistente de diferença. Na amostra, quatro modelos de linguagem consideraram que cerca de 59% dos arquivos de view, teste e template mudaram ao menos em parte por causa do schema, resultado ainda sem validação humana.
- **RQ2.** O alcance varia conforme a operação, em comparação descritiva. `AlterField` envolve menos camadas dependentes do que adicionar, remover ou renomear, e criar ou apagar modelos envolve mais o admin.
- **RQ3.** Não há evidência de diferença no grau geral de acoplamento entre aplicações e bibliotecas. As diferenças estão nos arquivos envolvidos, principalmente views e URLs.

Em conjunto, os resultados indicam, de forma ainda preliminar, que mudar no mesmo commit não equivale a mudar por causa do schema.

---

## 6.2 Limitações

- **Mesmo commit.** Adaptações feitas em commits posteriores não são vistas, e alterações sem relação com a migration são contadas. O valor medido pode tanto subestimar quanto superestimar a co-evolução real.
- **Causalidade.** A comparação com commits sem migration mostra associação. A rotulagem trata do motivo, mas cobre 195 arquivos, só de view, teste e template, em commits com até 30 arquivos.
- **Rótulos sem validação humana.** Os resultados da Seção 5.1.4 são estimativas de modelos de linguagem. Com 20 commits, a validação prevista será suficiente para detectar problemas graves, não para medir o erro com precisão.
- **Camadas por nome e caminho.** Projetos fora das convenções do Django podem ser classificados de forma incorreta, e mais da metade dos commits altera arquivos Python sem camada definida.
- **Corpus.** Só projetos abertos do GitHub, com pelo menos 20 estrelas e 15 migrations. Os resultados não se estendem a sistemas industriais ou a outros frameworks sem novo estudo.

---

## 6.3 Trabalhos Futuros

1. **Ampliar a rotulagem humana,** com mais commits e uma segunda pessoa, e estendê-la a admin, forms e serializers.
2. **Janela temporal expandida,** para captar adaptações feitas nos commits seguintes à migration.
3. **Análise temporal,** para verificar se o padrão muda conforme o schema amadurece.
4. **Outros frameworks com migrations,** como Rails, Laravel e Alembic.
5. **Ferramentas de apoio** que indiquem, a partir das operações de uma migration, camadas que costumam precisar de revisão.
6. **Bibliotecas e seus consumidores,** para medir o efeito de mudanças de schema fora do repositório de origem.


---

# REFERÊNCIAS

AHMED, T. *et al.* Can LLMs replace manual annotation of software engineering artifacts? *In*: IEEE/ACM INTERNATIONAL CONFERENCE ON MINING SOFTWARE REPOSITORIES (MSR), 22., 2025, Ottawa. **Proceedings [...]**. [*S. l.*]: IEEE, 2025. p. 526–538.

BALTES, S. *et al.* **Guidelines for empirical studies in software engineering involving large language models**. 2025. Preprint. Disponível em: https://arxiv.org/abs/2508.15503. Acesso em: 26 dez. 2026.

CHEN, T.-H. *et al.* An empirical study on the practice of maintaining object-relational mapping code in Java systems. *In*: IEEE/ACM INTERNATIONAL WORKING CONFERENCE ON MINING SOFTWARE REPOSITORIES (MSR), 13., 2016, Austin. **Proceedings [...]**. New York: ACM, 2016. p. 165–176.

CLEVE, A. *et al.* Understanding database schema evolution: a case study. **Science of Computer Programming**, Amsterdam, v. 97, p. 113–121, 2015.

CURINO, C.; MOON, H. J.; ZANIOLO, C. Graceful database schema evolution: the PRISM workbench. **Proceedings of the VLDB Endowment**, New York, v. 1, n. 1, p. 761–772, 2008.

DJANGO SOFTWARE FOUNDATION. **Django documentation**. 2024. Disponível em: https://docs.djangoproject.com/. Acesso em: 20 set. 2026.

GALL, H.; HAJEK, K.; JAZAYERI, M. Detection of logical coupling based on product release history. *In*: INTERNATIONAL CONFERENCE ON SOFTWARE MAINTENANCE (ICSM), 1998, Bethesda. **Proceedings [...]**. [*S. l.*]: IEEE, 1998. p. 190–198.

HASSAN, A. E. The road ahead for mining software repositories. *In*: FRONTIERS OF SOFTWARE MAINTENANCE (FoSM), 2008, Beijing. **Proceedings [...]**. Piscataway: IEEE, 2008. p. 48–57.

HERBOLD, S. *et al.* A fine-grained data set and analysis of tangling in bug fixing commits. **Empirical Software Engineering**, [*s. l.*], v. 27, n. 6, art. 125, 2022.

HERZIG, K.; ZELLER, A. The impact of tangled code changes. *In*: WORKING CONFERENCE ON MINING SOFTWARE REPOSITORIES (MSR), 10., 2013, San Francisco. **Proceedings [...]**. [*S. l.*]: IEEE, 2013. p. 121–130.

HINDLE, A.; GERMAN, D. M.; HOLT, R. What do large commits tell us? A taxonomical study of large commits. *In*: INTERNATIONAL WORKING CONFERENCE ON MINING SOFTWARE REPOSITORIES (MSR), 2008, Leipzig. **Proceedings [...]**. New York: ACM, 2008. p. 99–108.

KALLIAMVAKOU, E. *et al.* The promises and perils of mining GitHub. *In*: IEEE/ACM INTERNATIONAL WORKING CONFERENCE ON MINING SOFTWARE REPOSITORIES (MSR), 11., 2014, Hyderabad. **Proceedings [...]**. New York: ACM, 2014. p. 92–101.

LANDIS, J. R.; KOCH, G. G. The measurement of observer agreement for categorical data. **Biometrics**, Washington, v. 33, n. 1, p. 159–174, 1977.

LAWRENCE, W.; ADACHI, E. Assessing the occurrence of blocking operations in database schema evolution: a case study. *In*: WORKSHOP DE VISUALIZAÇÃO, EVOLUÇÃO E MANUTENÇÃO DE SOFTWARE (VEM), 9., 2021, Joinville. **Anais [...]**. Porto Alegre: Sociedade Brasileira de Computação, 2021. p. 6–10.

LIU, W.; MONDAL, S.; CHEN, T.-H. An empirical study on the characteristics of database access bugs in Java applications. **ACM Transactions on Software Engineering and Methodology**, New York, v. 33, n. 7, p. 1–25, 2024.

MCHUGH, M. L. Interrater reliability: the kappa statistic. **Biochemia Medica**, [*s. l.*], v. 22, n. 3, p. 276–282, 2012.

MEURICE, L.; CLEVE, A. DAHLIA: a visual analyzer of database schema evolution. *In*: IEEE CONFERENCE ON SOFTWARE MAINTENANCE, REENGINEERING AND REVERSE ENGINEERING (CSMR-WCRE), 2014, Antwerp. **Proceedings [...]**. Piscataway: IEEE, 2014. p. 464–468.

MEURICE, L.; NAGY, C.; CLEVE, A. Detecting and preventing program inconsistencies under database schema evolution. *In*: IEEE INTERNATIONAL CONFERENCE ON SOFTWARE QUALITY, RELIABILITY AND SECURITY (QRS), 2016, Vienna. **Proceedings [...]**. Piscataway: IEEE, 2016. p. 262–273.

OLIVA, G. A.; GEROSA, M. A. Change coupling between software artifacts. *In*: **The art and science of analyzing software data**. [*S. l.*]: Elsevier, 2015. p. 285–323.

QIU, D.; LI, B.; SU, Z. An empirical analysis of the co-evolution of schema and code in database applications. *In*: ACM SIGSOFT INTERNATIONAL SYMPOSIUM ON FOUNDATIONS OF SOFTWARE ENGINEERING (FSE), 2013, Saint Petersburg. **Proceedings [...]**. New York: ACM, 2013. p. 125–135.

RALPH, P. *et al.* **Empirical standards for software engineering research**. 2020. Preprint. Disponível em: https://arxiv.org/abs/2010.03525. Acesso em: 26 dez. 2026.

RODDICK, J. F. Schema evolution in database systems: an annotated bibliography. **ACM SIGMOD Record**, New York, v. 21, n. 4, p. 35–40, 1992.

TEIXEIRA, L.; SILVA, E. L. **django-smells:** a static analysis tool for detecting code smells in Django projects. Versão 1.0.0. 2026. Software. DOI: 10.5281/zenodo.21840280. Disponível em: https://github.com/STAR-RG/django-smells. Acesso em: 20 set. 2026.

VASSILIADIS, P. *et al.* Joint source and schema evolution: insights from a study of 195 FOSS projects. *In*: INTERNATIONAL CONFERENCE ON EXTENDING DATABASE TECHNOLOGY (EDBT), 26., 2023, Ioannina. **Proceedings [...]**. OpenProceedings.org, 2023. p. 27–39.

ZIMMERMANN, T. *et al.* Mining version histories to guide software changes. *In*: INTERNATIONAL CONFERENCE ON SOFTWARE ENGINEERING (ICSE), 26., 2004, Edinburgh. **Proceedings [...]**. [*S. l.*]: IEEE, 2004. p. 563–572.


---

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


---

