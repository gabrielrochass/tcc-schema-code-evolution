# Notas para a reunião

## 1. Extração: a suspeita estava certa

`git log --follow` ligava 3.506 de 11.596 migrations comparáveis (30,2%) ao commit errado. Foi corrigido.

| | BookWyrm | Healthchecks |
|---|---|---|
| Migrations analisadas | 265 | 186 |
| Ligações que mudaram | 109 | 86 |
| Co-evolution ratio, antes → depois (somadas todas as correções) | 90,0% → 80,3% | 91,4% → 90,8% |

**Exemplo do BookWyrm.** `0012_attachment` foi criada em 23/11/2020 (`88e470571`, "Use attachment database table"). O `--follow` a ligava a `870d0b969`, de 20/02/2020 ("Tagging"), que criou `fedireads/migrations/0004_tag.py`. São migrations diferentes com texto parecido.

**Exemplo do Healthchecks.** 34 migrations estavam ligadas ao mesmo commit, `7db418526734`. A `0085_ping_object_size` estava em `5ecd625c0b41`, e não em `05bb8013`.

**Correção.** Uma leitura do histórico por repositório, seguindo apenas renomeações com conteúdo idêntico. Casos duvidosos são marcados e excluídos. Conferência: 30 ligações sorteadas, 30 corretas.

**A conclusão geral se mantém,** como previsto: 88,6% dos commits com migration alteram outro arquivo (antes, 82,7%).

## 2. A forma de contar muda o resultado

| | % dos commits | % da soma de arquivos |
|---|---|---|
| model | **79,2%** | 9,8% |
| test | 40,2% | **13,1%** |
| view | 33,1% | 5,4% |
| template | 30,8% | 10,7% |

Contando em quantos commits a camada aparece, models fica na frente. Na soma de arquivos, testes passam models por causa de commits muito grandes.

## 3. O que muda além de models, e por quê

- **Contra commits sem migration, do mesmo projeto e tamanho:** admin, form, test e serializer aparecem mais. Para view, template e url não há evidência consistente de diferença.
- **Amostra de 100 commits, rotulada por quatro LLMs:** cerca de 59% dos arquivos de view, teste e template dependem do schema (IC 95%: 50–68). **Preliminar: falta a validação manual de 20 commits.**

## 4. Healthchecks `05bb8013`, arquivo por arquivo

"Add support for storing ping bodies in S3-compatible object storage". A migration adiciona `Ping.object_size`. O objetivo do commit é guardar o corpo dos pings no S3; a coluna é consequência disso.

| Arquivo | Por que mudou | Leitura |
|---|---|---|
| `hc/api/migrations/0085_ping_object_size.py` | Cria a coluna | Schema |
| `hc/api/models.py` | Declara o campo e o usa em `has_body` e `get_body`; também envia e apaga objetos no S3 | Mista |
| `hc/api/admin.py` | Mostra `object_size` na lista | Schema |
| `templates/front/log.html` | Exibe `object_size` | Schema |
| `hc/front/tests/test_log.py` | Testa a exibição do tamanho | Schema |
| `hc/front/tests/test_ping_details.py` | Cria pings com `object_size` e testa a leitura do S3 | Schema |
| `hc/api/tests/test_notify_email.py` | Idem, no e-mail | Schema |
| `hc/api/tests/test_check_model.py` | Testa a remoção no S3; cria um ping com `object_size`, mas verifica só a chamada ao S3 | Discutível |
| `hc/api/tests/test_ping.py` | Testa o envio ao S3 e verifica `object_size`; também desliga o S3 nos demais testes | Mista |
| `hc/api/tests/test_smtpd.py` | Só desliga o S3 na configuração | Mesma funcionalidade |
| `hc/api/views.py` | Corta o corpo antes de chamar `ping()` | Mesma funcionalidade |
| `hc/lib/s3.py` | Cliente do S3 | Mesma funcionalidade |
| `CHANGELOG.md` | Registra a novidade | Mesma funcionalidade |

O caso mostra por que "mudou junto" não basta: a view está no commit, mas não depende da coluna. É uma leitura inicial, feita com apoio de IA, para discutir na reunião.

## 5. RQ3

Não há evidência de que o grau geral difira entre apps e bibliotecas. As diferenças são de tipo de arquivo, principalmente views e URLs. Está como seção curta, fácil de tirar.

## Para decidir

1. O critério do codebook está bom? O caso `test_check_model.py` ajuda a testar.
2. Os 20 commits manuais bastam, ou ampliamos para cerca de 50?
3. As LLMs podem entrar como avaliadoras extras?
4. A RQ3 fica?
5. Datas de entrega e defesa.
