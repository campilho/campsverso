/** O que cada papel vê da ficha de uma pessoa (o M34, ADR-0105, decisão 8). A lista repete o
 * `fichas` de `config/papeis.yaml`, que o welcome não traz; quem guarda é o gateway, e a tela só
 * deixa de pedir o que ele recusaria. */
import type { RealtimeWelcomeV1 } from "@campsverso/contracts";

/** O papel de quem olha (`welcome.person.role`); sem o login no gateway, `undefined`. */
export type ViewerRole = NonNullable<RealtimeWelcomeV1["person"]>["role"];

export type TabId = "ficha" | "instrucoes" | "memorias";

export interface TabView {
  readonly id: TabId;
  readonly label: string;
  /** O fim do endereço em `/fichas/{id}`. */
  readonly suffix: string;
  readonly roles: readonly ViewerRole[];
}

/** As abas, na ordem da janela: daqui sai o que aparece e o que se pode consultar. */
export const TABS: readonly TabView[] = [
  { id: "ficha", label: "A ficha", suffix: "", roles: ["owner", "operator", "player", "guest"] },
  { id: "instrucoes", label: "As instruções", suffix: "/instrucoes", roles: ["owner", "operator", "player"] },
  { id: "memorias", label: "As memórias", suffix: "/memorias", roles: ["owner", "operator"] },
];

/** Sem o login, quem está na tela é o dono da máquina: vê tudo. */
export function tabsFor(role: ViewerRole | undefined): TabView[] {
  return TABS.filter((tab) => tab.roles.includes(role ?? "owner"));
}

/** A aba, se o papel a vê. */
export function allowedTab(role: ViewerRole | undefined, id: TabId): TabView | undefined {
  return tabsFor(role).find((tab) => tab.id === id);
}
