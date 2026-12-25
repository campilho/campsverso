# ADR-0115 — A ficha que se lê: os ajustes do exame, os limites de tamanho e a edição na v0.6

**Status:** aceita · **Data:** 2026-12-25 · **Marco:** M39
**Emenda:** ADR-0114 (a decisão 6: a tela 6 começa antes do exame, num ramo separado)
**Complementa:** ADR-0105 (a ficha) e ADR-0060 (a memória); a página do exame é o `docs/planos/m39-requisito-dos-ajustes-da-ficha.md`

## Contexto

O usuário leu as fichas dos quatro devs no escritório vivo. As abas "As instruções" e "As memórias" são compridas demais e não se editam. Ele perguntou se aqueles textos vão em toda chamada, se são MD, o que acontece com eles na virada do dia, e sugeriu limites com aviso, edição com histórico, seções como hobby e gostos, um capítulo de segurança e trazer a tela 6 para a v0.5.

O que os fatos do mundo 06 mostraram em 25/dez:

- **A aba soma cinco conversas diferentes.** Na Lívia são uns 21.800 caracteres, e ela programa com 7.550 (as partes `maos` e `fos`). As partes `sessao`, `maos` e `conversa` começam com o mesmo texto, de uns 4.000 caracteres. A `sessao` nem é usada com as mãos de hoje.
- **O texto nosso pesa pouco no custo.** Com a memória, é uns 3% de cada chamada da oficina, que tem em média 95 mil tokens (uma estimativa, por caractere).
- **A consolidação é na chegada do dev,** e não à meia-noite: até três dias ainda não revistos viram um resumo, um plano e até 12 lições. As instruções não mudam nunca.

## Decisão

1. **O exame ajusta só a leitura,** em `apps/ui`: o MD renderizado, as instruções por conversa, com o texto repetido uma vez só, as memórias com as lições no alto e o medidor de tamanho.
2. **O limite avisa e não corta.** São 12.000 caracteres para programar e 4.000 para as lições, com o aviso a partir de 80%. No exame, os números ficam num arquivo da tela; mudar o limite pela tela fica para a v0.6.
3. **Editar fica para a v0.6:** o cartão de cada dev e as lições, só pelo proprietário, com histórico e desfazer. O texto comum aos devs continua no repositório, porque leva as regras de segurança.
4. **Hobby, gostos e características vêm com a edição,** e entram na conversa e na reunião, nunca na sessão de programar.
5. **A segurança dos agentes é um capítulo da v0.6,** antes de outra pessoa poder editar.
6. **A tela 6 começa já, no ramo `tela-6`,** e só entra no `main` depois do exame.
7. **Dois textos velhos saem antes do exame:** o cartão da Lívia citava o Kenji, e o texto do escritório dizia que a bancada tem três apoios. Os dois ficam sem o nome e sem o número, para valer em qualquer mundo.

## Alternativas

- **Editar já na v0.5.** Pede contrato, gateway, permissão, histórico e uma escrita de fora na memória do dev. Não cabe em cinco pedidos de tela.
- **Cortar o texto que passa do limite.** Uma instrução cortada no meio é pior que uma comprida.
- **Aceitar HTML no texto.** Abre a porta para um script na janela. O MD vira elementos da página, montados um a um, e o que não é MD conhecido aparece como texto.
- **A tela 6 no `main` antes do exame.** Trocaria a tela debaixo do projeto que está sendo medido.

## Consequências

- O MD bonito não protege contra uma instrução maliciosa: ela age no modelo, e não na tela. Esse risco já existe, porque o dev escreve lições a partir do que lê. O que o segura hoje é a oficina sem rede, a constituição, o revisor e o humano no `main`.
- O ramo `tela-6` mexe em `retro.css` e em `frame.ts`. Se o exame também mexer, a junção é nossa.
- **A correção dos dois textos espera no ramo `textos-velhos`.** Ela pede duas fitas: a da manhã do escritório, já gravada de novo (US$ 0,054), e a da prova da abertura (uns US$ 0,45), que espera o ok do usuário. Só entra no `main` com as duas.
- O cartão do gerente também cita o Kenji. Ele está em outras fitas, pagas à parte, e ficou como está.
