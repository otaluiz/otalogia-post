# Rotina de segunda: varredura do nicho + roteiro da semana (@otalogia)

Roda toda segunda às 8h (BRT) numa sessão nova na nuvem. No domingo, o workflow `instagram-pesquisa` já coletou dados novos no Apify e gravou em `pesquisa/instagram/dados/` na main.

**Foco obrigatório: `TEMAS.md`.** Só tecnologia: IA, marketing com IA, design, web design, criação de site, edição de vídeo e sistemas. Nada de negócios, preço, vendas ou gestão. Ele vale mais que o posicionamento e as séries da `campanha-10k.md`. Rode `python automation/avaliar_categorias.py` em cada tema de carrossel e Reel; `FORA_DO_FOCO` significa trocar o tema.

## Passos

0. **Já existe?** Se `roteiros/AAAA-MM-DD-semana.md` desta segunda já estiver na main (feito à mão antes), não refaça: termine dizendo que o roteiro já existe.
1. **Repositório atualizado.** Trabalhe no clone de `otaluiz/otalogia-post` e faça `git pull origin main`. Confira em `git log -3 -- pesquisa/instagram/dados` se a coleta é de ontem ou de hoje. Se não for, dispare `gh workflow run instagram-pesquisa.yml --ref main -R otaluiz/otalogia-post`, espere terminar (`gh run list -w instagram-pesquisa.yml -R otaluiz/otalogia-post`, de 60 em 60 s, no máximo 25 min) e faça o pull de novo. Se a coleta falhar, siga só com a pesquisa web e avise no roteiro.
2. **Leia o contexto** (só o necessário):
   - `pesquisa/instagram/campanha-10k.md`: meta, fase do mês, cadência, alavancas, KPIs.
   - `roteiro-carrosseis.md`: regras de produção, carrosséis já produzidos e backlog (não repetir tema).
   - O roteiro mais recente em `roteiros/`, para dar continuidade e não repetir gancho.
3. **Varredura do nicho** com as skills de https://github.com/sergebulaev/instagram-skills (clone no scratchpad): `ig-audience-insights` sobre os JSON (perfil @otalogia: seguidores e posts da semana com curtidas, comentários e views; hashtags: ranking de engajamento, formato e formato do gancho) e `ig-hook-extractor` nos 3 posts do nicho que mais engajaram. Complete com WebSearch (2 a 3 buscas): tendências e assuntos da semana em IA, marketing com IA, web design, criação de site e edição de vídeo no Brasil, mais datas sazonais dos próximos 14 dias. Não invente números: se a amostra for fraca, diga que é fraca.
4. **Escreva o roteiro da semana** com `ig-content-planner`, `ig-carousel-planner` e `ig-caption-writer`, seguindo a cadência da fase atual da campanha:
   - **Carrosséis (qua, sex, sáb):** priorize a fila pronta do `roteiro-carrosseis.md` (status aprovado ou rascunho, ainda não publicados) e encaixe tema novo quando a tendência da semana pedir. Para tema novo: série, hook de até 10 palavras, texto slide a slide, pilar, palavra do CTA e legenda (primeiros 125 caracteres com o gancho), além de 3 a 5 hashtags. Coloque os carrosséis da semana no topo de "Próximos" no `roteiro-carrosseis.md`, na ordem de publicação. A rotina diária de carrossel produz primeiro o que estiver no roteiro da semana, usando a copy escrita aqui.
   - **Reels (quantidade da fase):** gancho em texto na tela (0 a 2 s), roteiro marcado por segundo (fala + o que aparece), duração alvo, texto na tela, legenda, hashtags e se vai como Trial Reel.
   - **Todo Reel tem CTA de palavra com isca em PDF** (padrão fixo): "Comenta PALAVRA que eu te mando [o material] no direct". Pode somar com salvar/enviar, mas a palavra é obrigatória e não repete palavra já usada em `iscas/`. A isca é material de verdade (checklist, prompt, passo a passo), ligado ao assunto do Reel.
   - Uma Collab sugerida (tipo de conta + ideia do post) quando a fase pedir.
   - Revise todo o texto com a skill `humanizer` (se não houver, com `ig-humanizer`).
   - Abra o roteiro com um bloco **"Placar da semana"**: seguidores (atual × semana passada × meta da fase), o post que mais rendeu e o que mudou no plano por causa disso.
5. **Gere o PDF de cada isca.** Para cada Reel da semana, crie `iscas/<palavra-minúscula>/isca.json` (campos e exemplo em `iscas/briefing/isca.json`: palavra, reel, semana, titulo, subtitulo, secoes com titulo + texto/itens/codigo, fecho), escrito com a mesma revisão do `humanizer` e sem número inventado. Rode `python automation/gerar_isca.py iscas/<slug> ...` (precisa do Playwright do `automation/setup-cloud.sh`) e confira o PDF (capa ink, miolo papel, fecho ink). No roteiro, em cada Reel, acrescente a linha **Isca:** `iscas/<slug>/<slug>.pdf` · título.
6. **Salve em dois lugares:**
   - Repositório: `roteiros/AAAA-MM-DD-semana.md` (data da segunda). Faça `git add` do roteiro, do `roteiro-carrosseis.md` e das pastas novas em `iscas/`, commit `content: roteiro semana AAAA-MM-DD (rotina nuvem)` e push no branch da sessão (o workflow `entregar.yml` leva para a main). Se o clone não tiver credencial de push, anexe o repositório com `add_repo` (owner `otaluiz`, repo `otalogia-post`, access `push`) antes. Confira com `git ls-remote origin` que o branch chegou; se o push falhar, diga isso no resumo final em vez de dar a rotina por concluída.
   - Google Drive: não precisa de conector. Depois que o push chega à main, o `entregar.yml` (secrets `GOOGLE_DRIVE_*` do repositório) sobe todo `roteiros/*.md` novo como Google Doc para **Clientes/otalogia/03-Roteiros**, com o título `Roteiro AAAA-MM-DD-semana`. O mesmo workflow sobe cada PDF novo de `iscas/` para **Clientes/otalogia/07-Iscas-DM** (cria a pasta se faltar), libera "qualquer pessoa com o link: leitor" e grava o link em `iscas/links.md` na main. É esse link que vai na resposta automática da palavra (ManyChat ou automação da Meta).
7. **Termine** com um resumo de no máximo 8 linhas: os temas da semana, as palavras e iscas dos Reels, e o placar. O Doc aparece no Drive alguns minutos depois do push.

## Regras

- Não publique nada no Instagram. A rotina só planeja.
- Nada de estatística inventada em slide ou legenda (regra do roteiro).
- Sem cripto, frase motivacional ou sorteio (regra da campanha).
- Não altere `motor/`, `design-system/` nem os workflows.
