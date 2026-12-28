# `hq-traducao-ptbr` — Skill de Tradução Editorial de HQs para PT-BR

Uma skill aberta para agentes de IA traduzirem histórias em quadrinhos (comics, mangás, manhwas e HQs europeias) para **português brasileiro natural**, com qualidade próxima à de uma edição oficial — evitando os erros clássicos de OCR cego, falas misturadas, inglês sobrando e texto fora do balão.

## O que esta skill resolve
- **Erros de leitura do OCR:** fontes de quadrinhos confundem letras (ex.: `U → L/LI`, gerando `YOLR` ou `TOLGHONE`). A skill exige transcrição visual no recorte ampliado.
- **Falas misturadas entre balões vizinhos:** todo balão recebe um ID único e é renderizado dentro da própria máscara de contorno.
- **Inglês sobrando e riscos no balão:** limpeza baseada em componentes conectados e distância do contorno, preservando traço preto, rabichos e efeitos sonoros desenhados.
- **Letras tortas ou acentos batendo na linha de cima:**
  - Maiúsculas calibradas em **22 px** (faixa **20–23 px**);
  - Entrelinha medida sobre `ÃÁÊÇÉÓÚG` com folga real;
  - **Eixo vertical único** (todas as linhas centralizadas exatamente no mesmo `anchor_x`);
  - **Negrito itálico** em todas as palavras enfatizadas no original;
  - **Aspas duplas curvas (`“ ”`)**.
- **Tradução dura (“traducionês”):** guia de sintaxe brasileira falada, ficha da obra, glossário fixo e gate obrigatório de 3 páginas antes de processar a edição toda.

## Requisitos locais
```bash
python -m pip install pymupdf pillow opencv-python-headless numpy rapidocr-onnxruntime
```
*(Opcional: fonte de quadrinhos com acentos PT-BR. No Windows, `comicbd.ttf` e `comicz.ttf` já vêm instaladas; em Linux/macOS, use qualquer fonte comic com suporte a `Á Ã Ç Ê É Ó Ú` via `--font-normal` e `--font-emph`.)*

## Como instalar como Skill
Copie esta pasta para o diretório de skills do seu agente:
- **Antigravity / Codex / agentes compatíveis:** `~/.agents/skills/hq-traducao-ptbr/`
- **Claude Code:** `~/.claude/skills/hq-traducao-ptbr/`

## Como usar
1. **Extrair páginas em alta resolução e grades de coordenadas:**
   ```bash
   python scripts/extract_pages.py --pdf minha_hq.pdf --out trabalho/
   ```
2. **Preencher `ficha.md` e gerar o JSON por ID** (modelo em `examples/groot1_sample.json`).
3. **(Opcional) Revisão independente via `llm-router` / APIs gratuitas** para caçar erros de concordância, gênero, negações e glossário.
4. **Renderizar em resolução nativa (sem margens brancas):**
   ```bash
   python scripts/render_hq.py --json trabalho/hq.json --pages trabalho/orig_pages --out trabalho/saida.pdf
   ```
5. **Auditar sobras de inglês nas páginas renderizadas:**
   ```bash
   python scripts/qa_reocr.py --dir trabalho/rendered
   ```

## APIs gratuitas opcionais (`llm-router`) — não são obrigatórias!
Esta skill **funciona 100% sozinha** usando apenas o modelo principal do agente + os scripts Python locais acima.

Dito isso, se você quiser **economizar tokens/cota** e ter um **segundo revisor independente** em paralelo para revisar dezenas de falas, checar glossário e validar sintaxe brasileira em poucos segundos, vale muito a pena configurar provedores gratuitos via um roteador (como `llm-worker-router` / `llm-router`). Veja [`.env.example`](.env.example):

| Provedor (tier gratuito) | Ponto forte neste fluxo |
| --- | --- |
| **Groq** (`qwen3`, `gpt-oss-120b`, `llama-3.3-70b`) | Revisão relâmpago de centenas de falas e concordância PT-BR |
| **Cloudflare Workers AI** (`llama-3.3-70b-instruct-fp8-fast`) | Ótimo fallback rápido para revisão estruturada de JSON |
| **OpenRouter** (modelos `:free`) | Variedade de modelos gratuitos para segunda opinião |
| **Google AI Studio (Gemini)** | Contexto gigante (revisar edições inteiras ou séries de uma vez) |
| **GitHub Models / NVIDIA NIM** | Raciocínio pesado em cenas com humor/trocadilho difícil |
| **Ollama (local)** | Privacidade total e fallback offline sem gastar cota |

> **Dica:** nunca suba seu `.env` real para o GitHub — use apenas `.env.example` como modelo.

## Estrutura do repositório
- `SKILL.md` — instruções e fluxo principal para o agente.
- `scripts/extract_pages.py` — extração em resolução nativa + grades + detecção de balões.
- `scripts/render_hq.py` — limpeza até o contorno + renderização PT-BR calibrada + PDF sem margens.
- `scripts/qa_reocr.py` — auditoria pós-render para detectar inglês sobrando.
- `references/guia-traducao-hq-ptbr.md` — regras completas de tradução e sintaxe PT-BR.
- `references/ficha-template.md` — template da ficha da obra.
- `references/checklist-qa.md` — checklist final antes da entrega.
- `examples/groot1_sample.json` — exemplo real do schema JSON com ênfase, notas e aspas curvas.
- `.env.example` — modelo opcional de chaves gratuitas para `llm-router`.

## Licença
MIT — sinta-se à vontade para usar, adaptar e contribuir.
