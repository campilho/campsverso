# Os pedidos do ensaio das mãos

Um pedido de cada harness, gravado pelo ensaio (`make ensaio-maos`, ADR-0095) diante do modelo falso, sem os textos longos: as instruções, as descrições e a conversa viram `…`, e a forma fica.

O teste da alfândega (`libs/adapters/tests/test_hands_customs.py`) confere que cada um passa inteiro. A cada troca de versão de um harness, o ensaio roda de novo: se o pedido mudar, o `pedido.json` da pasta do ensaio substitui o daqui.

- `pedido-claude_code.json`: o Claude Code do SDK fixado no `uv.lock`, na língua da Anthropic.
- `pedido-codex.json`: o Codex 0.171.0 do `make tools-maos`, na língua da OpenAI (a Responses API), no modo código.
- `pedido-antigravity.json`: o Antigravity 1.5.14 do `make tools-maos`, no computador do dev (`make ensaio-maos SO=antigravity COMPUTADOR=1`, 29/nov), na língua do Gemini, com o `call_mcp_tool` dos robôs.
