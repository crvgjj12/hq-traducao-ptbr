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

## Escala sem perder qualidade (4 lotes em paralelo)
Para edições longas (20+ páginas), **não faça tudo em uma única passada sequencial** (o rigor tende a cair nas páginas finais). Divida em **4 lotes paralelos** (~5–6 páginas por subagente) — cada um responsável por transcrição visual em **MAIÚSCULAS**, `caixa` cobrindo 100% do texto inglês, `centro: [cx, cy]` validado em overlay e inspeção ampliada do seu trecho:
- **Lote A:** abertura, créditos e primeiras páginas (ex.: p. 1–6)
- **Lote B:** primeiro miolo (ex.: p. 7–12)
- **Lote C:** segundo miolo (ex.: p. 13–17)
- **Lote D:** clímax, encerramento (`FIM`) e cartas (ex.: p. 18–fim)
Combine com o **`llm-router`** (opcional, APIs gratuitas em `.env.example`) para tradução/revisão independente e consistência de glossário entre os 4 lotes antes de renderizar com zero `[FALLBACK]` e zero `[SUJO]`.

## APIs gratuitas (opcionais via `llm-router`)
Veja [`.env.example`](.env.example) e [`README.md`](README.md). Nenhuma API externa é obrigatória para usar a skill: ela funciona de ponta a ponta apenas com a visão do próprio agente + Python local (`pymupdf`, `opencv-python-headless`, `pillow`, `rapidocr-onnxruntime`). Configurar provedores gratuitos (Groq, Cloudflare Workers AI, OpenRouter, Google AI Studio, NVIDIA NIM ou Ollama local) ajuda a delegar a **segunda revisão** e auditorias de consistência em lote, economizando tokens e tempo.
