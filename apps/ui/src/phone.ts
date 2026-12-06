/** O telefone na gaveta do operador (o M29, ADR-0098, o passo 7). O "Ligar o telefone" pede à
 * central um código de uma vez, que o usuário manda ao bot com `/start`. O código chega só pelo
 * sinal de vida da central, que o gateway leva à visão do operador; ele some quando vence, quando o
 * telefone pareia e quando a central fica sem sinal. A tela não decide nada: quem confere é a
 * central. */
import type { ObserverState } from "@campsverso/contracts";

/** O pedido de um código; quem o atende é a central, e não o kernel. */
export const PHONE_PAIR = "campsverso.cmd.ops.phone.pair.v1";
/** O fuso do escritório: a hora em que o código vence, como a do relógio da sala. */
const ZONE = "America/Sao_Paulo";

export type PhoneView =
  | { kind: "silent" }
  | { kind: "paired" }
  | { kind: "off" }
  | { kind: "code"; code: string; until: string; start: string };

/** O que a seção mostra; nada num mundo sem a central (o demo, a fazenda). Um código vencido
 * some na hora, sem esperar o próximo sinal. */
export function phoneView(state: ObserverState, now: number): PhoneView | undefined {
  const phone = state.phone;
  if (phone === undefined) {
    return undefined;
  }
  if (!phone.alive) {
    return { kind: "silent" };
  }
  if (phone.paired) {
    return { kind: "paired" };
  }
  const expires = phone.expires_at === undefined ? Number.NaN : Date.parse(phone.expires_at);
  if (phone.code === undefined || !(expires > now)) {
    return { kind: "off" };
  }
  const until = new Date(expires).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", timeZone: ZONE });
  return { kind: "code", code: phone.code, until, start: `/start ${phone.code}` };
}
