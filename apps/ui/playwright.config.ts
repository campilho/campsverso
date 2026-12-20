/** Teste de fumaça da tela num navegador de verdade (M6; ADR-0053, decisão 8).
 *
 *     make ui-e2e
 *
 * Servidores próprios, um por projeto, em portas separadas (ADR-0068):
 * - `fazenda`: um sandbox (NATS, kernel, script, gateway) da fazenda 1, com as duas visões;
 * - `morada`: um sandbox da Morada do Sol com o relógio parado, para a névoa e o menu da grama;
 * - `arena`: uma rodada sintética de duas corridas, no gateway no modo de assistir;
 * - `escritorio` e `pessoas`: o demo do escritório, o segundo com o login e as pessoas de teste.
 * - `mao`: a mão levantada, num demo só dela, que começa de manhã. O mundo corre a 72×, e no fim da
 *   fila dos testes do escritório uma máquina lenta chegava às 18:00 do mundo, sem os devs.
 * - `projeto`: a abertura de um projeto, num demo só dela (o M37, ADR-0108), que também começa de manhã.
 * O `escritorio`, o `mao` e o `projeto` nascem com o relógio parado, às 08:59, e o teste o solta ao abrir a tela
 * (`startClock`): senão o dia corria enquanto o teste esperava a vez, e a entrega caía no almoço.
 * Com `CAMPSVERSO_E2E_SO=escritorio`, sobem só os servidores do escritório (`escritorio` e `mao`): a
 * homologação do M35 roda assim, num contêiner.
 * No CI usa o Chromium que o Playwright baixa; na máquina local, o Chrome já instalado.
 */
import { defineConfig } from "@playwright/test";

const PORT = Number(process.env.CAMPSVERSO_E2E_PORT ?? "8799");
const MORADA = PORT - 1;
const ARENA = PORT - 2;
const OFFICE = PORT - 3; // o escritório (ADR-0078)
const HAND = PORT - 6; // o escritório só da mão levantada
const GABARITO = PORT - 5; // o gabarito de um projeto, que a homologação traz (ADR-0106)
const PROJECT = PORT - 7; // o escritório só da abertura de um projeto (ADR-0108)
const PEOPLE = PORT - 4; // o escritório com o login e as pessoas de teste (o M33, ADR-0104)
const WORLD = process.env.MUNDO ?? "farm-camps-01"; // MUNDO=farm-boavista-01 abre a fazenda 2 (ADR-0062)
const only = process.env.CAMPSVERSO_E2E_SO; // um grupo só, com os servidores dele
const ci = process.env.CI !== undefined;
const stamp = String(Date.now());

function server(command: string, port: number): {
  command: string;
  cwd: string;
  url: string;
  timeout: number;
  reuseExistingServer: boolean;
  gracefulShutdown: { signal: "SIGTERM"; timeout: number };
} {
  return {
    command,
    cwd: "../..",
    url: `http://127.0.0.1:${String(port)}/health`,
    timeout: 120_000,
    reuseExistingServer: false,
    gracefulShutdown: { signal: "SIGTERM", timeout: 20_000 },
  };
}

function sandbox(world: string, port: number, paused = false, people = false): string {
  const out = `data/sandbox/e2e-${world}-${String(port)}-${stamp}`; // a porta separa dois servidores do mesmo mundo
  return `uv run --locked python -m campsverso_testkit.sandbox --world config/worlds/${world}.yaml --out ${out} --port ${String(port)}${paused ? " --pausado" : ""}${people ? " --pessoas-de-teste" : ""}`;
}

const projects = [
  { name: "fazenda", spec: /smoke\.spec\.ts/, port: PORT, command: sandbox(WORLD, PORT) },
  { name: "morada", spec: /morada\.spec\.ts/, port: MORADA, command: sandbox("farm-morada-do-sol-01", MORADA, true) },
  {
    name: "arena",
    spec: /arena\.spec\.ts/,
    port: ARENA,
    command: `uv run --locked python -m campsverso_testkit.assistir --out data/sandbox/e2e-arena-${stamp} --port ${String(ARENA)}`,
  },
  { name: "escritorio", spec: /escritorio\.spec\.ts/, port: OFFICE, command: sandbox("office-campsverso-demo", OFFICE, true) },
  { name: "mao", group: "escritorio", spec: /mao\.spec\.ts/, port: HAND, command: sandbox("office-campsverso-demo", HAND, true) },
  { name: "projeto", spec: /projeto\.spec\.ts/, port: PROJECT, command: sandbox("office-campsverso-demo", PROJECT, true) },
  { name: "pessoas", spec: /pessoas\.spec\.ts/, port: PEOPLE, command: sandbox("office-campsverso-demo", PEOPLE, false, true) },
  { name: "gabarito", spec: /gabarito\.spec\.ts/, port: GABARITO, command: sandbox(process.env.CAMPSVERSO_E2E_MUNDO ?? "office-campsverso-demo", GABARITO, false, true) },
].filter(({ name, group }) => (only === undefined ? name !== "gabarito" : (group ?? name) === only));

export default defineConfig({
  testDir: "e2e",
  outputDir: "test-results",
  timeout: 90_000,
  retries: ci ? 1 : 0,
  reporter: ci ? [["list"], ["html", { open: "never", outputFolder: "playwright-report" }]] : "list",
  use: {
    browserName: "chromium",
    // No CI não há GPU: o Chromium desenha o WebGL por software (SwiftShader).
    ...(ci ? { launchOptions: { args: ["--enable-unsafe-swiftshader"] } } : { channel: "chrome" }),
    viewport: { width: 1300, height: 900 },
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  projects: projects.map(({ name, spec, port }) => ({
    name,
    testMatch: spec,
    use: { baseURL: `http://127.0.0.1:${String(port)}` },
  })),
  webServer: projects.map(({ command, port }) => server(command, port)),
});
