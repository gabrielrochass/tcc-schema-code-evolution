# Codebook: por que este arquivo mudou junto com a migration?

Versão 1 (26/12/2026). O mesmo texto é usado pelas LLMs e pela pessoa que rotula.

<!-- INICIO -->
## Tarefa

Cada item é um arquivo de view, teste ou template alterado no mesmo commit que criou uma migration Django. Decida se a mudança **naquele arquivo** aconteceu por causa da mudança de schema.

**Mudança de schema** é o que as operações da migration fazem (criar, remover, renomear ou alterar modelos, campos, índices e restrições) e a alteração equivalente em models. Um método novo no modelo, uma integração externa ou uma regra de negócio não são mudança de schema, mesmo quando estão em `models.py`.

## Pergunta-teste

> Se a mudança de schema fosse retirada do commit, e todo o resto fosse mantido, esta alteração ainda faria sentido e funcionaria?

## Rótulos

| Rótulo | Quando usar |
|---|---|
| `schema` | Não. Toda a alteração relevante do arquivo usa, exibe, valida ou testa o que o schema criou, removeu ou alterou. |
| `feature` | Sim. A alteração pertence à mesma funcionalidade ou correção do commit, mas não depende do que mudou no schema. |
| `mista` | O arquivo tem pelo menos um trecho que depende do schema e outro trecho relevante que não depende. |
| `nao_relacionada` | A alteração não tem ligação com o schema nem com a funcionalidade principal (formatação, refatoração à parte, outra tarefa). |
| `incerta` | O diff mostrado não permite decidir. Não chute. |

## Regras

1. Avalie o arquivo indicado, não o commit inteiro.
2. Uso indireto conta como `schema`: um teste que chama uma função cujo resultado só existe por causa do campo novo depende do schema.
3. O nome do campo não precisa aparecer no diff, e aparecer também não basta. Verifique se a alteração depende dele.
4. Ajustes triviais (imports, espaços) seguem o rótulo do trecho que os exigiu e não tornam o arquivo `mista`.
5. Se a migration só altera dados ou metadados (`RunPython`, `verbose_name`, `help_text`), a mudança de schema é apenas isso. O arquivo só é `schema` se depender desse efeito.
6. Justifique em uma ou duas frases, citando o trecho decisivo.
<!-- FIM -->

## Exemplo (fora da amostra)

Healthchecks, commit `05bb8013`: a migration adiciona `Ping.object_size`, e o commit passa a guardar o corpo dos pings no S3.

| Arquivo | Rótulo | Motivo |
|---|---|---|
| `templates/front/log.html` | `schema` | Exibe `event.object_size` e ajusta a condição que antes usava `has_body`, para não buscar no S3 |
| `hc/front/tests/test_log.py` | `schema` | Cria um ping com `object_size` e verifica o texto exibido |
| `hc/api/views.py` | `feature` | Só passa a cortar o corpo antes de chamar `ping()`; funciona sem o campo |
| `hc/api/tests/test_smtpd.py` | `feature` | Só sobrescreve a configuração `S3_BUCKET` |

Este exemplo não é mostrado às LLMs.
