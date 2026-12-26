# Roteiro de carrosséis — otalogia

Guia de temas para a rotina de carrosséis. Cada linha vira um `carrossel.json` no motor `motor/` (submódulo carrossel-engine; ver `motor/carrossel.schema.md`; tema da marca em `design-system/tema/`; render: `python ../../motor/render.py carrossel.json png --tema ../../design-system/tema`, a partir da pasta do carrossel). Atualizar a seção "Já publicados/produzidos" a cada carrossel novo, para não repetir tema nem pose do T1b.

Atualizado em 2026-10-09.

## Regras fixas de produção

- **Temas: siga o `TEMAS.md`.** Só tecnologia, com IA e marketing com IA no centro. Nada de negócios.
- Cadência: 3 carrosséis por semana (qua, sex, sáb), dentro do plano de 3 carrosséis + 2 Reels.
- Copy escrita com a skill `marketing-skills:copywriting` e revisada com `humanizer:humanizer` (slides e legenda).
- Hook de no máximo 10 palavras. Uma ideia por slide, virada no meio, CTA de palavra-comentário.
- Arco: capa T1b com o Luiz → slide 2 com foto do Luiz → miolo alternando papel (T2/T2c) e ink (T3) → CTA (T4 com foto escurecida 70%).
- 3 imagens por carrossel no Higgsfield `soul_2` com o Soul "Luiz ota": capa, slide 2 e CTA, todas com o mesmo color grading (sombras ink, luz laranja), sempre sem texto. Nenhuma imagem sem o Luiz. Luiz sempre vestido (camiseta ou camisa): todo prompt leva `wearing a plain dark t-shirt, fully clothed`. Foto sem camisa é descartada, nunca entra no render. Cabelo do Luiz sempre curto e texturizado, laterais baixas, sem dread nem cabelo comprido: todo prompt leva `short dark textured hair, tapered sides, no dreadlocks, no long hair`. Enquadramento fechado (busto, rosto grande) para o Soul manter a semelhança; foto em que não parece ele é descartada.
- T1b: personagem @luizota, gerado no Soul 2.0 (`soul_2` + Soul "Luiz ota"), capa e CTA com estéticas diferentes do banco `design-system/esteticas-editoriais.md`. Pose e cenário sempre diferentes do carrossel anterior: olho de peixe de cima, mão vindo pra câmera, estúdio de fundo liso colorido, objeto surreal. O texto fica atrás do recorte.
- Todo carrossel com o Luiz (@luizota) na capa, no slide 2 e no CTA (regra de 2026-11-09: melhores resultados). Alternar T1b e Referência com capa T1b; o modelo de capa com imagem de hook sem o Luiz foi eliminado.
- Pilares no mês: Descoberta, Autoridade, Identificação, Opinião e Conversão (Conversão no máximo 10% do feed).

## Já produzidos

| # | Pasta | Série | Hook | Capa | Pilar | CTA | Fila | Status |
|---|---|---|---|---|---|---|---|---|
| 1 | site-invisivel | Diagnóstico | Seu site não é feio. Ele é *invisível*. | T1 (deserto, figura com notebook) | Descoberta | SITE | — | aprovado |
| 2 | mesma-pergunta | Planta | A mesma pergunta *o dia inteiro*. | T1b (olho de peixe, celulares pendurados) | Autoridade | WHATS | — | aprovado |
| 3 | antes-e-depois-post | Antes e Depois | Esse post tinha tudo. Menos um motivo pra *parar*. | T1b (E1 olho de peixe, caneca laranja) | Autoridade | REFAZ | 3 | aprovado |
| 4 | ia-sem-hype | IA sem hype | Todo mundo usa IA. Pouca gente sabe *cortar*. | T1 | Opinião | EDITAR | 4 | aprovado |
| 5 | custo-real | Custo Real | Quanto custa parar de responder *na mão*? | T1 | Autoridade | CUSTO | 5 | aprovado |
| 6 | planta-pedido | Planta | Quantas mãos seu pedido passa até *sair*? | T1b (spray desenhando setas) | Descoberta | PLANTA | 6 | aprovado |
| 7 | vitrine-esquecida | Diagnóstico | A vitrine que você esqueceu *aberta*. | T1 | Descoberta | GOOGLE | 7 | aprovado |
| 8 | ia-nao-faz-isso | IA não faz isso | A IA acertou tudo. E ficou *sem graça*. | T1b (câmera antiga) | Opinião | OLHO | 8 | aprovado |
| 9 | do-zero-ao-ar | Do Zero ao Ar | Um site no ar em um dia. Dá, com *limite*. | T1 | Autoridade | SITE | 9 | aprovado |
| 10 | preciso-de-site | Pergunta do Dono | Preciso de *site*? | T1b (E11 telefone de fio) | Identificação | DUVIDA | 10 | aprovado |
| 11 | tarde-por-semana | Custo Real | Isso pode estar te custando uma tarde por *semana*. | T1 (mesa sozinha no salar, areia escorrendo) | Identificação | TEMPO | 11 | aprovado |
| 12 | logo-sistema | Antes e Depois | O logo é a menor parte da sua *marca*. | T1b (carimbo em branco pra lente, fundo creme) | Autoridade | MARCA | 12 | aprovado |
| 18 | react-awwwards | Referência | Nenhum site de prêmio nasce do *zero*. | T1 (salão escuro com esculturas de luz) + 5 T5 (React Bits, Aceternity UI, Magic UI, Motion, GSAP) | Autoridade | REACT | 13 | aprovado |
| 15 | postar-todo-dia | Pergunta do Dono | Preciso postar todo *dia*? | T1b (E8 jornal em branco, fundo marinho com pincelada laranja) | Identificação | POSTAR | 14 | aprovado |
| 14 | desiste-antes | Diagnóstico | Seu cliente *desiste* antes de te chamar. | T1 (escada até porta acesa, figura de costas) + 3 T5 (Linktree, modelos de bio, Zapier) | Descoberta | LINK | 15 | rascunho |
| 16 | prompt-briefing | IA sem hype | A IA não sabe o que você *quer*. | T1 (megafone de pedra num cânion, figura na beirada) | Opinião | BRIEFING | 16 | rascunho |
| 17 | agenda-caderno | Planta | O cliente voltaria. Só faltou *lembrar*. | T1b (E3 miniatura sobre agenda gigante em branco; sem recorte, fica como T1) | Autoridade | AGENDA | 17 | rascunho |
| 19 | teste-do-site | Referência | Dá pra testar seu site de graça. | T1 (figura erguendo cronômetro no salar) + 3 T5 (PageSpeed Insights, Search Console, Perfil da Empresa) | Autoridade | TESTE | 18 | rascunho |
| 20 | site-nao-conserta | Diagnóstico | Site novo não conserta um negócio *bagunçado*. | T1 (porta laranja sozinha diante de pilha de caixas e papéis, figura pequena) | Opinião | ORGANIZA | 19 | rascunho |
| 21 | instagram-buscador | Pergunta do Dono | Seu cliente te acha *buscando*? | T1b (E1 + lupa em branco, fisheye em creme; CTA: mão no ouvido, estúdio marinho) | Descoberta | BUSCA | 21 | rascunho |
| 22 | direct-fora-do-horario | Planta | Seu Direct responde às 23h. *Você* não. | Referência: T1 (celular gigante aceso numa praça à noite) + 3 T5 (WhatsApp Business, Instagram, Chatfuel) | Autoridade | DIRECT | 22 | rascunho |
| 23 | post-de-ia | IA sem hype | Todo mundo reconhece post de *IA*. | T1b (estúdio marinho, leque de cartões em branco; CTA: foto instantânea em branco ao lado do rosto) | Opinião | HUMANO | 23 | rascunho |
| 24 | ia-do-whatsapp | Planta | O WhatsApp Business já tem IA. Calma antes de *ligar*. | Referência: T1 (celular antigo gigante aceso sobre mesa de madeira) + 2 T5 (WhatsApp Business, Forbes Brasil) | Autoridade | CATALOGO | 24 | rascunho |
| 25 | black-friday-whatsapp | Planta | A Black Friday trava no seu *WhatsApp*. | T1 (fila de silhuetas saindo de celular gigante numa rua deserta ao entardecer) | Descoberta | BLACK | 25 | rascunho |
| 26 | bastidor-site-aidealab | Antes e Depois | O site da minha agência e o que ninguém *vê*. | T1b (segurando moldura de quadro vazia, busto, fundo creme com luz laranja; sem recorte, fica como T1; CTA: espiando atrás de cortina de palco) | Autoridade | BASTIDOR | 26 | rascunho |
| 27 | balcao-whatsapp | Planta | Cliente no balcão? Manda pro *WhatsApp*. | Referência: T1 (celular gigante aceso atrás de balcão de loja à noite) + 3 T5 (Clique para conversa, WhatsApp Business, Google Perfil da Empresa) | Descoberta | BALCAO | 27 | rascunho |
| 28 | preco-some | Pergunta do Dono | O cliente pergunta o preço e *some*. | T1 (etiqueta de preço gigante em branco num salar ao pôr do sol, figura se afastando) | Identificação | PRECO | 28 | rascunho |
| 29 | bio-responde | Pergunta do Dono | Sua bio responde o que o cliente *pergunta*? | T1b (busto segurando balão de fala em branco, fundo marinho com luz laranja; sem recorte, fica como T1; CTA: apontando pra lente, busto, fundo marinho) | Identificação | BIO | 29 | rascunho |
| 30 | resposta-pronta | Planta | A mesma resposta *salva*. | Referência: T1 (figura carimbando faixa de papel infinita num salar ao pôr do sol) + 2 T5 (WhatsApp Business, Zenvia) | Autoridade | PRONTA | 30 | rascunho |
| 31 | cliente-nao-sabe | Pergunta do Dono | Seu cliente não sabe o que *perguntar*. | T1 (placa de pedra com setas em branco num salar ao pôr do sol, figura de costas na base) | Descoberta | MENU | 31 | rascunho |
| 32 | quem-atende | Pergunta do Dono | Seu cliente quer ver *quem* atende. | T1b (sem recorte, fica como T1; atravessando buraco rasgado em parede de papel creme, fundo marinho; slide 2 com o Luiz escondendo o rosto atrás de celular em branco; CTA: acenando pra câmera, peito pra cima, estúdio marinho) | Identificação | ROSTO | 32 | rascunho |
| 33 | bf-negocio-pequeno | Referência | Black Friday é pra negócio pequeno? Sim, com *critério*. | Referência: T1 (Luiz segurando sacola de papel em branco, busto, fundo marinho com luz laranja; sem recorte, fica como T1; slide 2: Luiz atrás de balcão à noite com o celular; CTA: joinha, peito pra cima, fundo creme) + 3 T5 (Sebrae, WhatsApp Business, Google Perfil da Empresa) | Identificação | PREPARO | 33 | rascunho |
| 34 | desconto-conta | Custo Real | Antes do desconto, faça a *conta*. | T1b (sem recorte, fica como T1; Luiz segurando etiqueta de preço em branco, busto, fundo creme com luz laranja; slide 2: Luiz sentado sobre pilha de caixas; CTA: braços cruzados, peito pra cima, fundo marinho) | Autoridade | MARGEM | 34 | rascunho |
| 35 | avaliacao-google | Diagnóstico | Avaliação no Google responde ou *some*? | Referência: T1 (Luiz segurando estrela de papel laranja em branco, busto, fundo marinho; sem recorte, fica como T1; slide 2: Luiz cansado atrás do balcão à noite com o celular; CTA: mão no peito sorrindo, peito pra cima, fundo creme) + 3 T5 (Google Perfil da Empresa, Gerenciar avaliações, Link ou QR code) | Descoberta | AVALIA | 35 | rascunho |
| 36 | rotulo-ia | IA sem hype | Post com IA *sem rótulo* sai das recomendações. | P1 (foto real no lago, casaco bege) | Descoberta | SIM ou NÃO | 4 | rascunho |
| 37 | site-cara-de-ia | IA sem hype | Teu site tem *cara de IA*? | P1 (foto real 20261016_181555.jpg, montanha, casaco preto) | Autoridade | DE 1 A 4 (Refero, DESIGN.md, frontend-design, Impeccable) | 5 | rascunho |
| 38 | concorrente-com-ia | IA sem hype | A IA da Meta lê o *Instagram* do concorrente. | P1 (foto real de perfil contra o céu azul, casaco bege) | Descoberta | MANDA PRA 1 PESSOA | 6 | rascunho |

Poses de T1b já usadas: segurando estrela de papel laranja em branco, busto (#35); cansado atrás do balcão com o celular (slide 2 #35); mão no peito sorrindo, peito pra cima, creme (CTA #35); segurando etiqueta de preço em branco, busto (#34); sentado sobre pilha de caixas, mão na testa (slide 2 #34); braços cruzados sorrindo, peito pra cima, marinho (CTA #34); segurando sacola de papel em branco, busto (#33); joinha, peito pra cima, creme (CTA #33); atravessando buraco rasgado em parede de papel, busto (#32); celular em branco na frente do rosto, busto em creme (slide 2 #32); acenando pra câmera, peito pra cima, marinho (CTA #32); segurando balão de fala em branco, busto (#29); apontando pra lente, busto em marinho (CTA #29); segurando moldura vazia, busto (#26); espiando atrás da cortina de palco, busto (CTA #26); leque de cartões em branco, estúdio marinho (#23); foto instantânea em branco ao lado do rosto, busto (CTA #23); olho de peixe com lupa em branco no olho (#21); mão em concha atrás da orelha, busto (CTA #21); olho de peixe de cima com celulares (#2); mão estendida pra câmera, agachado (CTA #2); olho de peixe com caneca laranja (#3); cadeira flutuando sobre névoa (CTA #3); spray desenhando setas (#6); sentado na beira da laje, E6 (CTA #6); câmera antiga de frente (#8); sentado em laje flutuante com câmera (CTA #8); telefone de fio, E11 (#10); banqueta em estúdio marinho, E7 (CTA #10); miniatura sobre agenda gigante, E3 (#17); segurando folha em branco, busto (CTA #17); lendo jornal em branco com mala, E8 (#15); atrás do quadro-negro em branco com giz, E12 (CTA #15); carimbo em branco pra lente, contra-plongée em creme (#12); varal com cartelas de cor contra céu azul, E9 (CTA #12). Banco de estéticas: `design-system/esteticas-editoriais.md`.

## Próximos (backlog, em ordem)

| # | Série | Tema | Hook sugerido | Capa | Pilar | CTA |
|---|---|---|---|---|---|---|
| 13 | Case aidealab | Antes e depois de um cliente aidealab | O que mudou quando o site *começou a vender*. | T1b | Conversão | AIDEALAB |

Os #24 a #26 vêm do roteiro `roteiros/2026-10-26-semana.md` (copy completa lá). Os #21 a #23 vieram da pesquisa de 2026-10-08 (`pesquisa/instagram/analise-e-plano.md`). O calendário de 12/out a 8/nov também está lá.

Notas:
- Os hooks do backlog são ponto de partida e passam pela copywriting + humanizer antes de virar slide.
- Números citados em slide (prazo, custo, tempo) precisam vir de caso real ou ser marcados como exemplo. Nada de estatística inventada.
- O #13 depende de um case com autorização do cliente.
