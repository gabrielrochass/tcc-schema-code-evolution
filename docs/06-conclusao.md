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
