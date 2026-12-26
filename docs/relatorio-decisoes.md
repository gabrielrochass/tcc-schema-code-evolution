# Relatório de decisões

Para entender e defender cada escolha metodológica. Dados de 26/12/2026; números em `results/metrics.md` e `results/labels.json`.

## Resumo

**O que mudou**
- 30,2% das migrations comparáveis estavam ligadas ao commit errado. Foi corrigido.
- A unidade passou de migration para commit. Models, e não testes, é a camada mais presente.
- "Bibliotecas são mais acopladas" deixou de se sustentar. Não há evidência de diferença no grau geral; diferem os tipos de arquivo.
- O foco saiu do número alto (esperado em um ORM) e foi para o que mais muda e por quê.

**O que se manteve**
- Quase todo commit com migration altera algo mais: 82,7% antes, 88,6% agora.

**O que ainda é incerto**
- Os ~59% de arquivos que dependem do schema vêm só de LLMs. Falta a validação humana.
- Se a RQ3 fica, e quantos commits rotular à mão.

---

## Fichas de decisão

### 1. Ligar cada migration ao commit de origem

- **Problema:** `git log --follow` segue arquivos parecidos. No BookWyrm, `0012_attachment` (nov/2020) foi ligada ao commit que criou `0004_tag` (fev/2020).
- **Alternativas:**

| Opção | Por que não |
|---|---|
| Manter e justificar | 30,2% de ligações diferentes é erro demais para justificar |
| Tirar o `--follow` e ignorar renomeações | Uma pasta movida viraria "criação" de todas as suas migrations |
| Seguir renomeações com semelhança menor que 100% | Volta ao problema original: migrations são parecidas demais |
| **Seguir só renomeações idênticas** | Escolhida. Perde movidas com edição, que são marcadas |

- **O que mudou:** algum outro arquivo, 82,7% → 83,2%; test, 40,4% → 43,9%; view, 33,9% → 37,5%. O efeito no total é pequeno porque os erros se compensam em parte; em cada projeto pode ser grande.
- **Limite:** arquivos movidos e editados não têm a origem recuperada.
- **Se a banca perguntar "como sabe que agora está certo?"** Testes com commits conhecidos, 30 ligações alteradas conferidas por outro comando sem nenhum erro, e uma revisão independente que comparou outra amostra de 290 com o Git, também sem erro.

### 2. Excluir casos duvidosos

- **Problema:** importação inicial, squash, arquivo movido ou renumerado não são a criação original da mudança.
- **Alternativas:** manter tudo (mistura reorganização com evolução) ou **marcar, excluir e mostrar o efeito** (escolhida).
- **O que mudou:** 7.429 → 7.114 commits; algum outro arquivo, 86,6% → 88,6%. As renumeradas foram achadas só na revisão do código e só 24% desses commits alteram outro arquivo.
- **Limite:** a exclusão eleva um pouco o resultado principal. Sem ela, o valor é 86,6%.

### 3. Contar commits, não migrations

- **Problema:** um commit com nove migrations contava nove vezes, e o texto chamava pares de "commits".
- **O que mudou:** spread mediano (nos commits que alteram algo mais), 8 → 5 arquivos; algum outro arquivo, 83,2% → 86,6%.
- **Limite:** nenhum relevante. Era um erro.

### 4. Presença da camada como medida principal

- **Problema:** somar arquivos dá peso enorme a poucos commits. O orientador apontou isso.
- **Alternativas:** soma (mantida como secundária), média por repositório (reportada ao lado, com diferença de até 9,4 pontos em "outros" e de até 4,6 nas camadas do Django) e **presença** (escolhida).
- **O que mudou:** models vai do sexto lugar na soma para primeiro na presença.
- **Limite:** presença não diz o tamanho da mudança; um arquivo ou cinquenta contam igual.

### 5. Não filtrar commits grandes

- **Alternativas:** cortar em 50 arquivos ou **manter e refazer com o corte** (escolhida). Não existe limite padrão na literatura.
- **O que mudou:** nada relevante. Nenhuma camada varia mais de 2,1 pontos.

### 6. Classificador de camadas

- **Problema:** `latest.py` contava como teste e `tests/views/x.py` como view.
- **O que mudou:** template, 29,0% → 30,8%; test, 41,0% → 40,2%; models e view, menos de 1 ponto.
- **Limite:** 53,2% dos commits alteram Python sem camada definida.

### 7. Comparar com commits sem migration

- **Problema:** views mudam em muitos commits. Ver uma view ao lado de uma migration não prova nada.
- **Alternativas:** só descrever (não separa coincidência); comparar sem parear (commits com migration são maiores); **parear por repositório e tamanho** (escolhida).
- **O que mudou:** é o que mais altera a interpretação. View, template e url deixam de poder ser citadas como camadas que o schema "puxa".
- **Correção importante:** a primeira versão usava um teste que tratava commits do mesmo projeto como independentes, e indicava diferença também em view, template e url. O teste atual compara projetos.
- **Limite:** é associação. Pareando também por models, só admin mantém diferença positiva clara.

### 8. Amostra de 100 commits

- **Alternativas:** 20 (serve para testar o método, não para estimar), 40 (cabia na estimativa inicial de custo) ou **100** (o custo real permitiu).
- **Desenho:** no máximo um commit por repositório, para que projetos grandes não dominem; view, teste e template alternados.
- **Limite:** cada repositório pesa igual, e commits com mais de 30 arquivos ficaram fora. O resultado vale para esse recorte.

### 9. Codebook

- **Decisão:** uma pergunta-teste ("Se a mudança de schema fosse retirada do commit, e todo o resto fosse mantido, esta alteração ainda faria sentido e funcionaria?") e cinco rótulos.
- **Alternativa:** procurar o nome do campo no diff. É objetivo, mas erra: 20,3% dos arquivos tidos como não dependentes citam algum nome, e 24,1% dos dependentes não citam. Ficou como conferência.
- **Limite:** o texto foi redigido com apoio do Claude, que também é um dos avaliadores. Sem ele, o resultado é 57,9% em vez de 58,6%.

### 10. LLMs como avaliadoras

- **Alternativas:** só humano (mais fiel ao pedido, amostra menor); só LLMs (erro desconhecido); **LLMs e humano às cegas** (escolhida).
- **Por que quatro fornecedores:** reduzir vieses em comum. Detalhes em `rotulagem-llm.md`.
- **Limite:** concordância entre elas não prova acerto.
- **Se a banca perguntar "por que confiar em LLM?"** Não pedimos confiança: por isso há validação humana, e até ela existir o resultado é apresentado como preliminar.

### 11. Validação humana

- **Decisão:** 20 commits, sendo 10 sorteados e 10 com maior divergência entre as LLMs. Quem rotula não sabe qual é qual.
- **Por que não só os divergentes:** se todas errarem do mesmo jeito, não há divergência para olhar.
- **Limite:** são 39 arquivos. Detecta problema grave, não mede o erro com precisão. O juiz do plano recomendou cerca de 50 commits a mais.

### 12. Testes estatísticos

- **Problema:** o teste antigo da RQ3 era unilateral, com direção escolhida depois de ver os dados.
- **Decisão:** testes bilaterais, correção para múltiplas comparações e incerteza medida entre repositórios.
- **O que mudou:** p = 0,006 virou 0,084 na diferença geral entre apps e bibliotecas.

### 13. RQ3

- **Alternativas:** cortar já, aprofundar ou **manter curta** (escolhida, como o orientador sugeriu).
- **O que mudou:** a conclusão anterior, "bibliotecas são mais acopladas", deixou de se sustentar. Agora não há evidência de diferença no grau geral.
- **Limite:** sem projetos de teste restam 27 bibliotecas; só view, url e serializer continuam diferentes.

---

## Comparação com boas práticas

### Engenharia de software

| Prática | Situação | Observação |
|---|---|---|
| Testes de regressão | Atende em parte | Cobrem ligação e classificador. As métricas foram conferidas por revisão, sem teste automático |
| Falhar de forma visível | Atende em parte | Vale para a ligação; antes, erros do Git viravam "sem dados". A extração ainda trata arquivo com erro de sintaxe como migration sem operações |
| Versões fixas | Atende | Bibliotecas e commit de cada repositório |
| Mesma entrada, mesma saída | Atende em parte | Extração, ligação, commits de comparação e métricas foram refeitos com arquivos idênticos. As LLMs podem variar |
| Dados brutos preservados | Atende | Versão antiga e respostas das LLMs guardadas |
| Segredos fora do Git | Atende | Chaves só no `.env`. A chave do OpenRouter passou por um chat e deve ser trocada |
| Revisão por outra pessoa | Não atende | Houve revisão por agente de IA. Falta uma pessoa |
| Integração contínua | Não atende | Testes rodam à mão |
| Licença e arquivo permanente | Não atende | Falta escolher licença e arquivar com DOI, por exemplo no Zenodo |

### Pesquisa em mineração de repositórios

| Prática | O que diz a fonte | Situação |
|---|---|---|
| Acompanhar renomeações | A documentação do Git diz que `--follow`, no modo padrão, "does not work well on non-linear history" e que o limiar padrão é 50% [1] | Atende |
| Commits grandes | Costumam ser "ignored as outliers", mas "in many cases these commits are fundamentally important" [2] | Atende: resultados com e sem |
| Commits misturados | Em correções de bugs em Java, "between 7% and 20%" [3]; outro estudo mede que só 17% a 32% das linhas corrigem o problema (66% a 87% considerando só código de produção) [4] | Atende em parte: tratado só na amostra |
| Mesmo commit como co-mudança | Suposição usada "in most cases" [5] | Atende, com a ressalva de que não prova causa |
| Conferir à mão | Qiu, Li e Su revisaram 146 revisões, 10% do total [6] | Pendente |
| Justificar e validar a seleção | O padrão da ACM SIGSOFT pede justificativa e validação dos critérios, e critica estrelas como medida de popularidade [7] | Atende em parte: estrelas são só filtro; os critérios não foram validados à mão |
| Número de autores por projeto | "The number of committers should be considered" [8] | Não atende |
| Mais de um avaliador | O mesmo padrão pede "multiple annotators" e medida de concordância [7] | Atende em parte: um humano, pendente, e quatro LLMs |
| LLMs como avaliadoras | "High inter-model agreement can reflect shared model biases" [9]. Em julgar avisos de análise estática, a concordância com humanos foi de só 0,15, a pior das dez tarefas; em outras, ficou próxima à concordância entre humanos [10] | Atende em parte: tudo registrado, falta o humano |

### Dá para comparar nossos números com os de outros estudos?

Não diretamente.

| Estudo | O que mede | Por que não comparar |
|---|---|---|
| Qiu, Li e Su (2013) [6] | Cerca de 72% das revisões com mudança de schema traziam informação útil | Mede se a revisão é informativa, em sistemas com arquivos SQL |
| Vassiliadis et al. (2023) [11] | Cerca de 20% dos projetos evoluem schema e código juntos | Compara progresso mensal por projeto, não por commit |
| Lawrence e Adachi (2021) [12] | Operações de migrations em um sistema Django industrial | Não analisa o código da aplicação |

O último mostra que **já houve estudo de migrations Django**. O diferencial aqui é olhar o código que muda junto, em muitos projetos.

---

## Perguntas prováveis da banca

**O número alto não é óbvio?** Sim, em relação a models. Por isso o foco está nas outras camadas e na comparação com commits sem migration.

**Então o schema causa mudanças em views?** Às vezes. Na amostra, cerca de 59% das views dependem do schema, segundo as LLMs. Mas não há evidência de que views sejam mais frequentes em commits com migration do que em commits comparáveis, então a simples presença não indica propagação.

**Por que os resultados mudaram em relação à versão anterior?** Um erro na ligação com commits, apontado pelo orientador, e a contagem por migration. A Seção 5.4 mostra o efeito de cada correção.

**E o código adaptado em commits seguintes?** Não é medido. É limitação e trabalho futuro.

**Por que 15 migrations?** É uma escolha para ter histórico suficiente. Com 20, 30 ou 50, a presença de models, testes, views, templates e admin muda no máximo 1,2 ponto.

**Qual foi o papel da IA?** Apoio na programação, na redação e na revisão, além de quatro modelos como avaliadores. Confirme com o orientador como declarar isso na monografia.

---

## Fontes

Trechos entre aspas foram lidos na fonte por um agente de pesquisa em 26/12/2026. Confira as que for citar na defesa.

1. Git, [git-log](https://git-scm.com/docs/git-log).
2. Hindle, German e Holt (2008), [What do large commits tell us?](https://plg.uwaterloo.ca/~migod/846/papers/msr08-hindle.pdf)
3. Herzig e Zeller (2013), [The impact of tangled code changes](https://www.st.cs.uni-saarland.de/publications/files/herzig-msr-2013.pdf).
4. Herbold et al. (2022), [Tangling in bug fixing commits](https://arxiv.org/pdf/2011.06244).
5. Oliva e Gerosa (2015), [Change coupling between software artifacts](https://www.ime.usp.br/~gerosa/papers/changecoupling.pdf).
6. Qiu, Li e Su (2013), [Co-evolution of schema and code](https://www.cs.ucdavis.edu/~su/publications/fse13-db-study.pdf).
7. ACM SIGSOFT, [Repository Mining Standard](https://raw.githubusercontent.com/acmsigsoft/EmpiricalStandards/master/docs/standards/RepositoryMining.md).
8. Kalliamvakou et al. (2014), [Promises and perils of mining GitHub](https://kblincoe.github.io/publications/2014_MSR_Promises_Perils.pdf).
9. Baltes et al. (2025), [Guidelines for studies involving LLMs](https://arxiv.org/pdf/2508.15503).
10. Ahmed et al. (2025), [Can LLMs replace manual annotation?](https://arxiv.org/pdf/2408.05534)
11. Vassiliadis et al. (2023), [Joint source and schema evolution](https://openproceedings.org/2023/conf/edbt/paper-160.pdf).
12. Lawrence e Adachi (2021), DOI 10.5753/vem.2021.17209.
