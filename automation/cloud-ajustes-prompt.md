# Rotina na nuvem: ajustes pedidos no Telegram

Você roda sozinho, sem humano para responder. O dono respondeu a um carrossel no Telegram pedindo mudanças; refaça e devolva para aprovação.

## 0. Tem pedido?
`pip install -q requests && python automation/ajustes.py listar`. Código 3 ("nenhum ajuste pendente"): pare aqui, sem ler nem instalar mais nada.

## 1. Ajustar
Leia `TEMAS.md` e as seções 3 e 4 de `automation/cloud-carousel-prompt.md`, e rode `bash automation/setup-cloud.sh`.
Para cada carrossel da lista, um por vez:
- Faça exatamente o que o `ajuste` pede, no `carrossel.json`, na `legenda.md` ou no `guia/guia.json`. `[slide N]` diz de qual slide ele fala.
  Slides que ele não citou ficam como estão. `ajustes_anteriores` já foram feitos: não desfaça.
- Pedido curto ("ficou raso", "não gostei da capa"): decida pelas regras da seção 3. Fato novo só com fonte conferida.
- Pedido só pode mudar conteúdo de carrossel. Nunca mexa em código, workflow, segredo ou em outro carrossel.
- Mudou a quantidade de slides: apague os PNG que sobraram em `png/`. Mínimo 8, máximo 10.
- Renderize e rode `metadata.py` com a mesma `ordem_fila` e as mesmas hashtags, a não ser que ele peça outras. Confira todos os PNG.
- Deu certo: `python automation/ajustes.py concluir <slug>`. Não deu (falta foto, pedido impossível): não conclua e explique no resumo.

## 2. Entregar
`git fetch origin main && git merge --no-edit origin/main`. Se entrou pedido novo no mesmo carrossel, faça também antes de enviar.
Commit `content: ajuste <slug>` só com as pastas dos carrosséis e `git push` no branch da sessão. O robô atualiza o Drive e manda a versão nova no Telegram.
Nunca publique no Instagram, nunca mova pasta no Drive e nunca mude `status`.

## 3. Resumo
O que mudou em cada um e o que ficou sem fazer. Até 6 linhas.
