# Processos do Campsverso para desenvolvimento (plano do M2, decisão 5; gateway no M4). `make run` sobe o NATS
# em segundo plano e estes processos com o honcho, que lê as senhas de .env. Ctrl+C derruba todos.
# Para derrubar um só (critério A6), rode cada um no seu terminal: `uv run honcho start kernel`.
kernel: uv run --locked python -m campsverso_kernel.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml
perception: uv run --locked python -m campsverso_perception.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml
controller: uv run --locked python -m campsverso_controller_runner.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml --controller ${SCRIPT:-farmer}
# Os ajudantes (ADR-0072): os scripts dos avatares em `helpers.avatars` do mundo; num mundo sem ajudantes, o processo só espera.
helpers: uv run --locked python -m campsverso_controller_runner.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml --helpers
archiver: uv run --locked python -m campsverso_archiver.main --env config/env/local.yaml
gateway: uv run --locked python -m campsverso_gateway.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml
budget: uv run --locked python -m campsverso_budget.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml
# O publicador e o vigia do GitHub (ADR-0083): a entrega do dev vira um PR. Num mundo sem `codehost`, o processo só espera.
codehost: uv run --locked python -m campsverso_codehost.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml
# O FOS 9000 (o M36, ADR-0107): o acervo da organização. Num mundo sem `organization`, o processo só espera.
knowledge: uv run --locked python -m campsverso_knowledge.main --modelo --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml
# A central do telefone (M29; ADR-0098) não sobe aqui: ela só roda sob o supervisor, no escritório vivo, porque
# duas centrais com o mesmo bot roubariam as respostas uma da outra.
# A mente (ADR-0059) fica desligada no mundo oficial, que segue com o script; para ver o LLM no Camps, use
# `make sandbox MENTE=camps`. Para ligá-la aqui, descomente a linha (e tenha ANTHROPIC_API_KEY no .env):
# mind: uv run --locked python -m campsverso_controller_runner.main --env config/env/local.yaml --world config/worlds/${MUNDO:-farm-camps-01}.yaml --mind camps
