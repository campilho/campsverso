/** O escritório no navegador (ADR-0078): o humano entra como o gerente, escreve um pedido no
 * quadro, fala com o dev (que para e responde), vê o patch da entrega (ADR-0080), a aceita e toma
 * um café na copa; e o robô da bancada trabalha antes da entrega. */
import { expect, test } from "@playwright/test";

import { SHOTS, startClock, tile } from "./tela.ts";

test("o gerente entra, escreve um pedido, fala com o dev, vê o patch e aceita a entrega", async ({ page }, testInfo) => {
  // O tamanho saiu da tela (ADR-0093, decisão 11): o pedido é "M", e o dev-script trabalha 60
  // minutos do mundo, uns 50 s a 72×. Mais os até 120 s do testador.
  test.setTimeout(300_000);
  await page.goto("/?assumir=1");
  await startClock(page);
  const hud = page.locator(".hud");
  await expect(hud).toContainText("human/camps-browser", { timeout: 45_000 }); // o gerente é do humano
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  await expect(page.locator(".retro-board")).toContainText("Quadro dos pedidos");

  // A moldura retrô (docs/design/briefing-tela.md): a luz com o rótulo, o gerente seu nos chips, o
  // comando de soltar e o Sobre, que abre e fecha.
  await expect(page.locator("body")).toHaveClass(/retro/);
  await expect(page.getByRole("img", { name: "online" })).toBeVisible();
  await expect(page.locator(".retro-card.manager")).toContainText("você"); // o gerente é o Camps (ADR-0092)
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled();
  await page.getByRole("button", { name: "Sobre o Campsverso" }).click();
  const about = page.getByRole("dialog", { name: "Sobre o Campsverso" });
  await expect(about).toContainText("v0.4");
  await about.getByRole("button", { name: "Fechar" }).click();
  await expect(about).toBeHidden();

  // A seta segurada anda no passo de tela, e soltar não faz o gerente voltar (ADR-0079): a 72×, o
  // teclado troca o destino a cada 200 ms, e o passo começado termina antes de o avatar virar.
  const drawn = (id: string): Promise<{ x: number; y: number } | undefined> =>
    page.evaluate((who) => {
      type Hook = { drawn(id: string): { x: number; y: number } | undefined };
      return (window as unknown as { campsverso: Hook }).campsverso.drawn(who);
    }, id);
  // O rastro do desenho (os caminhos que a tela começou): numa falha, a mensagem diz por que voltou.
  const trace = (id: string): Promise<unknown> =>
    page.evaluate((who) => (window as unknown as { campsverso: { motionTrace(id: string): unknown } }).campsverso.motionTrace(who), id);
  // O gerente é o telefonista (o M29): com um dev na sala, ele já está lá dentro, na cadeira da
  // reunião (20, 4), e o humano o assume ali; sem dev, entra pela porta (13, 15). A seta vai para o
  // lado com espaço: da porta para cima; da cadeira para baixo, pela porta da sala de reunião.
  let start: { x: number; y: number } | undefined;
  await expect
    .poll(
      async () => {
        const before = await drawn("gerente");
        await page.waitForTimeout(400);
        start = await drawn("gerente");
        return before !== undefined && start !== undefined && before.x === start.x && before.y === start.y;
      },
      { timeout: 20_000 },
    )
    .toBe(true);
  const from = start ?? { x: 13, y: 15 };
  // Na segunda tentativa do CI, o mundo é o mesmo da primeira, e o gerente está onde ela o deixou:
  // basta que esteja parado (22/dez: a primeira falhou no tempo do clique, e a segunda, aqui).
  if (testInfo.retry === 0) {
    expect([JSON.stringify({ x: 13, y: 15 }), JSON.stringify({ x: 20, y: 4 })]).toContain(JSON.stringify(from));
  }
  const down = from.y < 10;
  const arrow = down ? "ArrowDown" : "ArrowUp";
  const sign = down ? 1 : -1; // o sentido em que o y anda
  const ys: number[] = [];
  await page.keyboard.down(arrow);
  for (let i = 0; i < 30; i++) {
    if (i === 10) {
      await page.keyboard.up(arrow);
    }
    await page.waitForTimeout(100);
    ys.push((await drawn("gerente"))?.y ?? Number.NaN);
  }
  expect(ys.every((y, i) => i === 0 || sign * (y - (ys[i - 1] ?? y)) >= -0.01), JSON.stringify({ ys, trace: await trace("gerente") })).toBe(true); // nunca volta
  expect(sign * ((ys.at(-1) ?? from.y) - from.y)).toBeGreaterThanOrEqual(3); // um segundo a 4 tiles por segundo

  // A prancheta (docs/design/briefing-tela.md, §3.6): o "Escrever pedido" a abre com o foco no
  // título; escrever não anda com o gerente; o Esc fecha e guarda o rascunho.
  const board = page.locator(".retro-board");
  const write = page.getByRole("button", { name: "Escrever pedido" });
  await write.click();
  const clipboard = page.getByRole("dialog", { name: "Novo pedido" });
  await expect(clipboard).toBeVisible();
  const title = clipboard.getByRole("textbox", { name: "Título" });
  await expect(title).toBeFocused();
  const standing = await drawn("gerente");
  await title.pressSequentially("Ferramenta de busca");
  await page.waitForTimeout(300);
  expect(await drawn("gerente")).toEqual(standing); // as letras não andam com ele
  await page.keyboard.press("Escape");
  await expect(clipboard).toBeHidden();
  await write.click();
  await expect(title).toHaveValue("Ferramenta de busca"); // o rascunho ficou
  // O contador de letras não herda o estilo da barra: o nome do campo fica numa linha só.
  const tops = await clipboard.locator(".retro-field-top").evaluateAll((all) => all.map((top) => top.getBoundingClientRect().height));
  expect(tops.length).toBeGreaterThan(0);
  for (const height of tops) expect(height).toBeLessThan(40);
  await clipboard.getByRole("textbox", { name: "O que fazer" }).fill("Achar um arquivo do repositório pelo nome.");
  // Para quem (ADR-0093, decisão 8): o Tiago; o tamanho saiu da tela (decisão 11). O "Para todos"
  // trava o "para quem".
  const assignee = clipboard.getByRole("combobox", { name: "Para quem" });
  await clipboard.getByRole("checkbox", { name: "Para todos" }).check();
  await expect(assignee).toBeDisabled();
  await expect(clipboard).toContainText("para todos os devs");
  await clipboard.getByRole("checkbox", { name: "Para todos" }).uncheck();
  await assignee.selectOption({ label: "Tiago" });
  await expect(clipboard).toContainText("para Tiago");
  await expect(clipboard.getByRole("radio")).toHaveCount(0);
  // Quem programa e o modelo (ADR-0089): o dev-script não usa, mas a ficha guarda. O modelo segue
  // quem programa (ADR-0093, decisão 18): sem harness, só o padrão do dev; no Codex, o Astra.
  const hands = clipboard.getByRole("combobox", { name: "Quem programa" });
  const model = clipboard.getByRole("combobox", { name: "Modelo" });
  await expect(model).toBeDisabled();
  await hands.selectOption({ label: "Codex" });
  await expect(model.locator("option")).toHaveText(["o padrão do Codex", "GPT-6.2 Astra"]);
  await hands.selectOption({ label: "Claude Code" });
  await model.selectOption({ label: "Opus 5.5" });
  await page.screenshot({ path: `${SHOTS}/escritorio-prancheta.png` });
  await clipboard.getByRole("button", { name: "Pôr no quadro" }).click();
  await expect(clipboard).toBeHidden();
  // Enquanto o gerente vai ao quadro, a ficha fantasma fica na ripa "A fazer"; depois, a de verdade.
  await expect(board.locator(".board-card.fantasma")).toContainText("Ferramenta de busca");
  // A ficha é um botão só, com o número, o título e para quem no nome (ADR-0092, ADR-0093),
  // e a faixa na cor do Tiago.
  const square = board.getByRole("button", { name: /^Pedido 1: Ferramenta de busca, para Tiago/ });
  await expect(square).toBeVisible({ timeout: 60_000 });
  await expect(square.locator("..")).toHaveCSS("border-top-color", "rgb(79, 138, 60)");
  await expect(board.locator(".board-card.fantasma")).toHaveCount(0);

  // O dev trabalha sentado: com o pedido em "Fazendo", o desenho dele chega na cadeira da mesa.
  await expect(board.getByRole("heading", { name: "Fazendo, 1 pedido" })).toBeVisible({ timeout: 60_000 });
  // O canhoto diz há quanto tempo, pela hora que o kernel guarda no pedido (a tela 6).
  await expect(square.locator(".board-stub")).toHaveText(/^começou (agora|há \d+ min)$/);
  const dev = (): Promise<{ x: number; y: number } | undefined> =>
    page.evaluate(() => {
      type Hook = { drawn(id: string): { x: number; y: number } | undefined };
      return (window as unknown as { campsverso: Hook }).campsverso.drawn("tiago");
    });
  await expect.poll(dev, { timeout: 20_000 }).toEqual({ x: 6, y: 5 }); // o cubículo de cima (ADR-0107)

  // A fala que interrompe (ADR-0080): o dev para o bloco de trabalho e responde ao gerente.
  const said = (): Promise<string[]> =>
    page.evaluate(() => (window as unknown as { campsverso: { said(id: string): string[] } }).campsverso.said("tiago"));
  // A conversa (docs/design/briefing-tela-6.md, §4): a tecla C abre o painel sobre o quadro, que sai
  // da ordem do Tab; o @ abre as sugestões de quem está na sala, o Enter escolhe, e a fala vai com a
  // menção; a resposta do dev aparece no registro.
  let heardBefore = (await said()).length;
  const talk = page.locator(".retro-talk");
  const corner = page.locator(".retro-bar .talk-square");
  await expect(talk).toBeHidden();
  await page.keyboard.press("c");
  await expect(talk).toBeVisible();
  await expect(corner).toHaveAttribute("aria-expanded", "true");
  const isInert = (selector: string): Promise<boolean> => page.locator(selector).evaluate((node) => (node as HTMLElement).inert);
  expect(await isInert(".retro-right")).toBe(true);
  const speech = talk.getByRole("textbox", { name: "Falar" });
  await speech.pressSequentially("@Ti");
  await expect(talk.getByRole("option", { name: /@Tiago/ })).toBeVisible();
  await speech.press("Enter");
  await expect(speech).toHaveValue("@Tiago ");
  await speech.pressSequentially("como vai a busca?");
  await speech.press("Enter");
  await expect(speech).toHaveValue("");
  const log = talk.locator(".retro-talk-log");
  await expect(log.locator(".retro-say.mine")).toContainText("@Tiago como vai a busca?");
  await expect.poll(async () => (await said()).slice(heardBefore), { timeout: 20_000 }).toContain("Anotado.");
  await expect(log).toContainText("Anotado.");
  await expect(log).toContainText("Tiago pegou o pedido 1"); // a linha do quadro
  await page.screenshot({ path: `${SHOTS}/escritorio-conversa.png` });
  // O C não vale com o foco no campo: ele escreve. O Esc fecha, e o quadro volta.
  await speech.press("c");
  await expect(speech).toHaveValue("c");
  await speech.fill("");
  await speech.press("Escape");
  await expect(talk).toBeHidden();
  expect(await isInert(".retro-right")).toBe(false);

  // A caixa do Falar, sobre a cabeça do gerente: a tecla F a abre, com o foco no texto; ela diz para
  // quem vai, o Esc a fecha com o texto guardado, e o Enter manda.
  const box = page.getByRole("dialog", { name: "Falar com quem está na sala" });
  await page.keyboard.press("f");
  const words = box.getByRole("textbox", { name: "Falar" });
  await expect(words).toBeFocused();
  await expect(words).toHaveValue(""); // o F abriu, e não escreveu
  await words.pressSequentially("@Ti");
  await words.press("Enter");
  await words.pressSequentially("para sexta?");
  await expect(box).toContainText("para o Tiago");
  await expect(box).toContainText("18/280");
  await page.screenshot({ path: `${SHOTS}/escritorio-falar.png` });
  await words.press("Escape");
  await expect(box).toBeHidden();
  await expect(talk).toBeHidden(); // o Esc fechou só a caixa
  await page.getByRole("button", { name: /^Falar/ }).click();
  await expect(words).toHaveValue("@Tiago para sexta?");
  heardBefore = (await said()).length;
  await words.press("Enter");
  await expect(box).toBeHidden();
  await expect(page.locator(".retro-talk-log .retro-say.mine").last()).toContainText("@Tiago para sexta?");
  await expect.poll(async () => (await said()).slice(heardBefore), { timeout: 20_000 }).toContain("Anotado.");
  // A resposta que ninguém leu acende o número da fala; ler a conversa o apaga.
  await expect(corner).toHaveAccessibleName(/^Conversa: .*falas? novas?$/);
  await corner.click();
  await expect(talk.locator(".retro-talk-new")).toHaveText("novas");
  await expect(corner).toHaveAccessibleName("Fechar a conversa: nada novo");
  await talk.getByRole("button", { name: "Fechar a conversa" }).click();
  await expect(corner).toBeFocused();

  // O robô na bancada (o plano do M24, §4): antes de entregar, o dev-script chama o testador com os
  // testes da própria bancada (a `reserva` do registro), e a tela o mostra trabalhando e depois o
  // resultado. A 72×, os 15 minutos de trabalho do dev passam em uns 13 segundos.
  const look = (id: string): Promise<string | undefined> =>
    page.evaluate((who) => (window as unknown as { campsverso: { look(id: string): string | undefined } }).campsverso.look(who), id);
  await expect.poll(() => look("robo-testador"), { intervals: [100], timeout: 90_000 }).toBe("trabalhando");
  // O testador tem 120 s (TEST_SECONDS da oficina): 30 s não bastavam numa máquina lenta (o CI de
  // 29/nov, e um Mac com o antivírus ocupado), e o teste falhava sem defeito nenhum.
  await expect.poll(() => look("robo-testador"), { timeout: 120_000 }).toBe("passou");
  await page.screenshot({ path: `${SHOTS}/escritorio-bancada.png` });
  await expect(board.getByRole("heading", { name: "Entregue, 1 pedido" })).toBeVisible({ timeout: 90_000 });
  await page.screenshot({ path: `${SHOTS}/escritorio.png` });

  // A tela do dev (ADR-0089), o terminal de fósforo verde (ADR-0092): o monitorzinho do chip do
  // Tiago abre a tela dele, com a entrada, os passos como comandos e o fim; a conversa conta o
  // começo. Sem modelo, as mãos são a rotina.
  await page.getByRole("button", { name: "Ver a tela do Tiago" }).click();
  const devScreen = page.getByRole("dialog", { name: "Tela do Tiago" });
  await expect(devScreen).toBeVisible();
  await expect(devScreen).toContainText("Pedido #1 · Ferramenta de busca");
  await expect(devScreen).toContainText("Mãos: rotina");
  await expect(devScreen).toContainText("o pedido #1 foi entregue");
  await expect(devScreen.locator(".retro-term-entry")).not.toHaveCount(0);
  await expect(devScreen.locator(".retro-term-bar")).toContainText("TERMINOU");
  await page.screenshot({ path: `${SHOTS}/escritorio-tela-do-dev.png` });
  await devScreen.getByRole("button", { name: "Fechar" }).click();
  await expect(devScreen).toBeHidden();
  await expect(log).toContainText("Tiago começou a programar o pedido 1: rotina");

  // A ficha aberta, na prancheta em leitura, e o "ver o patch" (ADR-0080): sem modelo, a sessão fixa
  // do dev-script na oficina registra o pedido num arquivo, e o patch vai ao depósito de entregas.
  await board.getByRole("button", { name: /^Pedido 1: Ferramenta de busca/ }).click();
  const card = page.getByRole("dialog", { name: "Pedido #1" });
  await expect(card.locator(".retro-stamp")).toHaveText("ENTREGUE"); // o carimbo do estado
  await expect(card).toContainText("com Tiago");
  await expect(card).toContainText("Achar um arquivo do repositório pelo nome.");
  await expect(card).toContainText("Claude Code · Opus 5.5");
  await card.getByRole("button", { name: "Ver o patch" }).click();
  const patch = page.locator("dialog.delivery");
  await expect(patch).toContainText("docs/oficina/pedido-001.md", { timeout: 10_000 });
  await expect(patch.locator(".delivery-counts")).toContainText("1 arquivo(s)");
  await expect(patch.locator(".diff-add").filter({ hasText: "# Pedido 1: Ferramenta de busca" })).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/escritorio-patch.png` });
  await patch.getByRole("button", { name: "fechar" }).click();
  await expect(patch).toBeHidden();
  await card.getByRole("button", { name: "Aceitar" }).click();
  await expect(card).toBeHidden();
  await expect(board.getByRole("heading", { name: "Aceito, 1 pedido" })).toBeVisible({ timeout: 30_000 });
  await expect(board.locator(".board-accepted").getByRole("button", { name: /^Pedido 1: Ferramenta de busca/ })).toBeVisible(); // uma linha, no pé

  // A 1×, o andar responde como a 72× (ADR-0081): com o tick de 250 ms, o kernel aceita um comando
  // a cada quarto de segundo. Com o tick de 2 s, a seta solta passava até 8 tiles do ponto e
  // voltava, e o clique esperava até 2 s.
  await page.getByRole("button", { name: "1×", exact: true }).click();
  await expect(hud).toContainText(/(^|\D)1×/, { timeout: 10_000 });
  // O gerente aceitou ao lado do quadro, na linha 2: para a direita, a linha é livre até o vaso, na
  // coluna 14 (a planta do FOS 9000, ADR-0107).
  const before = await drawn("gerente");
  expect(before).toBeDefined();
  const right: number[] = [];
  await page.keyboard.down("ArrowRight");
  for (let i = 0; i < 25; i++) {
    if (i === 10) {
      await page.keyboard.up("ArrowRight");
    }
    await page.waitForTimeout(100);
    right.push((await drawn("gerente"))?.x ?? Number.NaN);
  }
  expect(right.every((x, i) => i === 0 || x >= (right[i - 1] ?? x) - 0.01), JSON.stringify({ right, trace: await trace("gerente") })).toBe(true); // nunca volta
  const released = right[9] ?? Number.NaN;
  const end = right.at(-1) ?? Number.NaN;
  expect(end - (before?.x ?? 0)).toBeGreaterThanOrEqual(3); // um segundo a 4 tiles por segundo
  // Soltou: para logo, sem voltar. A 1× ele ainda anda uns 2 tiles (meio segundo): a parada chega
  // ao kernel no tick seguinte, depois da rede. Com o tick de 2 s, passava até 8 tiles e voltava.
  expect(end - released, JSON.stringify(right)).toBeLessThanOrEqual(3.5);

  const here = await drawn("gerente");
  const goal = { x: Math.round(here?.x ?? 0) - 3, y: Math.round(here?.y ?? 0) };
  const at = await page.evaluate(
    ([x, y]) => (window as unknown as { campsverso: { tileCenter(x: number, y: number): { x: number; y: number } } }).campsverso.tileCenter(x, y),
    [goal.x, goal.y] as const,
  );
  const clicked = Date.now();
  await page.mouse.click(at.x, at.y);
  await expect.poll(async () => (await drawn("gerente"))?.x ?? 0, { intervals: [25], timeout: 3_000 }).toBeLessThan(end - 0.05);
  // O clique anda logo: em geral em 100 ms; o limite tem folga para a máquina do CI, que passou de
  // 800 ms uma vez (836 ms, 22/dez) por causa das leituras da posição a cada 25 ms. O tick de 2 s
  // antigo passava disso de longe.
  expect(Date.now() - clicked).toBeLessThan(1_500);
  await expect.poll(() => drawn("gerente"), { timeout: 5_000 }).toEqual(goal);

  // A luz da sala (ADR-0088): o menu do interruptor, na parede à direita da porta, acende a luz, e
  // a conversa conta quem acendeu. De dia a sala não muda; à noite, o interruptor manda.
  const lightSwitch = await tile(page, 14, 13);
  await page.mouse.click(lightSwitch.x, lightSwitch.y, { button: "right" });
  await page.getByRole("menu", { name: "Interruptor" }).getByRole("menuitem", { name: /Acender a luz/ }).click();
  await expect(page.locator(".retro-talk-log")).toContainText("Camps acendeu a luz da sala", { timeout: 30_000 });

  // A pausa do gerente (ADR-0082): o menu da máquina de café, na copa, e o café no HUD dele.
  const machine = await tile(page, 25, 9);
  await page.mouse.click(machine.x, machine.y, { button: "right" });
  const menu = page.getByRole("menu");
  await menu.getByRole("menuitem", { name: /Tomar um café/ }).click();
  await expect(hud).toContainText("fazendo: coffee", { timeout: 30_000 });
  await page.screenshot({ path: `${SHOTS}/escritorio-cafe.png` });

  // As mensagens do sistema (docs/design/briefing-tela.md, §3.9), pelo aviso que o supervisor manda
  // ao gateway: a espera avisa no canto e fecha no ×; a troca trava a tela, sem fechar no Esc; a
  // volta tira o modal e avisa.
  const notify = (data: Record<string, unknown>): Promise<unknown> => page.request.post("/aviso", { data });
  await notify({ kind: "espera", text: "Há uma versão nova: o escritório troca quando o dev terminar a sessão na oficina." });
  const toast = page.locator(".retro-toast");
  await expect(toast).toContainText("Versão nova na fila");
  await expect(page.getByRole("img", { name: "atualizando" })).toBeVisible();
  await toast.getByRole("button", { name: "Fechar o aviso" }).click();
  await expect(toast).toHaveCount(0);
  // O alerta (ADR-0100) é um estado: fica no canto até o supervisor o apagar, na frente da espera.
  const alert = (key: string, text: string | null): Promise<unknown> => page.request.post("/alerta", { data: { key, text } });
  await alert("falta:docker", "O motor do Docker não responde: o computador do dev está fora.");
  await expect(toast).toContainText("O escritório pede atenção");
  await expect(toast).toContainText("o computador do dev está fora");
  await page.screenshot({ path: `${SHOTS}/escritorio-alerta.png` });
  await alert("falta:docker", null);
  await expect(toast).toHaveCount(0);
  await notify({ kind: "troca", text: "O escritório vai trocar agora e volta em instantes.", commit: "a".repeat(40), pull_requests: [7] });
  const swap = page.getByRole("alertdialog", { name: "O Campsverso está se atualizando" });
  await expect(swap).toContainText("para a aaaaaaa, com o PR #7");
  await page.keyboard.press("Escape");
  await expect(swap).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/escritorio-troca.png` });
  await notify({ kind: "volta", text: "A versão aaaaaaa falhou ao subir, e o escritório voltou." });
  await expect(swap).toBeHidden();
  await expect(toast).toContainText("O escritório voltou");

  // A gaveta do operador (§3.8): a troca de visão navega, a gaveta entra cobrindo a coluna da
  // direita, e o "×" é o mesmo que "Jogador".
  await page.getByRole("button", { name: "Operador" }).click();
  await expect(page).toHaveURL(/view=operator/);
  const drawer = page.locator(".retro-drawer.open");
  await expect(drawer).toBeVisible({ timeout: 45_000 });
  await expect(drawer).toContainText("Linha do tempo");
  await expect(drawer).toContainText("sem supervisor");
  await page.waitForTimeout(500); // o fim do deslizar, para o print
  await page.screenshot({ path: `${SHOTS}/escritorio-operador.png` });
  await drawer.getByRole("button", { name: "Fechar o painel do operador" }).click();
  await expect(page).toHaveURL(/view=player/);
});

test("a ficha aberta: a devolução de 1.000 caracteres chega inteira ao quadro e ao dev (ADR-0092)", async ({ page }) => {
  test.setTimeout(300_000); // o pedido "M" do dev-script, uns 50 s a 72× (ADR-0093, decisão 11), e um almoço
  await page.goto("/?assumir=1");
  const board = page.locator(".retro-board");
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  await page.getByRole("button", { name: "72×", exact: true }).click(); // o teste de antes deixou a 1×
  await page.getByRole("button", { name: "Escrever pedido" }).click();
  const clipboard = page.getByRole("dialog", { name: "Novo pedido" });
  await clipboard.getByRole("textbox", { name: "Título" }).fill("Contar os cafés do dia");
  await clipboard.getByRole("textbox", { name: "O que fazer" }).fill("Um contador na copa, que zera à meia-noite.");
  await clipboard.getByRole("combobox", { name: "Para quem" }).selectOption({ label: "Tiago" });
  await clipboard.getByRole("button", { name: "Pôr no quadro" }).click();
  // A tela do dev pelo computador da sala (briefing-tela-3.md, §1): o clique no monitor da mesa do
  // Tiago, o tile de cima da mesa, abre a tela, e não anda. Com o pedido em "Fazendo", um passo novo
  // entra e se digita, e os que já estavam não são redesenhados (§4). O pedido que chega perto do
  // meio-dia espera o almoço do dev: uns 70 minutos do mundo, mais de 60 s a 72× (29/nov).
  await expect(board.getByRole("heading", { name: "Fazendo, 1 pedido" })).toBeVisible({ timeout: 120_000 });
  const monitor = await tile(page, 6, 3);
  await page.mouse.move(monitor.x, monitor.y);
  await expect(page.locator(".retro-screen-hover")).toBeVisible();
  const standing = await page.evaluate(() => (window as unknown as { campsverso: { drawn(id: string): unknown } }).campsverso.drawn("gerente"));
  await page.mouse.click(monitor.x, monitor.y);
  const devScreen = page.getByRole("dialog", { name: "Tela do Tiago" });
  await expect(devScreen).toBeVisible();
  // O Tiago ainda anda até a mesa: até a sessão nova começar, a tela mostra a do pedido 1, e troca
  // sozinha quando ela começa.
  await expect(devScreen).toContainText("Pedido #2 · Contar os cafés do dia", { timeout: 90_000 });
  await devScreen.locator(".retro-term-entry").evaluateAll((nodes) => {
    for (const node of nodes) {
      node.setAttribute("data-velha", "1");
    }
  });
  const old = await devScreen.locator(".retro-term-entry[data-velha]").count();
  await expect(devScreen.locator(".retro-term-entry.entering").first()).toBeAttached({ timeout: 30_000 });
  expect(await devScreen.locator(".retro-term-entry[data-velha]").count()).toBe(old); // os antigos ficam
  // Com a tela aberta, o teclado é dela: o gerente não anda; o Esc fecha.
  await page.keyboard.press("ArrowUp");
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => (window as unknown as { campsverso: { drawn(id: string): unknown } }).campsverso.drawn("gerente"))).toEqual(standing);
  await page.screenshot({ path: `${SHOTS}/escritorio-tela-do-dev-ao-vivo.png` });
  await page.keyboard.press("Escape");
  await expect(devScreen).toBeHidden();
  // O dev-script pega, trabalha e entrega; a ficha entregue abre com o "O que falta" no papel.
  await expect(board.getByRole("heading", { name: "Entregue, 1 pedido" })).toBeVisible({ timeout: 100_000 });
  await board.getByRole("button", { name: /^Pedido 2: Contar os cafés do dia/ }).click();
  const card = page.getByRole("dialog", { name: "Pedido #2" });
  const missing = card.getByRole("textbox", { name: /O que falta/ });
  await expect(card).toContainText("faltam 1.000 de 1.000");
  const long = "Falta zerar o contador à meia-noite do mundo, e não à do computador. ".repeat(20).slice(0, 999) + ".";
  expect(long).toHaveLength(1000);
  await missing.fill(long);
  await expect(card).toContainText("faltam 0 de 1.000"); // o contador, nunca o corte escondido
  // A volta pode trocar quem programa (ADR-0093, decisão 12): sem escolha, o mesmo de antes; no
  // Codex, o modelo é o da língua dele.
  const swap = card.getByRole("combobox", { name: "Quem programa a volta" });
  await expect(swap).toHaveValue("");
  await expect(card.getByRole("combobox", { name: "Modelo" })).toBeDisabled();
  await swap.selectOption({ label: "Codex" });
  await expect(card.getByRole("combobox", { name: "Modelo" }).locator("option")).toHaveText(["o padrão do Codex", "GPT-6.2 Astra"]);
  await swap.selectOption({ label: "o mesmo de antes" });
  await page.screenshot({ path: `${SHOTS}/escritorio-ficha-aberta.png` });
  await card.getByRole("button", { name: "Devolver" }).click();
  await expect(card).toBeHidden();
  // O fato chega inteiro à conversa, e a ficha volta com o "devolvido" e o comentário inteiro.
  await expect(page.locator(".retro-talk-log")).toContainText(`devolveu o pedido 2: ${long}`, { timeout: 30_000 });
  const returned = board.getByRole("button", { name: /^Pedido 2: Contar os cafés do dia, para Tiago, devolvido/ });
  await returned.click(); // em "A fazer" ou já em "Fazendo": as duas estão na mesma cortiça
  await expect(page.getByRole("dialog", { name: "Pedido #2" }).locator(".retro-returned")).toHaveText(`Devolvido: ${long}`);
});

test("arquivar: o pedido a fazer sai do quadro, que fica com as quatro ripas (ADR-0093, 28/nov; 6/dez)", async ({ page }) => {
  test.setTimeout(120_000);
  await page.goto("/?assumir=1");
  const board = page.locator(".retro-board");
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  // O gerente vê TV, ligada pelo clique, a 1×: são dez minutos de relógio, e o pedido não pode esperar
  // por eles (27/dez: a fila da tela ficava presa na TV, e o pedido parecia perdido).
  await page.getByRole("button", { name: "1×", exact: true }).click();
  let sofa = { x: 0, y: 0 };
  await expect
    .poll(async () => {
      const before = sofa;
      sofa = await tile(page, 16, 4);
      return Math.abs(before.x - sofa.x) + Math.abs(before.y - sofa.y);
    })
    .toBeLessThan(1);
  await page.mouse.click(sofa.x, sofa.y, { button: "right" });
  await page.getByRole("menu", { name: "Sofá" }).getByRole("menuitem", { name: /Ver TV/ }).click();
  const doing = (): Promise<string | undefined> =>
    page.evaluate(() => (window as unknown as { campsverso: { doing(id: string): string | undefined } }).campsverso.doing("gerente"));
  await expect.poll(doing, { timeout: 30_000 }).toBe("tv");
  // O Tiago refaz o pedido 2, devolvido no teste de antes: o pedido novo espera em "A fazer".
  await page.getByRole("button", { name: "Escrever pedido" }).click();
  const clipboard = page.getByRole("dialog", { name: "Novo pedido" });
  await clipboard.getByRole("textbox", { name: "Título" }).fill("Um pedido que ninguém vai fazer");
  await clipboard.getByRole("textbox", { name: "O que fazer" }).fill("Escrito para ser arquivado.");
  await clipboard.getByRole("button", { name: "Pôr no quadro" }).click();
  await expect.poll(doing, { timeout: 30_000 }).toBe("write_ticket"); // largou a TV e está no quadro
  await page.getByRole("button", { name: "72×", exact: true }).click();
  await expect(board.getByRole("heading", { name: /^A fazer, [1-9]/ })).toBeVisible({ timeout: 30_000 });
  await board.getByRole("button", { name: /^Pedido 3: Um pedido que ninguém vai fazer/ }).click();
  const card = page.getByRole("dialog", { name: "Pedido #3" });
  await card.getByRole("textbox", { name: /Por que arquivar/ }).fill("Ficou para depois do M28.");
  await page.screenshot({ path: `${SHOTS}/escritorio-arquivar.png` });
  await card.getByRole("button", { name: "Arquivar" }).click();
  await expect(card).toBeHidden();
  await expect(page.locator(".retro-talk-log")).toContainText("arquivou o pedido 3", { timeout: 30_000 });
  await expect(board.getByRole("button", { name: /^Pedido 3: Um pedido que ninguém vai fazer/ })).toHaveCount(0);
  // O arquivado não tem ripa (6/dez), e a ordem é a de quem anda primeiro (a tela 6).
  await expect(board.getByRole("heading", { level: 3 }).locator(".board-strip-name")).toHaveText(["Fazendo", "Entregue", "A fazer", "Aceito"]);
});

test("pausar e soltar: o pedido em andamento fica travado, e o soltar o põe em A fazer (o M32, ADR-0103)", async ({ page }) => {
  test.setTimeout(150_000);
  await page.goto("/?assumir=1");
  const board = page.locator(".retro-board");
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  await page.getByRole("button", { name: "72×", exact: true }).click();
  // O pedido que o dev está fazendo: sem sessão aberta (o dev-script), a pausa o estaciona na hora.
  await expect(board.getByRole("heading", { name: /^Fazendo, [1-9]/ })).toBeVisible({ timeout: 60_000 });
  await board.getByRole("list", { name: /^Fazendo, / }).getByRole("button").first().click();
  const card = page.getByRole("dialog", { name: /^Pedido #\d+$/ });
  const title = (await card.getByRole("heading").first().textContent()) ?? "";
  await card.getByRole("button", { name: "Pausar a sessão" }).click();
  await expect(card).toBeHidden();
  const talk = page.locator(".retro-talk-log");
  await expect(talk).toContainText("pediu a pausa do pedido", { timeout: 30_000 });
  await expect(talk).toContainText("estacionou o pedido", { timeout: 30_000 });
  // O travado fica na ripa "Fazendo", com o carimbo na ficha e o contador em vermelho (13/dez).
  await expect(board.getByRole("heading", { name: /^Fazendo, [1-9]\d* pedidos?, 1 travado$/ })).toBeVisible({ timeout: 30_000 });
  await board.getByRole("button", { name: /, travado$/ }).click();
  const stuck = page.getByRole("dialog", { name: title });
  await expect(stuck).toContainText("Travado: o gerente pausou.");
  await stuck.getByRole("textbox", { name: /O que mudar/ }).fill("Siga pelo teste menor.");
  await page.screenshot({ path: `${SHOTS}/escritorio-travado.png` });
  await stuck.getByRole("button", { name: "Soltar" }).click();
  await expect(stuck).toBeHidden();
  await expect(talk).toContainText("soltou o pedido", { timeout: 30_000 });
  await expect(board.getByRole("button", { name: /, travado$/ })).toHaveCount(0, { timeout: 30_000 });
});

test("sem uso, a tela avisa e solta o gerente, e um toque o segura (o M32, ADR-0103)", async ({ page }) => {
  // A tela bloqueada com a aba aberta: o relógio da página corre, e ninguém mexe nela. O
  // `page.clock` adianta os 10 minutos do escritório (gateway.release.idle_minutes).
  test.setTimeout(180_000);
  await page.clock.install();
  await page.goto("/?assumir=1");
  const release = page.getByRole("button", { name: "Soltar o gerente" });
  await expect(release).toBeEnabled({ timeout: 45_000 });
  const warning = page.getByRole("alertdialog");
  await page.clock.fastForward("09:10");
  await expect(warning).toContainText("o gerente volta para a mente dele");
  await page.screenshot({ path: `${SHOTS}/escritorio-sem-uso.png` });
  await page.mouse.move(200, 200); // mexer na tela segura: o aviso some sem clicar em nada
  await expect(warning).toBeHidden();
  await page.clock.fastForward("02:00");
  await expect(release).toBeEnabled(); // ainda com o humano: a conta recomeçou
  await page.clock.fastForward("07:10"); // 9 min e 10 s depois do toque: o aviso de novo
  await expect(warning).toBeVisible();
  await page.clock.fastForward("01:10");
  await expect(page.getByRole("button", { name: "Assumir o gerente" })).toBeEnabled({ timeout: 30_000 });
  await expect(warning).toBeHidden();
});

test("o monitor maior: a sala na altura toda, o relógio de 7 segmentos e o pedido no quadro (ADR-0092)", async ({ page }) => {
  // As janelas do briefing-tela-6.md, §1, com a escala da sala de cada uma.
  // A sala do demo tem 32 colunas (ADR-0107): o zoom é o mesmo, e a tela mostra as que cabem sem
  // apertar o quadro.
  for (const [width, height, scale, columns] of [
    [1180, 820, 1, 20],
    [1288, 720, 1.03, 20],
    [1456, 816, 1.21, 20],
  ] as const) {
    await page.setViewportSize({ width, height });
    await page.goto("/?view=player");
    const panel = page.getByRole("region", { name: "A barra do escritório" });
    await expect(panel).toBeVisible({ timeout: 45_000 });
    // A sala escala pelo CSS; o canvas do Phaser continua em 1x.
    const canvas = page.locator(".retro-screen canvas").first();
    await expect.poll(async () => Math.round(((await canvas.boundingBox())?.height ?? 0) / 5.12), { timeout: 10_000 }).toBe(Math.round(scale * 100));
    expect(await canvas.evaluate((c: HTMLCanvasElement) => [c.width, c.height])).toEqual([columns * 32, 512]);
    // Nada passa da janela.
    expect(await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.scrollHeight])).toEqual([width, height]);
    // O relógio de 7 segmentos diz a hora do mundo para quem não vê o visor; as pessoas, o "?" e o
    // "Assumir" na barra; o "Escrever pedido" no cabeçalho do quadro.
    await expect(panel.getByRole("img", { name: /^\d{2}:\d{2}$/ })).toBeVisible();
    // Os três devs, o gerente, o vigia, a oficina e as ferramentas cabem na barra, sem um passar por
    // cima do outro, e o rosto tem o tamanho do briefing.
    await expect(panel.locator(".retro-card.dev")).toHaveCount(3);
    const crowded = await panel.evaluate((bar) => {
      const outer = bar.getBoundingClientRect();
      const cards = [...bar.querySelectorAll(".counter-hour, .retro-card, .counter-tools")].map((n) => ({ name: n.textContent, box: n.getBoundingClientRect() }));
      return cards.filter(({ box }, i) =>
        box.left < outer.left || box.right > outer.right || box.top < outer.top || box.bottom > outer.bottom ||
        cards.some((other, k) => k > i && box.left < other.box.right - 1 && other.box.left < box.right - 1 && box.top < other.box.bottom - 1 && other.box.top < box.bottom - 1),
      ).map(({ name }) => name);
    });
    expect(crowded).toEqual([]);
    const face = await panel.locator(".retro-card.dev .retro-face").first().boundingBox();
    expect(Math.round(face?.width ?? 0)).toBe(width === 1456 ? 60 : width === 1288 ? 44 : 70);
    // Um clique na oficina lista os seis robôs; o Esc fecha.
    const workshop = panel.getByRole("button", { name: /^A oficina: / });
    await workshop.click();
    await expect(panel.getByRole("list", { name: "Os robôs da oficina" }).getByRole("listitem")).toHaveCount(6);
    await page.keyboard.press("Escape");
    await expect(panel.getByRole("list", { name: "Os robôs da oficina" })).toBeHidden();
    await expect(panel.getByRole("button", { name: "Os comandos" })).toBeVisible();
    await expect(panel.getByRole("button", { name: /o gerente$/ })).toBeVisible();
    await expect(page.locator(".retro-board-head").getByRole("button", { name: "Escrever pedido" })).toBeVisible();
    // Os dois botões cabem dentro do cabeçalho (com o "Projeto", o segundo saía do quadro).
    expect(await page.locator(".retro-board-head").evaluate((head) => head.scrollWidth - head.clientWidth)).toBe(0);
    // Nenhuma ripa do quadro aparece com o nome cortado ("A fa…", no escritório vivo de 20/dez).
    const cut = await page.locator(".board-strip").evaluateAll((strips) => strips.filter((n) => n.scrollWidth > n.clientWidth).map((n) => n.textContent));
    expect(cut).toEqual([]);
    await page.screenshot({ path: `${SHOTS}/escritorio-grande-${String(width)}.png` });
  }
});

test("as janelas no padrão da tela: o menu colado ao clique, os comandos e os créditos (ADR-0092)", async ({ page }) => {
  await page.goto("/?assumir=1");
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  // O menu do sofá (briefing-tela-4.md, §2): colado ao clique, com o rabicho, um ícone por ação, o
  // foco na primeira linha pronta e o contorno da coisa clicada; ↓ anda, e o Esc fecha.
  // A câmera segue o gerente ao abrir: o clique espera a sala parar debaixo do mouse.
  let sofa = { x: 0, y: 0 }; // o sofá de dois lugares da sala de TV (ADR-0097)
  await expect
    .poll(async () => {
      const before = sofa;
      sofa = await tile(page, 16, 4);
      return Math.abs(before.x - sofa.x) + Math.abs(before.y - sofa.y);
    })
    .toBeLessThan(1);
  await page.mouse.click(sofa.x, sofa.y, { button: "right" });
  const menu = page.getByRole("menu", { name: "Sofá" });
  await expect(menu).toBeVisible();
  await expect(menu.getByRole("menuitem", { name: /Ver TV/ })).toBeFocused();
  await expect(menu.locator(".retro-ic:not(.empty)")).not.toHaveCount(0);
  const box = await menu.boundingBox();
  expect(box).not.toBeNull();
  const gap = box === null ? Infinity : Math.min(Math.abs(box.x - sofa.x), Math.abs(box.x + box.width - sofa.x));
  expect(gap).toBeLessThanOrEqual(16); // o rabicho de 13 px entre o clique e a janela
  await expect(page.locator(".retro-menu-target")).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/escritorio-menu.png` });
  await page.keyboard.press("ArrowDown");
  await expect(menu.getByRole("menuitem", { name: /Jogar videogame/ })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(menu).toBeHidden();
  // Fechado, nada do menu fica na sala: nem a janela vazia, nem o contorno (22/nov).
  await expect(page.locator(".action-menu")).toBeHidden();
  expect(await page.locator(".action-menu").evaluate((node) => getComputedStyle(node).display)).toBe("none");
  await expect(page.locator(".retro-menu-target")).toBeHidden();
  // Os comandos (§3): só o que vale no escritório; o P porque o sandbox pode pausar.
  await page.getByRole("button", { name: "Os comandos" }).click();
  const commands = page.getByRole("dialog", { name: "Comandos" });
  await expect(commands).toBeVisible();
  await expect(commands).not.toContainText("grama");
  await expect(commands).not.toContainText("rola o mapa");
  await expect(commands).toContainText("pausa e retoma o relógio");
  await page.screenshot({ path: `${SHOTS}/escritorio-comandos.png` });
  await commands.getByRole("button", { name: "Entendi" }).click();
  await expect(commands).toBeHidden();
  // Os créditos pelo Sobre (§4): um bloco só, de desenho próprio, as fontes e o "Voltar ao Sobre".
  await page.getByRole("button", { name: "Sobre o Campsverso" }).click();
  await page.getByRole("dialog", { name: "Sobre o Campsverso" }).getByRole("button", { name: "Créditos" }).click();
  const credits = page.getByRole("dialog", { name: "Créditos" });
  await expect(credits).toContainText("Quem fez o escritório");
  await expect(credits).toContainText("Toda a arte deste mundo é desenho próprio");
  await expect(credits.locator(".retro-credit:not(.retro-fonts)")).toHaveCount(1);
  await expect(credits).toContainText("VT323");
  await page.screenshot({ path: `${SHOTS}/escritorio-creditos.png` });
  await credits.getByRole("button", { name: "Voltar ao Sobre" }).click();
  const aboutAgain = page.getByRole("dialog", { name: "Sobre o Campsverso" });
  await expect(aboutAgain).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(aboutAgain).toBeHidden();

  // A fila (o plano das telas, fase 6): com o shift, os passos entram na fila; um clique sem o
  // shift troca a fila, e a tela avisa quantos passos saíram.
  const spots = [await tile(page, 16, 6), await tile(page, 17, 6), await tile(page, 18, 7)];
  await page.keyboard.down("Shift");
  for (const spot of spots.slice(0, 2)) {
    await page.mouse.click(spot.x, spot.y);
  }
  await page.keyboard.up("Shift");
  const last = spots[2];
  if (last !== undefined) {
    await page.mouse.click(last.x, last.y);
  }
  await expect(page.locator(".notice")).toContainText(/a fila de \d+ passos? foi trocada/);
});

test("a sala maior que a tela rola no zoom de sempre: o arrasto, o mapa inteiro e o seguir (ADR-0107)", async ({ page }) => {
  await page.setViewportSize({ width: 1456, height: 816 });
  await page.goto("/?fos=consultando,3");
  const canvas = page.locator(".retro-screen .phaser canvas").first();
  // O teste de antes pode ter deixado o gerente com esta mesma pessoa.
  await expect(page.getByRole("button", { name: /^(Assumir|Soltar) o gerente$/ })).toBeEnabled({ timeout: 45_000 });
  const release = page.getByRole("button", { name: "Soltar o gerente" });
  if (await release.isVisible()) {
    await release.click();
  }
  await expect(page.getByRole("button", { name: "Assumir o gerente" })).toBeEnabled();
  await expect.poll(() => canvas.evaluate((c: HTMLCanvasElement) => c.width), { timeout: 10_000 }).toBe(20 * 32);
  const box = await canvas.boundingBox();
  if (box === null) {
    throw new Error("a sala não está na tela");
  }
  expect(Math.abs(box.width / (20 * 32) - (816 - 154 - 40) / 512)).toBeLessThan(0.01); // o zoom de 20 colunas
  // Sem ninguém no gerente, a câmera fica onde a pessoa a deixou: a máquina do FOS 9000, fora da
  // tela, entra com o arrasto.
  const where = async (): Promise<number> => (await tile(page, 26, 2)).x;
  const machine = await where();
  expect(machine).toBeLessThan(box.x + box.width);
  const whole = page.getByRole("button", { name: "Mapa inteiro" });
  const follow = page.getByRole("button", { name: "Seguir o gerente" });
  await expect(whole).toHaveAttribute("aria-pressed", "false");
  await expect(follow).toHaveAttribute("aria-pressed", "false");
  await page.screenshot({ path: `${SHOTS}/escritorio-fos.png` });
  expect(await where()).toBeCloseTo(machine, 0);
  await whole.click();
  await expect(whole).toHaveAttribute("aria-pressed", "true");
  for (const [x, y] of [[0, 0], [31, 15]] as const) {
    const corner = await tile(page, x, y, true);
    expect(corner.x).toBeGreaterThan(box.x);
    expect(corner.x).toBeLessThan(box.x + box.width);
  }
  await follow.click();
  await expect(follow).toHaveAttribute("aria-pressed", "true");
  await expect(whole).toHaveAttribute("aria-pressed", "false");
});

test("o FOS 9000: carregar, rever, achar e desfazer, sem assumir o gerente (o M36, ADR-0107)", async ({ page }) => {
  test.setTimeout(150_000);
  await page.setViewportSize({ width: 1456, height: 816 });
  await page.goto("/");
  const chip = page.getByRole("button", { name: /^FOS 9000/ });
  await expect(chip).toBeVisible({ timeout: 45_000 });

  // A janela abre pela tecla O, pelo rosto no painel e pela própria máquina, na sala dela.
  const fos = page.getByRole("dialog", { name: "FOS 9000" });
  await page.keyboard.press("o");
  await expect(fos).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(fos).toBeHidden();
  const machine = await tile(page, 26, 2);
  await page.mouse.click(machine.x, machine.y);
  await expect(fos).toBeVisible();

  // Dois arquivos: um limpo e um com um CPF (inventado), que fica retido.
  await fos.getByRole("button", { name: "Acervo", exact: true }).click();
  await fos.getByRole("button", { name: "Carregar", exact: true }).click();
  await fos.locator('input[type="file"]').setInputFiles([
    { name: "padaria-aurora.md", mimeType: "text/markdown", buffer: Buffer.from("# Padaria Aurora\n\nA Padaria Aurora recebe entregas até as **8h**, de segunda a sábado.") },
    { name: "contrato-aurora.md", mimeType: "text/markdown", buffer: Buffer.from("# Contrato\n\nFale com a loja: 111.444.777-35.") },
  ]);
  await expect(fos.locator(".fos-sent")).toHaveCount(2);
  await expect(fos.getByRole("button", { name: /^Revisão/ })).toContainText("2", { timeout: 30_000 });

  // A Revisão: aprovar um, recusar o outro com o motivo.
  await fos.getByRole("button", { name: /^Revisão/ }).click();
  const clean = fos.locator(".fos-review", { hasText: "padaria-aurora" });
  const held = fos.locator(".fos-review", { hasText: "contrato-aurora" });
  await expect(held).toContainText("retido");
  await page.screenshot({ path: `${SHOTS}/escritorio-fos-revisao.png` });
  if ((await held.getAttribute("open")) === null) {
    await held.locator("summary").click();
  }
  await expect(held).toContainText("um CPF");
  await held.getByRole("button", { name: "Recusar" }).click();
  const why = page.getByRole("dialog", { name: /^Recusar/ });
  await why.getByLabel("O motivo").fill("Tem um CPF.");
  await why.getByRole("button", { name: "Recusar" }).click();
  await expect(held).toHaveCount(0);
  if ((await clean.getAttribute("open")) === null) {
    await clean.locator("summary").click();
  }
  await clean.getByRole("button", { name: "Aprovar" }).click();
  await expect(clean).toHaveCount(0);

  // O Acervo acha o texto, sem as marcas do Markdown.
  await fos.getByRole("button", { name: "Acervo", exact: true }).click();
  await fos.getByLabel("Buscar no acervo").fill("padaria entregas sabado");
  await expect(fos.locator(".fos-excerpts li").first()).toContainText("recebe entregas até as 8h", { timeout: 15_000 });
  await page.screenshot({ path: `${SHOTS}/escritorio-fos-acervo.png` });

  // O Registro conta o que mudou, e desfaz.
  await fos.getByRole("button", { name: "Registro" }).click();
  const line = fos.locator("tr", { hasText: "aprovou" }).first();
  await expect(line).toContainText("padaria-aurora");
  await line.getByRole("button", { name: "Desfazer" }).click();
  await expect(fos.locator("tbody tr").first()).toContainText("arquivou"); // desfazer uma aprovação arquiva

  // No celular, a janela cabe na largura, com as seções em cima.
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(fos.getByRole("button", { name: /^Revisão/ })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.screenshot({ path: `${SHOTS}/escritorio-fos-celular.png` });
});

test("o FOS 9000: perguntar e ensinar, com uma resposta encenada (o M36, ADR-0107)", async ({ page }) => {
  test.setTimeout(120_000);
  await page.setViewportSize({ width: 1456, height: 816 });
  // O servidor do teste não tem modelo: as perguntas são respondidas aqui, e o resto vai a ele.
  const source = { item_id: "doc-9999", title: "Aviso da Padaria Aurora", place: "Entregas", text: "A padaria recebe entregas até as 8h." };
  const asked = { question_id: "q-1", text: "Até que horas a padaria recebe entregas?", at: "2026-12-19T09:00:00-03:00" };
  const answer = { ...asked, state: "answered", usd: 0.012, hidden: 1, sources: [source], parts: [{ text: "As entregas vão até as 8h.", sources: [1] }] };
  let polls = 0;
  let model = false;
  await page.route("**/acervo", async (route) => {
    const body = route.request().postDataJSON() as { op: string };
    if (body.op === "question") {
      await route.fulfill({ json: { answer: { ...asked, state: "pending" } } });
    } else if (body.op === "answer") {
      polls += 1;
      await route.fulfill({ json: { answer: polls < 2 ? { ...asked, state: "pending" } : answer } });
    } else if (body.op === "questions") {
      await route.fulfill({ json: { answers: polls > 1 ? [answer] : [] } });
    } else if (body.op === "state" && model) {
      const response = await route.fetch();
      const reply = (await response.json()) as { state: Record<string, unknown> };
      await route.fulfill({ response, json: { ...reply, state: { ...reply.state, model: "claude-sonnet-5-5" } } });
    } else {
      await route.continue();
    }
  });
  await page.goto("/");
  await expect(page.getByRole("button", { name: /^FOS 9000/ })).toBeVisible({ timeout: 45_000 });
  await page.keyboard.press("o");
  const fos = page.getByRole("dialog", { name: "FOS 9000" });

  // Sem um modelo, a seção diz isso e oferece a busca.
  await fos.getByRole("button", { name: "Perguntar" }).click();
  await expect(fos.getByText("Agora não há um modelo para responder.")).toBeVisible();
  await fos.getByRole("button", { name: "Buscar no Acervo" }).click();
  await expect(fos.getByLabel("Buscar no acervo")).toBeVisible();

  // Com ele, a pergunta espera e a resposta traz as fontes e o aviso do que o papel não vê.
  model = true;
  await fos.getByRole("button", { name: "Perguntar" }).click();
  const box = fos.getByLabel("A pergunta");
  await box.fill(asked.text);
  await box.press("Enter");
  await expect(fos.getByText("Consultando o acervo…")).toBeVisible();
  await expect(fos.getByText("As entregas vão até as 8h.")).toBeVisible({ timeout: 10_000 });
  await expect(box).toHaveValue("");
  await expect(fos.getByRole("button", { name: "Fonte 1: Aviso da Padaria Aurora" })).toBeVisible();
  await expect(fos.getByText("Existe mais um item sobre isto")).toBeVisible();
  await expect(fos.getByRole("button", { name: "Virar pedido" })).toHaveCount(0); // ninguém assumiu o gerente
  await fos.locator(".fos-sources summary").click();
  await expect(fos.getByText("A padaria recebe entregas até as 8h.")).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/escritorio-fos-perguntar.png` });

  // A resposta errada abre a ficha que entra no lugar da fonte; aqui, sem trocar nada.
  await fos.locator(".fos-answer").getByRole("button", { name: "Essa resposta está errada" }).click();
  await expect(fos.locator(".fos-swap")).toContainText("Aviso da Padaria Aurora");
  await fos.getByRole("button", { name: "Não trocar" }).click();
  await expect(fos.locator(".fos-swap")).toBeHidden();
  await fos.getByLabel("O que ele precisa saber").fill("A padaria recebe entregas até as 9h.");
  await page.screenshot({ path: `${SHOTS}/escritorio-fos-ensinar.png` });
  await fos.getByRole("button", { name: "Mandar à Revisão" }).click();
  await expect(fos.getByText(/^Na Revisão:/)).toBeVisible();
  await fos.getByRole("button", { name: /^Revisão/ }).click();
  await expect(fos.locator(".fos-review", { hasText: "Até que horas a padaria recebe entregas" })).toBeVisible();

  // Uma regra da casa tem um tamanho, porque vai em toda chamada dos devs.
  await fos.getByRole("button", { name: "Ensinar" }).click();
  await fos.getByLabel("O que ele precisa saber").fill("Escreva em português simples. ".repeat(20));
  await fos.getByLabel("Que tipo de ficha").selectOption("rule");
  await expect(fos.getByRole("button", { name: "Mandar à Revisão" })).toBeDisabled();

  // No celular, as duas seções cabem.
  await page.setViewportSize({ width: 390, height: 844 });
  await fos.getByRole("button", { name: "Perguntar" }).click();
  await expect(fos.getByText("As entregas vão até as 8h.")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  await page.screenshot({ path: `${SHOTS}/escritorio-fos-perguntar-celular.png` });
});

test("no iPad em pé, a sala em 1x, o quadro com 360 px ou mais e a barra presa no pé (a tela 6)", async ({ page }) => {
  const box = async (where: string): Promise<{ top: number; bottom: number; width: number; height: number }> =>
    await page.locator(where).evaluate((node) => {
      const { top, bottom, width, height } = node.getBoundingClientRect();
      return { top, bottom, width, height };
    });
  for (const [width, height] of [[820, 1180], [768, 1024]] as const) {
    await page.setViewportSize({ width, height });
    await page.goto("/?view=player");
    await expect(page.getByRole("region", { name: "A barra do escritório" })).toBeVisible({ timeout: 45_000 });
    await expect(page.locator(".phone-foot")).toBeHidden();
    const canvas = page.locator(".retro-screen canvas").first();
    await expect.poll(async () => (await canvas.boundingBox())?.height, { timeout: 10_000 }).toBe(512);
    expect((await box(".retro-board")).height).toBeGreaterThanOrEqual(360);
    // A barra fica a 8 px do fim da janela, com as duas filas dentro dela, no alto e no fim da página.
    for (const at of ["o alto", "o fim"]) {
      await page.evaluate((end) => { window.scrollTo(0, end ? document.body.scrollHeight : 0); }, at === "o fim");
      const bar = await box(".retro-bar");
      expect([Math.round(bar.bottom), bar.height], at).toEqual([height - 8, 190]);
      expect((await box(".retro-bar .talk-square")).bottom, at).toBeLessThan(bar.bottom);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    // A conversa sobe do pé, por trás da barra, e o quadro sai do teclado.
    await page.keyboard.press("c");
    await page.waitForTimeout(500);
    const talk = await box(".retro-talk");
    expect([talk.height, Math.round(talk.bottom)]).toEqual([605, height - 206]);
    expect(await page.locator(".retro-right").evaluate((node: HTMLElement) => node.inert)).toBe(true);
    await page.screenshot({ path: `${SHOTS}/escritorio-ipad-${String(width)}.png` });
    await page.keyboard.press("Escape");
    await expect(page.locator(".retro-talk")).toBeHidden();
  }
});

test("no celular, a câmera segue o gerente num recorte da sala, e o pé fica à mão (a tela 6)", async ({ page }) => {
  await page.setViewportSize({ width: 402, height: 874 });
  await page.goto("/?view=player");
  const foot = page.getByRole("navigation", { name: "A barra do escritório" });
  await expect(foot).toBeVisible({ timeout: 45_000 });
  await expect(page.locator(".retro-bar")).toBeHidden();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(402); // nada passa da tela
  // A sala não cabe em 1x: o canvas é o recorte do monitor, e a câmera anda por ele.
  const canvas = page.locator(".retro-screen .phaser canvas").first();
  await expect.poll(() => canvas.evaluate((c: HTMLCanvasElement) => c.width), { timeout: 10_000 }).toBeLessThan(640);
  await page.screenshot({ path: `${SHOTS}/escritorio-celular.png` });
  // O minimapa mostra a sala inteira, e volta.
  await page.getByRole("button", { name: "Ver a sala inteira" }).click();
  await page.getByRole("button", { name: "Voltar a seguir o gerente" }).click();
  await expect(page.getByRole("button", { name: "Ver a sala inteira" })).toBeVisible();
  const faces = page.getByRole("list", { name: "Quem está no escritório" });
  const bar = await page.locator(".retro-top").boundingBox();
  // O rosto abre a folha da pessoa; dela, a tela do dev; e o foco volta ao rosto.
  const face = faces.getByRole("button", { name: /^Tiago: / });
  await face.click();
  const person = page.getByRole("dialog", { name: "Tiago", exact: true });
  await expect(person.getByRole("button", { name: "Ver a ficha do Tiago" })).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/escritorio-celular-pessoa.png` });
  await person.getByRole("button", { name: "Ver a tela do Tiago" }).click();
  await expect(person).toBeHidden();
  await expect(page.getByRole("dialog", { name: "Tela do Tiago" })).toBeVisible();
  await page.getByRole("dialog", { name: "Tela do Tiago" }).getByRole("button", { name: "Fechar" }).click();
  // A conversa cobre tudo, menos a barra de cima.
  await foot.getByRole("button", { name: /^Conversa/ }).click();
  await page.waitForTimeout(500);
  const talk = await page.locator(".retro-talk").boundingBox();
  expect(talk?.y).toBeGreaterThanOrEqual(bar?.height ?? 0);
  expect((talk?.y ?? 0) + (talk?.height ?? 0)).toBeGreaterThan(860);
  expect(await foot.evaluate((node: HTMLElement) => node.inert)).toBe(true);
  await page.locator(".retro-talk-close").click();
  await expect(page.locator(".retro-talk")).toBeHidden();
  // O "Mais" abre as janelas, que cabem na largura da tela, sem rolar de lado.
  await foot.getByRole("button", { name: "Mais" }).click();
  const more = page.getByRole("dialog", { name: "Mais" });
  await page.screenshot({ path: `${SHOTS}/escritorio-celular-mais.png` });
  await more.getByRole("button", { name: /^Projeto/ }).click();
  await expect(more).toBeHidden();
  const dialog = page.getByRole("dialog", { name: "Projeto" });
  await expect(dialog).toBeVisible();
  expect(await dialog.evaluate((d) => d.scrollWidth - d.clientWidth)).toBe(0);
});

test("no celular, o Falar abre a caixa sobre o gerente, com o ✕ e o Mandar, e o Mais o solta (a tela 6)", async ({ page }) => {
  await page.setViewportSize({ width: 402, height: 874 });
  await page.goto("/?assumir=1");
  const foot = page.getByRole("navigation", { name: "A barra do escritório" });
  const speak = foot.getByRole("button", { name: "Falar com quem está no escritório" });
  await expect(speak).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  await page.evaluate(() => { window.scrollTo(0, 400); });
  await speak.click();
  const box = page.locator(".retro-speak");
  await expect(box).toBeVisible();
  expect(await page.evaluate(() => window.scrollY)).toBe(0); // a página volta à sala
  await page.keyboard.type("Bom dia pelo celular");
  await page.screenshot({ path: `${SHOTS}/escritorio-celular-falar.png` });
  await expect(box).toBeInViewport({ ratio: 1 });
  await box.getByRole("button", { name: "Mandar" }).click();
  await expect(box).toBeHidden();
  await foot.getByRole("button", { name: /^Conversa/ }).click();
  await expect(page.locator(".retro-talk-log")).toContainText("Bom dia pelo celular", { timeout: 15_000 });
  await page.locator(".retro-talk-close").click();
  await speak.click();
  await box.getByRole("button", { name: "Fechar a caixa" }).click();
  await expect(box).toBeHidden();
  await foot.getByRole("button", { name: "Mais" }).click();
  await page.getByRole("dialog", { name: "Mais" }).getByRole("button", { name: /^Soltar o gerente/ }).click();
  // Com um dev convocado, a janela conta antes o que acontece com ele.
  const farewell = page.locator(".farewell .primary");
  const assume = foot.getByRole("button", { name: "Assumir o gerente" });
  await expect(farewell.or(assume)).toBeVisible();
  if (await farewell.isVisible()) {
    await farewell.click();
  }
  await expect(assume).toBeVisible({ timeout: 15_000 });
  await expect(foot.getByRole("button", { name: "Escrever pedido" })).toBeHidden();
});

test("no toque, o dedo parado abre o menu como o botão direito, e a prancheta cabe no celular (o M33)", async ({ page }) => {
  await page.setViewportSize({ width: 402, height: 874 });
  await page.goto("/?assumir=1");
  await expect(page.getByRole("button", { name: "Escrever pedido" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  // O dedo no próprio gerente, parado: o tile dele está sempre no recorte da câmera, que o segue,
  // e o menu dele sempre abre (o chão vazio não tem menu).
  const drawn = (): Promise<{ x: number; y: number } | undefined> =>
    page.evaluate(() => {
      type Hook = { drawn(id: string): { x: number; y: number } | undefined };
      return (window as unknown as { campsverso: Hook }).campsverso.drawn("gerente");
    });
  let where: { x: number; y: number } | undefined;
  await expect
    .poll(
      async () => {
        const before = await drawn();
        await page.waitForTimeout(400);
        where = await drawn();
        return before !== undefined && where !== undefined && before.x === where.x && before.y === where.y;
      },
      { timeout: 30_000 },
    )
    .toBe(true);
  const spot = await tile(page, Math.round(where?.x ?? 0), Math.round(where?.y ?? 0));
  const press = (type: string): Promise<void> =>
    page.locator(".retro-screen .phaser canvas").first().evaluate(
      (canvas, [kind, x, y]) => {
        const init = { pointerId: 7, pointerType: "touch", clientX: x, clientY: y, bubbles: true, isPrimary: true };
        canvas.dispatchEvent(new PointerEvent(kind, init));
      },
      [type, spot.x, spot.y] as const,
    );
  // O toque curto não abre o menu.
  await press("pointerdown");
  await page.waitForTimeout(150);
  await press("pointerup");
  await page.waitForTimeout(600);
  await expect(page.getByRole("menu")).toBeHidden();
  // Meio segundo parado abre.
  await press("pointerdown");
  await page.waitForTimeout(700);
  await press("pointerup");
  const menu = page.getByRole("menu");
  await expect(menu).toBeVisible();
  const box = await menu.boundingBox();
  expect(box).not.toBeNull();
  expect(box === null ? -1 : box.x).toBeGreaterThanOrEqual(0);
  expect(box === null ? Infinity : box.x + box.width).toBeLessThanOrEqual(402); // cabe na tela
  // Sem ação no tile do gerente, o menu ensina onde elas estão (os achados do toque).
  const empty = menu.locator(".retro-menu-empty");
  if (await empty.isVisible()) {
    await expect(empty).toContainText("Aqui não há o que fazer");
  }
  await page.screenshot({ path: `${SHOTS}/escritorio-toque-longo.png` });
  await page.keyboard.press("Escape");
  await expect(menu).toBeHidden();

  // As ripas do quadro: o nome inteiro, com o que elas dizem à direita.
  const cut = await page.locator(".board-strip").evaluateAll((strips) => strips.filter((n) => n.scrollWidth > n.clientWidth).map((n) => n.textContent));
  expect(cut).toEqual([]);

  // A prancheta no celular: a largura toda, menos as margens, e nada passa da tela.
  await page.getByRole("button", { name: "Escrever pedido" }).click();
  const clipboard = page.getByRole("dialog", { name: "Novo pedido" });
  await expect(clipboard).toBeVisible();
  const sheet = await clipboard.locator(".retro-clipboard").boundingBox();
  expect(sheet === null ? Infinity : sheet.x + sheet.width).toBeLessThanOrEqual(402);
  expect(sheet === null ? 0 : sheet.width).toBeGreaterThanOrEqual(402 - 40);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(402);
  await page.screenshot({ path: `${SHOTS}/escritorio-prancheta-celular.png` });
  // Os botões dentro da madeira e da tela, também num celular baixo (375 × 667).
  for (const height of [874, 667]) {
    await page.setViewportSize({ width: height === 874 ? 402 : 375, height });
    const board = await clipboard.locator(".retro-clipboard").boundingBox();
    for (const name of ["Fechar", "Pôr no quadro"]) {
      const spot = await clipboard.getByRole("button", { name }).boundingBox();
      expect(spot).not.toBeNull();
      expect(spot === null ? Infinity : spot.y + spot.height).toBeLessThanOrEqual(height);
      expect(spot === null || board === null ? Infinity : spot.y + spot.height).toBeLessThanOrEqual(board === null ? 0 : board.y + board.height);
    }
  }
  await page.screenshot({ path: `${SHOTS}/escritorio-prancheta-celular-baixo.png` });
  await page.keyboard.press("Escape");
  await expect(clipboard).toBeHidden();
});
