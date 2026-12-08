# O formato da consulta ao publicado

A consulta (`tools/dependencias/consulta.py`, ADR-0102) grava um arquivo JSON por dia em `data/dependencias/AAAA-MM-DD.json`, fora do git. O robô `dependencias` o lê com `--publicado`. O `publicado.json` desta pasta é um pedaço de uma consulta de verdade, de 7/dez/2026, para os testes.

## O arquivo

```json
{
 "formato": 1,
 "consultado_em": "2026-12-07T23:04:44-03:00",
 "componentes": { "<ecossistema>:<nome>": { ... } },
 "avisos": { "<pypi|npm>:<nome>@<versão travada>": [ { ... } ] },
 "erro_osv": "só quando a OSV não respondeu"
}
```

- **`formato`:** 1. Um formato novo muda o número.
- **`consultado_em`:** a data e a hora da consulta, com o fuso. **É o "hoje" do robô:** a idade de cada versão e a regra dos 7 dias saem dela, e nunca do relógio. O mesmo arquivo dá a mesma tabela.

## Os componentes

A chave é o `ecossistema` e o `nome` do registro (`tools/dependencias/registro.yaml`), como `pypi:fastapi`, `npm:typescript`, `binario:codex`, `runtime:node` ou `action:actions/checkout`. Só entram os componentes do registro que dizem de onde ler (`consulta`); os outros (o `agy`, a imagem Debian, os modelos) não aparecem.

| Campo | O quê |
|---|---|
| `publicado` | a versão que o registro chama de última: o `latest` do PyPI e do npm, a release mais nova do GitHub, a última do ciclo no `endoflife.date` |
| `versoes` | até 40 versões estáveis, cada uma com a `versao` e a `data` (`AAAA-MM-DD`), **da mais nova para a mais velha pela data**. Uma série velha pode aparecer no meio (o `pydantic` 1.10.27, de 29/out, entre as 2.14): compare pelo número da versão, e não pela posição |
| `canal` | só com um canal do fornecedor: `{"stable": "2.1.332"}` no Claude Code. A versão do canal é a que vale para a troca (ADR-0094, decisão 18) |
| `fim_do_suporte` | só no Node e no Python: a data do fim do ciclo que seguimos |
| `ciclos_novos` | só no Node e no Python: os ciclos depois do nosso, com a `ultima` versão e a `data` |
| `erro` | quando a consulta não teve resposta; aí não há os outros campos. O robô mostra o componente com "sem resposta" |

## Os avisos

A chave é o pacote travado, com a versão do `uv.lock` ou do `pnpm-lock.yaml`: `pypi:jinja2@3.1.6` ou `npm:cross-spawn@7.0.6`. Entram as dependências diretas e as indiretas; só aparecem as que têm aviso.

| Campo | O quê |
|---|---|
| `id` | o id na OSV, quase sempre um `GHSA-…` |
| `apelidos` | os outros nomes, como o `CVE-…` |
| `severidade` | `LOW`, `MODERATE`, `HIGH`, `CRITICAL` ou `null` |
| `publicado` | a data do aviso |
| `corrigido_em` | as versões que corrigem, uma por série |
| `resumo` | uma linha, em inglês, como veio |

Quem puxa uma dependência indireta não está aqui: sai das travas (`dependencies` de cada pacote no `uv.lock`; `snapshots` no segundo documento do `pnpm-lock.yaml`).

## A classe

A classe (A a D) de cada componente está no registro. Uma dependência indireta herda a classe de quem a puxa. Os avisos aceitos, com o motivo, estão na lista `triagem` do registro.
