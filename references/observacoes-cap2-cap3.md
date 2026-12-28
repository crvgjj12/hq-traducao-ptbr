# Observações de campo — o que generalizar na skill

Notas da produção da edição #2 (aprovada e publicada) e do preparo da edição #3 (pausada antes dos lotes). O objetivo é registrar o que funcionou, o que ainda vive em código local fora da skill e o que vale a pena incorporar.

## 1. Escopo da edição

- **Capa:** manter a arte original; não redesenhar nem digitar por cima.
- **Página editorial (recap + título + créditos):** quando o scan está torto/ruidoso ou traz rodapé de scanlator, refazer a página do zero em folha limpa (`render_p02`, com flag `P02_ENABLED`) em vez de tentar limpar balão a balão. O texto do recap vem da leitura visual da página original e passa pela revisão PT antes de entrar no renderer.
- **Páginas de história:** pipeline normal por ID.
- **Páginas de promo da edição seguinte e página de scanlator/teaser:** excluir do PDF final (Cap 2: p25–p26; Cap 3: p25–p26). Nunca apagar os PDFs originais.
- **Rodapé de scanlator dentro de página de história:** cobrir a faixa inferior com um patch limpo (`FOOTER_COVER` por página, com o y inicial medido na página).
- A página editorial refeita **fica fora dos 4 lotes** de balões: o recap não é balão de história, é conteúdo de página nova.

## 2. Textos diegéticos × textos narrativos

Decisão aprovada no Cap 2 e mantida no Cap 3: só `fala`, `grito`, `sussurro`, `radio`, `pensamento` e `narracao` entram no redesenho padrão.

- **Sinais, manchetes de jornal (`DAILY BUGLE`), capas de revista na arte (`LIFE`), enciclopédias (`WIKIPEDIA`, `PONY`), `BIBLE`, moedas/placas de táxi, placas de museu e inscrições em monumentos** (ex.: Lincoln Memorial) ficam em inglês, como na arte original. Registrar no JSON como `letreiro`/`placa` serve para transcrição, contexto e QA — não para redesenhar.
- **SFX e onomatopeias desenhadas:** só redesenhar quando compensar vetorialmente (mesma cor/contorno/perspectiva). Caso contrário, manter o original e colocar o ID em `SKIP_IDS`.
- **Balões com glifos alienígenas/onomatopeias estilizadas:** skip (`SKIP_IDS`), em vez de preencher com fala genérica — a regra de balão vazio vale para balão de fala, não para glifo decorativo.
- **`render_hq.py`:** hoje só renderiza o que está no JSON; o skip de `letreiro`/`placa`/`sfx` é manual no renderer local. Vale automatizar: `tipo` fora da lista de fala não entra no desenho padrão.

## 3. Encerramento especial (TBC)

- `To Be Continued...` não é fala nem narração: usar `tipo: "sfx"`/`rodape` e um handler dedicado de TBC.
- Texto branco com contorno preto, fonte de quadrinho pesada (`comicz.ttf`/`impact.ttf`), **caixa cobrindo só o texto** — nunca estrela, escultura ou arte ao redor.
- Cap 2: estrela + espelho + `CONTINUA...` (comicz fs 48, stroke 4, centrado). Cap 3: `CONTINUA...` branco no canto inferior esquerdo ao lado da estrela, sobre base escura. O handler precisa aceitar caixa/posição/fonte por edição.
- A inscrição gravada no monumento (Lincoln Memorial) permanece em inglês: é arte diegética, não entra no TBC nem no QA como sobra.

## 4. Validação do JSON antes de renderizar — script sugerido (`scripts/validate_json.py`)

Checklist que foi feito à mão no Cap 2 e deveria virar script:

1. IDs únicos em toda a edição (e por página); toda página do lote tem registros ou justificativa.
2. Chaves obrigatórias por registro: `id`, `tipo`, `original`, `traducao`, `traducao_curta`, `caixa`, `centro`, `confianca`.
3. `tipo` dentro de um enum fixo (`fala`, `grito`, `sussurro`, `radio`, `pensamento`, `narracao`, `titulo`, `credito`, `placa`, `letreiro`, `sfx`).
4. `caixa = [x1, y1, x2, y2]` dentro da página (1988×3056), com `x2 > x1` e `y2 > y1`.
5. `centro = [cx, cy]` dentro da `caixa` (e, para fala/narração, dentro do interior do balão).
6. `confianca <= 3` obriga `nota` com `REVISAR` e listagem final de pendências.
7. `traducao` sempre com aspas curvas `“ ”` e travessão `—` em interrupção; sem `--`.
8. Nenhum `original` vazio em registro de fala; nenhum `traducao` vazio.
9. Relatório de cobertura: contagem de registros por página e por lote.

## 5. QA pós-render — lacunas do `qa_reocr.py`

- **Allow-list por edição em arquivo:** `--allow nome1 nome2 ...` funciona, mas é frágil na linha de comando. Sugestão: `--allow-file allowlist_capN.txt` (um termo por linha) para nomes próprios e inglês diegético intencional.
- **Triagem dos alertas:** classificar cada alerta como (a) sobra real → corrigir; (b) falso positivo do OCR em texto PT-BR; (c) inglês diegético/arte → documentar na allow-list e na ficha. Exemplos do Cap 2: `STILL MISSING` (manchete de jornal) e o artigo do laptop na p23 — ambos intencionais.
- **`EN_STOP` é limitado:** palavras inglesas fora da lista passam (ex.: `PROMISE`, `CHALLENGER`, `WAIT`). Sugestão: sinalizar qualquer token que não seja português conhecido nem esteja na allow-list (dicionário PT ou heurística de sufixos), mantendo a lista de stopwords como reforço.
- **OCR não pega cacos de 1–2 letras:** o gate matemático de interior limpo e o recorte `ORIG × REND` continuam sendo a verificação que fecha.
- **Comparativo final:** gerar folha de contato `ORIG × REND` por lote/página e arquivar o resultado da triagem.

## 6. Página editorial redesenhada — template sugerido

Padrão que funcionou (Cap 2 e Cap 3):

- Página limpa 1988×3056; fundo claro; tipografia serifada (Georgia/Georgia itálico) para o recap, pesada (Impact) para título e créditos.
- Blocos: **3 parágrafos de recap** (com negrito nos nomes-chave), **título** em duas linhas (`CAPTAIN AMERICA:` / `MAN OUT OF TIME, PART N`), **créditos** em duas colunas (`Nome — Função`), **linha de copyright** (`© ano Marvel Characters, Inc.`, ano da edição) e **chamada de lojas** (`WWW.COMICSHOPLOCATOR.COM`), sem o rodapé `Read more FREE comics on ReadComicOnline`.
- Antes de renderizar: conferir ortografia de cada nome e função dos créditos contra a página original; conferir o ano do copyright.
- Sugestão: transformar em `references/pagina-editorial.md` + função reutilizável, alimentada por campos do JSON (`recap`, `titulo`, `subtitulo`, `creditos`, `copyright`, `lojas`), para não reescrever `render_p02` em cada edição.

## 7. Lições de render que continuam só no código local (candidatas a portar para a skill)

- `snap_narracao_box`: detectar a borda real pela largura/altura inteira (`>= 0.8` de pixels escuros) com `pad=60`; limpar caixa de narração com margem 4 px.
- `clean_colored_box`: margem 14 px para caixas coloridas, 4 px para narração.
- `SPECIAL_PROTECT`: retângulo de arte protegido dentro da caixa (ex.: SFX encostando no balão).
- Render seletivo: `render_all(pages=[...], render_pdf=False)` gera só os JPGs das páginas alteradas; o PDF completo roda depois.
- Helpers vetoriais 2× supersampled: `draw_comic_starburst_aa`, `draw_vector_yellow_oval`, `clean_red_outside_white_ns`, recordatório com gradiente interpolado linha a linha.
- Detecção automática de faixa de rodapé de scanlator (hoje dict manual por página).

## 8. Ficha da obra — campos que fizeram falta

Acrescentar ao template:

- **Páginas e escopo:** capa / editorial / história / excluídas (promo, scanlator).
- **Páginas especiais:** recap redesenhado, TBC, páginas com rodapé de scanlator.
- **Textos diegéticos que permanecem em inglês:** lista explícita (manchetes, placas, inscrições, capas na arte).
- **IDs especiais e skip:** `SPECIAL_IDS`, `RED_IDS`, `SKIP_IDS`, `SPECIAL_PROTECT`.
- **Allow-list de QA:** termos permitidos no `qa_reocr.py` + justificativa dos alertas mantidos.
- **Glossário com decisões finais:** ex.: Apolo 11, Dr. Richards, Homem-Gigante, Smithsonian, Capitão América II, Daily Bugle.

## 9. Fluxo de trabalho e coordenação

Ordem que evitou retrabalho:

1. Extrair páginas e grades → 2. Ficha → 3. Instruções de lote → 4. 4 lotes em paralelo → 5. Validar/auditar JSON → 6. Montar JSON completo → 7. Revisão PT própria + independente (`llm-router`, arquivo `_review_all.txt`) → 8. Render preview seletivo → 9. QA OCR + inspeção visual → 10. Folhas `ORIG × REND` → 11. Aprovação do usuário → 12. Copiar ao destino com verificação de MD5.

- Nada vai para o Drive antes da aprovação.
- Se o usuário pedir pausa, interromper os subagentes ativos (`session.interrupt`) e não iniciar novo lote nem nova edição até ordem explícita.
- Depois de interromper lotes, descartar arquivos parciais que tenham sido escritos e não assumir que o lote terminou.

## 10. Prioridades de implementação

| Prioridade | Item | Onde |
| --- | --- | --- |
| Alta | `scripts/validate_json.py` (checks da seção 4) | `scripts/` |
| Alta | `render_hq.py` ignorar automaticamente `letreiro`/`placa`/`sfx` fora de allow e suportar TBC/rodapé | `scripts/render_hq.py` |
| Alta | `qa_reocr.py --allow-file` + relatório de tokens desconhecidos | `scripts/qa_reocr.py` |
| Média | Template de página editorial (seção 6) | `references/` + `scripts/` |
| Média | Atualizar ficha-template e checklist com escopo/diegéticos/allow-list | `references/` |
| Baixa | Portar helpers vetoriais e detecção de rodapé para a skill | `scripts/` / `examples/` |
