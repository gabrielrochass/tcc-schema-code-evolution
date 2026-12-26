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
