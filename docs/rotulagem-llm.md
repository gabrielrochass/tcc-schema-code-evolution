# Rotulagem com modelos de linguagem

Registro do que foi feito em 26/12/2026. Scripts: `sample_commits.py`, `label_with_llms.py`, `aggregate_labels.py`.

## Papel dos modelos

São avaliadores extras. Não substituem a análise manual pedida pelo orientador. Até a planilha humana ser preenchida, todo resultado é preliminar.

## Painel

| Modelo | Acesso | Preço por milhão de tokens (entrada / saída) | Custo real |
|---|---|---|---|
| Qwen4 Max (`qwen/qwen4-max`) | OpenRouter, provedor Alibaba | US$ 1,42 / 4,27 | US$ 0,59 |
| Mistral Large 4 (`mistralai/mistral-large-4-0`) | OpenRouter, provedor Mistral | US$ 0,70 / 2,10 | US$ 0,79 |
| GLM 5.3 (`z-ai/glm-5.3`) | OpenRouter, provedor Z.AI | US$ 1,40 / 4,40 | US$ 0,42 |
| Claude Opus 5.6 | Agentes do Claude Code | sem cobrança no OpenRouter | – |

**Total no OpenRouter: US$ 1,84,** incluindo US$ 0,04 do teste inicial e as respostas inválidas. O saldo antes era de US$ 3,22.

**Por que estes:** quatro fornecedores diferentes, para reduzir vieses em comum; nenhum modelo pequeno; todos os do OpenRouter aceitam temperatura 0 e resposta estruturada; e o conjunto cabia no saldo. Modelos mais caros foram descartados pelo custo. Nenhuma comparação prévia de qualidade entre modelos foi feita para esta tarefa.

## Parâmetros

- Temperatura 0, semente 2026, esforço de raciocínio baixo, até 6.000 tokens de saída, resposta em JSON com esquema fixo, provedor fixado e sem troca automática.
- No Claude Code não há controle de temperatura nem de semente. Cinco agentes novos rotularam 20 commits cada, lendo os mesmos textos, com instrução de não abrir outros arquivos. Cada agente viu 20 itens na mesma conversa; os demais modelos viram um por vez.
- Uma única rodada, sem exemplos no prompt (*zero-shot*).

## O que cada modelo recebeu

O codebook, a mensagem do commit, a lista de arquivos alterados, o diff das migrations (até 5.000 caracteres), o dos models (até 8.000) e o de cada arquivo a rotular (até 14.000). Em 20 dos 100 commits algum diff foi cortado. Só foram enviados dados de repositórios públicos. O resumo criptográfico de cada prompt está gravado junto da resposta, e `label_with_llms.py --prompts PASTA` recria os textos.

## Falhas

- O Mistral esgotou os 6.000 tokens raciocinando em sete respostas, de cinco commits. Três se resolveram ao repetir. C055 e C092 falharam duas vezes e foram refeitos com limite de 16.000. As respostas inválidas foram guardadas.
- Mudança na amostra: o teste inicial usou três commits de uma amostra de 40. Como o custo ficou abaixo do estimado, a amostra passou para 100, e arquivos `__init__.py`, geralmente vazios, deixaram de ser elegíveis. As respostas do teste estão em `data/labels/pilot/` e não entram nos resultados.
- O codebook não trata de arquivos gerados vazios ao criar uma app. Eles aparecem em pelo menos três commits.

## Resultado

| Medida | Valor |
|---|---|
| Arquivos rotulados | 195, em 100 commits |
| Unanimidade nos cinco rótulos | 71,8% |
| α de Krippendorff, cinco rótulos | 0,76 |
| α, depende do schema ou não | 0,90 |
| Kappa entre pares, cinco rótulos | 0,72 a 0,79 |
| Sem maioria nos cinco rótulos | 14 arquivos |

Concordância alta entre modelos não prova acerto: eles podem errar do mesmo jeito.

## Validação humana

1. Abrir `data/labels/planilha_humana.csv` (20 commits, 39 arquivos).
2. Ler `docs/codebook.md`. Para cada linha, abrir o link do diff e preencher `rotulo` com `schema`, `feature`, `mista`, `nao_relacionada` ou `incerta`, e uma `justificativa` curta.
3. **Antes de terminar, não abrir** `results/labels.json`, `data/labels/raw/` nem `data/labels/selection.json`.
4. Salvar como CSV, mantendo o ponto e vírgula, e rodar `python scripts/aggregate_labels.py`.

O resultado sai separado: 10 commits sorteados, que estimam a concordância geral, e 10 em que os modelos mais divergiram, que mostram onde o codebook é ambíguo.
