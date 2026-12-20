/** Que tela o mundo pede (ADR-0109): o cartucho a declara no `cartucho.yaml`, e ela chega no
 * `welcome`. Sem ela (uma corrida gravada, um gateway antigo), decide o que há no mundo: o quadro
 * dos pedidos faz dele um escritório. */
import type { ObserverState, WelcomeScreen } from "@campsverso/contracts";
import { isOffice } from "./panels/office.ts";

const FARM: WelcomeScreen = { frame: "farm", panel: "farm" };
const OFFICE: WelcomeScreen = { frame: "office", panel: "board" };

export function worldScreen(declared: WelcomeScreen | undefined, state: ObserverState): WelcomeScreen {
  return declared ?? (isOffice(state) ? OFFICE : FARM);
}

/** O painel pedido, entre os que a tela conhece; um desconhecido cai no padrão, que sempre há. */
export function panelOf<T>(known: Readonly<Record<string, T>>, wanted: string, fallback: T): T {
  return Object.hasOwn(known, wanted) ? (known[wanted] ?? fallback) : fallback;
}
