# ADR-0116 — Duas provas saem da v0.5, a instalação por um agente abre na v0.6, e o mundo padrão é o mais novo

**Status:** aceita · **Data:** 2026-12-26 · **Marco:** M39
**Emendada por:** ADR-0119 (a data da tag)
**Emenda:** ADR-0102 (a decisão 10), ADR-0103 (a prova do sono) e ADR-0109 (a decisão 9)

## Contexto

O levantamento do [aceite da v0.5](../aceite-v0.5.md) deixou duas provas que dependiam de coisas que não temos agora: uma máquina limpa, de outra pessoa (o M31), e o Mac com a tampa fechada no meio de uma sessão (o M32). Também achou o mundo padrão do código parado no 05, com o escritório vivo no 06 desde 22/dez.

## Decisão

1. **A prova da instalação sai da v0.5 e vai para a v0.6.** O critério do M31 fecha com o que já está provado: o registro das dependências, os avisos triados, o README em níveis e o `make conferir`. As notas dizem que a instalação numa máquina limpa não foi provada; no Linux, o CI instala o nível 1 do zero a cada push.
2. **O primeiro instalador é um agente.** A pessoa cola um prompt curto no Claude Code (ou em outro agente) dela, que lê o README no GitHub e instala, parando nas aprovações e nas chaves. Isso já era o desenho da ADR-0101 (decisão 4) e da ADR-0102; a v0.6 escreve o prompt e o prova. As telas do instalador, já desenhadas (`docs/design/briefing-setup.md`), ficam para uma versão ainda sem data.
3. **A prova do sono no meio de uma sessão sai da v0.5,** sem data. É um caso raro, e, se travar um pedido, nós o destravamos à mão. Numa máquina que não dorme, como um servidor na nuvem, ele não existe. O que já funciona fica: o Mac dormiu 34 vezes entre 14 e 26/dez, e o escritório voltou em todas, sem nenhuma sessão aberta no momento.
4. **A tag não espera mais por 22/jan.** Sem a instalação, a versão fecha quando o exame, a semana útil e as provas que sobraram estiverem prontos.
5. **O mundo padrão é o `office-campsverso-<n>` de maior número,** achado na pasta `config/worlds` (`newest_office`), e não mais escrito em cada programa. Vale para a primeira subida do supervisor, a central do telefone, o publicador e o `make revisar`. O demo e o de teste não têm número e ficam de fora.
6. **O escritório que já vive não troca sozinho.** Um arquivo de mundo novo no repositório não muda nada nele: o supervisor segue no mundo do `estado.json`, e a troca continua pedida (`MUNDO_VIVO=... TROCAR_MUNDO=1`), porque um mundo novo pede antes a memória de quem vem do outro (`make mundo-novo`). O `make conferir` confere o mundo que o escritório vivo roda e, se ele nunca subiu, o mais novo.

## Consequências

- O M31 fecha. Do M32 falta só a semana útil sem reinício, de 4 a 8/jan.
- Criar o mundo 07 não pede mais trocar o número em quatro programas.
- Quem instala numa outra máquina e sobe o escritório vivo cai no nosso mundo mais novo, que aponta para o nosso App e o nosso repositório. O mundo próprio de outra pessoa continua por fazer e entra na conversa da instalação, na v0.6.
