import { describe, expect, it } from "vitest";

import { parseMarkdown, parseSpans, type Block, type Span } from "./ficha/markdown.ts";

const text = (value: string): Span => ({ kind: "text", text: value });
const code = (value: string): Span => ({ kind: "code", text: value });
const strong = (...spans: Span[]): Span => ({ kind: "strong", spans });
const p = (...spans: Span[]): Block => ({ kind: "paragraph", spans });
const list = (...items: Block[][]): Block => ({ kind: "list", items });

describe("o Markdown seguro da ficha", () => {
  it("lê os cinco formatos sem as marcas", () => {
    expect(parseMarkdown("# Você é a **Lívia**\n\nLê o `CLAUDE.md`.\n- um\n- **dois**\n\n### Fim ###\n1. a\n2. b\n")).toEqual([
      { kind: "heading", level: 1, spans: [text("Você é a "), strong(text("Lívia"))] },
      p(text("Lê o "), code("CLAUDE.md"), text(".")),
      list([p(text("um"))], [p(strong(text("dois")))]),
      { kind: "heading", level: 3, spans: [text("Fim")] },
      { kind: "list", start: 1, items: [[p(text("a"))], [p(text("b"))]] },
    ]);
  });

  it("guarda no item a continuação, o parágrafo recuado e a lista de dentro", () => {
    expect(parseMarkdown("3. três\n   segue\n   - dentro\n\n   outro parágrafo\n4. quatro\n\nfora")).toEqual([
      {
        kind: "list",
        start: 3,
        items: [
          [p(text("três\nsegue")), list([p(text("dentro"))]), p(text("outro parágrafo"))],
          [p(text("quatro"))],
        ],
      },
      p(text("fora")),
    ]);
  });

  it("separa a lista de marcadores da numerada", () => {
    expect(parseMarkdown("- a\n1. b")).toEqual([list([p(text("a"))]), { kind: "list", start: 1, items: [[p(text("b"))]] }]);
  });

  it("não formata dentro do código, e formata o código dentro do negrito", () => {
    expect(parseSpans("`**a**` e **o `b**` c**")).toEqual([
      code("**a**"), text(" e "), strong(text("o "), code("b**"), text(" c")),
    ]);
  });

  it.each([
    "[link](https://example.com/**a**)", "![imagem **b**](x.png)", "[`a`](b)", "<https://example.com>",
    '<img src="x" onerror="alert(1)">', '<b title="**x**">oi</b>', "<script>alert(1)</script>", "<!-- `x` -->",
    "*itálico* _itálico_ __init__ ~~riscado~~", "***", "2 ** 3 ** 4", "**sem par", "`sem par", "``duplo``", "****",
    "> citação", "| a | b |\n|---|---|", "---", "- - -", "#sem espaço", "####### sete", "-5 graus", "    - código recuado",
    "em\n2026. Depois", "```\n# não é título\n**nem negrito**\n```",
    '<script>const s = "**valor**";</script>', "<script>\n# a\n\n- `b`\n</script>", "<b><b>x</b> **y**</b>", '<i title=">**x**">',
    "<!--\n\n# a\n-->", "[**manual**](docs/guia(v2))", "![**manual**](docs/guia(v2))", "[![**a**](b)](c)",
    "~~~~\n# exemplo\n~~~~", "````\n# exemplo\n```\n**a**\n````", "~~~\n# exemplo\n~~~~", "```\n# exemplo\n````",
  ])("deixa %j como texto", (literal) => {
    expect(parseMarkdown(literal)).toEqual([p(text(literal))]);
  });

  it("o ** sem par volta a ser texto sem perder o código de depois", () => {
    expect(parseSpans("a **b `c` d")).toEqual([text("a **b "), code("c"), text(" d")]);
  });

  it("volta a formatar depois do link e do HTML, e a tag sem fecho ou entre crases não prende o resto", () => {
    expect(parseSpans("[a](b(c)) **d** <i>**e**</i> **f**")).toEqual([
      text("[a](b(c)) "), strong(text("d")), text(" <i>**e**</i> "), strong(text("f")),
    ]);
    expect(parseSpans("<i>`</i> **a** `b`")).toEqual([text("<i>`</i> "), strong(text("a")), text(" "), code("b")]);
    expect(parseSpans("<id> **a** [b] **c**")).toEqual([text("<id> "), strong(text("a")), text(" [b] "), strong(text("c"))]);
    expect(parseMarkdown("use `<b>`\n\n# Título\n\n`</b>`")).toEqual([
      p(text("use "), code("<b>")), { kind: "heading", level: 1, spans: [text("Título")] }, p(code("</b>")),
    ]);
    expect(parseMarkdown("- <b>\n# a\n</b>\n- c")).toEqual([list([p(text("<b>\n# a\n</b>"))], [p(text("c"))])]);
  });

  it("um texto vazio não tem blocos, e as listas muito fundas param sem estourar", () => {
    expect(parseMarkdown("")).toEqual([]);
    expect(parseMarkdown(" \n\n")).toEqual([]);
    expect(JSON.stringify(parseMarkdown("- + ".repeat(5000) + "x"))).toContain("x");
  });
});
