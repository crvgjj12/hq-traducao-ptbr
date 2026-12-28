---
name: hq-traducao-ptbr
description: Traduz HQs (comics, mangás, manhwas e quadrinhos europeus) para português brasileiro natural com qualidade editorial. Extrai páginas na resolução nativa, mapeia balões por ID com transcrição visual (sem confiar cegamente em OCR), cria ficha da obra e glossário fixo, aplica revisão independente (opcionalmente via APIs gratuitas do llm-router), limpa o texto original até o contorno sem apagar traço ou efeitos sonoros, e renderiza PT-BR com altura de maiúsculas uniforme, entrelinha segura para acentos, eixo central único, negrito itálico e aspas duplas curvas.
---

# Tradução de HQs para Português Brasileiro (`hq-traducao-ptbr`)

Esta skill transforma PDFs/imagens de quadrinhos em edições traduzidas para **PT-BR falado natural**, com acabamento de gibi profissional.

## Três regras acima de todas
1. **Nunca traduza uma palavra que você não leu na imagem.** OCR erra letras parecidas em fontes de quadrinhos (ex.: `U` lido como `L` ou `LI` → `YOUR` vira `YOLR`, `TOUGH ONE` vira `TOLGHONE`). Sempre transcreva olhando o recorte ampliado.
2. **Cada balão recebe exatamente uma tradução por ID.** Balões ligados são lidos juntos para contexto, mas escritos separadamente. Nunca misture, pule, imprima OCR bruto ou deixe balão vazio.
3. **Português brasileiro natural, falado em voz alta.** Esconda o original e leia só o português: se soar traduzido ou depender do inglês para fazer sentido, reescreva a ideia do zero.

## Fluxo obrigatório (com travas de qualidade)

1. **Extrair na resolução nativa (`scripts/extract_pages.py`).**
   - Nunca reduza as páginas (ex.: `1988 × 3056 px`, sem margens brancas).
   - Gere grades com coordenadas (`pXX_grid.jpg`) e detecte balões candidatos.
2. **Preencher a Ficha da Obra (`references/ficha-template.md`).**
   - Defina tom, personagens (gênero, voz, exemplo), relações, glossário fixo, nomes oficiais no Brasil, política de efeitos sonoros, piadas longas e letras traiçoeiras da fonte.
3. **Transcrever olhando a imagem (nunca às cegas).**
   - Dê ID a cada balão (`p09_b01`), narração (`p10_n01`), placa (`p13_s01`), crédito (`p05_c01`), cartas (`p23_l01`) e efeito sonoro (`p09_e01`).
   - Inclua balões cortados na borda do quadro e identifique **quem fala** (seguindo o rabicho) e **todas as palavras com ênfase em negrito itálico**.
   - Se algo estiver ilegível, marque `confianca <= 3` e `nota: "REVISAR"`.
4. **Traduzir a página inteira e devolver por ID em JSON.**
   - Consulte `references/guia-traducao-hq-ptbr.md` (sintaxe brasileira, concordância, regência, expressões, interjeições).
   - Use **`“ ”` (aspas duplas curvas)**, nunca aspas simples.
   - Forneça sempre `traducao` e `traducao_curta` (mantendo piadas, negações e termos do glossário).
5. **Revisão independente (opcionalmente via APIs gratuitas do `llm-router`).**
   - Esta skill **funciona 100% sozinha** usando apenas o modelo principal do agente.
   - Porém, usar um **segundo modelo revisor gratuito** (ex.: Groq Llama 3.3 70B / GPT-OSS 120B ou Cloudflare Workers AI — veja `.env.example`) acelera muito a checagem de sintaxe, gênero, glossário e negações sem gastar cota do modelo principal.
6. **Gate de aprovação de 3 páginas.**
   - Antes de traduzir a edição inteira, entregue 3 páginas representativas (muito diálogo, ação e letras difíceis) + Ficha + JSON + lista com `confianca <= 3`.
7. **Renderizar na resolução nativa (`scripts/render_hq.py`).**
   - **Altura das maiúsculas:** alvo **22 px** (faixa **20–23 px**). Se não couber, encurte a frase (`traducao_curta`) antes de reduzir a letra.
   - **Entrelinha:** medida diretamente com `ÃÁÊÇÉÓÚG`, garantindo folga real (`≥ 3–4 px`) para nenhum acento encostar na linha de cima.
   - **Ênfase:** negrito itálico (`comicz.ttf` ou equivalente) em **todas** as palavras destacadas no original.
   - **Eixo vertical único:** todas as linhas de um balão centralizadas exatamente no mesmo `anchor_x`.
   - **Limpeza até o contorno:** apaga o texto original, halos de anti-aliasing e pontos/riscos isolados no interior, preservando contorno preto, rabichos e efeitos sonoros desenhados.
8. **QA automático e visual (`scripts/qa_reocr.py`).**
   - Rode re-OCR nas páginas **renderizadas** para detectar qualquer sobra no idioma original fora do glossário e dos efeitos sonoros.
   - Inspecione visualmente as comparações lado a lado (Original × PT-BR) — especialmente balões duplos, bordas e placas.
   - Só conclua após passar em `references/checklist-qa.md`.

## Scripts inclusos
- `scripts/extract_pages.py` — extrai PDF em resolução nativa + gera grades rotuladas (`pXX_grid.jpg`) e lista caixas candidatas de balões.
- `scripts/render_hq.py` — limpa balões preservando o contorno e renderiza o JSON em PDF sem margens brancas (com suporte a ênfase inline, aspas curvas, eixo único e entrelinha calibrada).
- `scripts/qa_reocr.py` — audita páginas renderizadas via RapidOCR buscando sobras em inglês.

## Lições aprendidas (erros reais já eliminados)
1. **Nunca limite a limpeza à `caixa` manual.** Se a caixa errar 8 px em uma borda, sobram cacos de letra (`T`, `WI`, `I LOVE`, `...AND YOU`, `YEARS AGO...`). `render_hq.py` agora **auto-expande da semente até o contorno preto real (+72 px)** para apagar 100% parede a parede, mantendo `place_mask` restrita ao lóbulo individual.
2. **Em balões duplos/triplos, separe os lóbulos sem sobreposição.** Nunca deixe duas `caixa` invadirem uma à outra — o texto de um lóbulo pode encostar ou invadir o vizinho.
3. **Em balões com rabicho horizontal longo, exclua o rabicho da `caixa` de posicionamento.** O rabicho puxa o centroide e joga o texto para cima da borda oposta.
4. **Não confie só em `qa_reocr.py` para garantir limpeza.** RapidOCR ignora cacos de 1–2 letras e pontas de letras cortadas. Por isso, **sempre** rode o **gate matemático de interior limpo** antes de desenhar PT-BR e monte uma **folha de contato ampliada** com os balões duplos, bordas e narrações para inspeção visual!
5. **Fallback de texto nunca usa o centro cru da `caixa`.** Sempre use o pico real do `cv2.distanceTransform` do interior do balão (e confirme se a `caixa` engloba o oval inteiro para não deslocar o centro!).
6. **Proibido apagar texto com retângulos (“efeito Paint”).** Em balões curvos ou coloridos (borda azul/vermelha/cinza), nunca faça `sub[y1:y2, x1:x2] = bg` nem `morphologyEx(CLOSE)` que come o contorno ondulado. Apague **somente os componentes conectados pequenos de letras** que **não tocam a borda externa** — o contorno fica 100% intacto!
7. **Cheque colisões entre balões empilhados.** Em balões duplos verticais (ex.: duas falas coladas em cima/embaixo), divida as `caixa` exatamente na cintura estreita para nenhum texto encostar no outro.
8. **Nunca centralize pelo meio do bounding box em balões com rabicho.** O rabicho vertical desloca `(y1+y2)/2` para baixo e joga o texto em cima da borda — use sempre o pico de `cv2.distanceTransform` do interior do balão!
9. **Renderize sempre em duas etapas (Pass 1: limpar tudo → Pass 2: desenhar tudo).** Em caixas ou lóbulos vizinhos que se tocam (ex.: balões rosas/caixas de robô com `pad=24`), limpar e desenhar no mesmo loop faz a limpeza do segundo balão **apagar letras do texto PT-BR recém-desenhado no primeiro**. Limpe todas as áreas da página primeiro; só depois desenhe todos os textos.
10. **Use `pad=24` nos limpadores de glifos coloridos/escuros.** Com `pad=0`, letras perto da borda da `caixa` parecem tocar a borda externa da imagem recortada (`touches=True`) e não são apagadas, deixando sobras (`IT`, `Y`, `HE/96`). Com margem de 24 px, só os elementos realmente externos ficam de fora.
11. **Iguale a ocupação visual do balão original.** Se o texto em PT-BR for mais curto que o original em inglês, suba levemente o tamanho da fonte (até preencher o balão com equilíbrio e respiro natural); se for mais longo, quebre em formato oval/diamante e ajuste a fonte para baixo dentro da faixa legível (em vez de deixar um bloco minúsculo boiando ou encostando na borda).
12. **Nunca permita fallback silencioso de 1 linha sem quebra.** Se o encaixe automático falhar (ex.: `caixa` deslocada do oval real), **sempre** registre `[FALLBACK]` no log e corrija a `caixa` — um fallback em linha única joga a fala direto para fora do balão (ex.: `"EU SOU GROOT."` no fundo).
13. **Em caixas escuras de borda fina (robôs/HUDs), nunca use `MORPH_CLOSE` ou `drawContours`.** Fechar pixels escuros atravessa a borda colorida de 2 px e pinta manchas pretas sobre o cabelo/arte do personagem (“efeito Paint”). Trave a cor da borda (`is_lime`, `is_red` etc.) como barreira intransponível e apague **somente os glifos pequenos desconectados** cercados pelo interior escuro.
14. **Trave o posicionamento horizontal e vertical em `centro: [cx, cy]` validado visualmente.** Em vez de depender apenas do pico de `distanceTransform` (que pode derivar em ovais inclinados ou retângulos largos), grave no JSON o **`centro: [cx, cy]`** real do oval (excluindo o rabicho) e quebre/escale o texto **simetricamente ao redor desse ponto** — zera falas descentralizadas e elimina `[FALLBACK]` já na primeira renderização!
15. **Valide cada linha matematicamente contra o contorno real (`distanceTransform`), nunca contra um retângulo.** Em um oval, a 1ª e a última linha têm largura útil bem menor que o meio. Só aceite um layout/fonte se **todos os cantos e pontos médios de cada linha** tiverem `dist[y, x] >= margin` (`10 → 7 → 5 px` do contorno preto real). Assim é matematicamente impossível qualquer letra comer ou atravessar a borda curva!
16. **Classifique cada balão pelo tipo antes de limpar e letreirar (9 regras de ouro).**
    - Identifique o tipo: **fala normal**, **grito** (explosão/borda pontuda), **rádio/eletrônico** (tracejada/serrilhada/rabicho em raio), **sussurro** (pontilhada), **pensamento** (nuvem), **recordatório** (caixa retangular) e **onomatopeia solta**.
    - **Nunca use `TELEA` sobre interiores brancos tocando contornos pretos** — isso mistura a sombra preta das letras vermelhas e gera nuvens cinzas borradas! Substitua explosões e ovais especiais por **vetores 2× *supersampled* anti-serrilhados** (`draw_comic_starburst_aa` / `draw_vector_yellow_oval`), limpando apenas resquícios finos externos com `INPAINT_NS` (`dil_k=7, r=4`).
    - Em **recordatórios creme/coloridos com gradiente**, interpole a cor **linha a linha a partir das margens limpas** (com `pl=14, pt=10, pr=10, pb=10` protegendo a borda fina de 2–3 px) para eliminar qualquer halo branco fantasma.
    - Em **títulos sobre arte escura**, aplique uma faixa charcoal suave (*feathered*, `alpha≈0.96`) para zero fantasma do título original.
    - Em **textos brancos sobre parede/arte texturizada** (ex.: datas sem caixa), apague apenas os pixels brancos com `TELEA` — nunca pinte um retângulo cinza por cima.
    - **Fala interrompida usa sempre travessão `—` (`ARMADI—`), nunca dois hífens `--`.** Gaguejo usa hífen simples (`B-BUCKY`).
    - **Hierarquia fiel:** cor/contorno/negrito apenas nas palavras destacadas no original; gritos usam fonte mais pesada/maior sem alterar a cor do resto.
    - **Onomatopeias desenhadas integradas à arte:** prefira preservar o original com tradução discreta ao lado; se redesenhar, mantenha perspectiva, cor e contorno.
    - **Balões originalmente vazios (regra 10):** **sempre preencha** com uma fala curta, genérica e segura que faça sentido com a cena e o desenho (identifique quem fala pelo rabicho, observe ação/expressão e quadros vizinhos). Mantenha o tom do personagem e use **a mesma fonte e tamanho dos outros balões da página** (ex.: `"SEGURA ELE!"`, `"ESPERA!"`, `"CUIDADO!"`), sem acrescentar fatos novos à história. Em balões **com texto no original**, nunca invente: se não conseguir ler, marque para revisão (`confianca <= 3`).
    - **Onomatopeias e gritos sem balão (regra 11):** **nunca crie balão nem fundo branco novo**. Apague só as letras originais, reconstrua a arte por baixo e escreva a tradução no mesmo lugar, com a mesma cor, contorno, inclinação, perspectiva e tamanho, ocupando a mesma área.
    - **Reconstrução de fundo (regra 12):** ao apagar texto fora de balão branco, refaça o desenho e as cores que estavam atrás (linhas, objetos, degradês). Mancha lisa, cinza ou borrada é erro; se não for possível reconstruir bem, mantenha o original e coloque a tradução pequena ao lado.
    - **Fidelidade tipográfica por tipo de texto (regra 13):** recordatório com máquina de escrever continua com fonte de máquina de escrever (respeitando maiúsculas/minúsculas como no original); títulos e créditos estilizados (ex.: *"To Be Continued..."*) usam fonte semelhante à original.
    - **Tamanho mínimo (regra 14):** o texto traduzido **nunca** deve ficar menor que **80%** do tamanho do texto original no mesmo balão; se não couber, encurte a frase (`traducao_curta`).
    - **Comparação final obrigatória (regra 15):** gere recorte lado a lado (`ORIG × REND`) de cada balão alterado e confira: mesma forma de balão, nada novo adicionado, nada da arte apagado, nenhum resto de borrão.
17. **Caixas de narração/legenda: ache a borda real pela largura/altura inteira e apague com margem de 4 px.** Se o ajuste da caixa procurar a linha preta só numa faixa central (`±40 px`), uma linha de texto densa pode ser confundida com a borda e a caixa encolhe, deixando a última linha inglesa intacta embaixo do PT. Procure a borda pela fração de pixels escuros em **toda a extensão** da caixa (`>= 0.8`), use `pad=60`, e depois limpe com `pl=pt=pr=pb=4` (não 14 px, que deixa cacos nas margens). `qa_reocr.py` pode não acusar sobras fracas: confira sempre o recorte `ORIG × REND` da caixa inteira.

18. **Escopo da edição: capa original, editorial redesenhada do zero, promo/scanlator fora do PDF.** Defina na ficha o que entra: capa (arte original intacta), página editorial de recap/título/créditos (quando o scan é ruim, refazer a página limpa com `render_p02`/`P02_ENABLED` em vez de limpar balão a balão; essa página fica fora dos 4 lotes), páginas de história (pipeline normal) e páginas de promo da edição seguinte/teaser de scanlator (excluir do PDF final, nunca apagar os originais). Rodapé de scanlator que caia em página de história é coberto por faixa (`FOOTER_COVER` por página), não OCR-izado. Só o preview/render local vem antes da aprovação do usuário: nada vai ao Drive antes de aprovado.
19. **Textos diegéticos ficam em inglês de propósito; TBC e SFX têm tratamento próprio.** Só `fala`, `grito`, `sussurro`, `radio`, `pensamento` e `narracao` passam pelo redesenho padrão. Manchetes de jornal (`DAILY BUGLE`), placas, letreiros, capas de revista na arte, enciclopédias e inscrições em monumentos (ex.: Lincoln Memorial) ficam como na arte original — registre no JSON como `letreiro`/`placa` para contexto e QA, mas não redesenhe. SFX/onomatopeias desenhadas só são redesenhados quando vale vetorialmente; senão entram em `SKIP_IDS`. Balões com glifos alienígenas/onomatopeias estilizadas também são skip (não confundir com balão vazio, que é sempre preenchido). `To Be Continued...` não é fala: é `sfx`/rodapé com handler próprio (texto branco com contorno, fonte pesada, caixa cobrindo só o texto, sem cobrir estrela/escultura/arte). Notas de campo e backlog em `references/observacoes-cap2-cap3.md`.

## Escala sem perder qualidade (4 lotes em paralelo)
Para edições longas (20+ páginas), **não faça tudo em uma única passada sequencial** (o rigor tende a cair nas páginas finais). Divida em **4 lotes paralelos** (~5–6 páginas por subagente) — cada um responsável por transcrição visual em **MAIÚSCULAS**, `caixa` cobrindo 100% do texto inglês, `centro: [cx, cy]` validado em overlay e inspeção ampliada do seu trecho:
- **Lote A:** abertura, créditos e primeiras páginas (ex.: p. 1–6)
- **Lote B:** primeiro miolo (ex.: p. 7–12)
- **Lote C:** segundo miolo (ex.: p. 13–17)
- **Lote D:** clímax, encerramento (`FIM`) e cartas (ex.: p. 18–fim)
Combine com o **`llm-router`** (opcional, APIs gratuitas em `.env.example`) para tradução/revisão independente e consistência de glossário entre os 4 lotes antes de renderizar com zero `[FALLBACK]` e zero `[SUJO]`.

## APIs gratuitas (opcionais via `llm-router`)
Veja [`.env.example`](.env.example) e [`README.md`](README.md). Nenhuma API externa é obrigatória para usar a skill: ela funciona de ponta a ponta apenas com a visão do próprio agente + Python local (`pymupdf`, `opencv-python-headless`, `pillow`, `rapidocr-onnxruntime`). Configurar provedores gratuitos (Groq, Cloudflare Workers AI, OpenRouter, Google AI Studio, NVIDIA NIM ou Ollama local) ajuda a delegar a **segunda revisão** e auditorias de consistência em lote, economizando tokens e tempo.
