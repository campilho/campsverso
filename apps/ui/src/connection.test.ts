import { describe, expect, it } from "vitest";

import { entryUrl } from "./connection.ts";

describe("a entrada quando a sessão acaba (o M33, ADR-0104)", () => {
  it("volta à mesma tela, com o pedido de assumir", () => {
    expect(entryUrl({ pathname: "/", search: "?assumir=1" })).toBe("/entrar?next=%2F%3Fassumir%3D1");
  });

  it("sem nada no endereço, volta ao começo", () => {
    expect(entryUrl({ pathname: "/", search: "" })).toBe("/entrar?next=%2F");
  });
});
