# Checklist Final de QA — `hq-traducao-ptbr`

Só entregue o PDF quando **todos** os itens passarem:

- [ ] A arte saiu na resolução original, sem margens brancas nem redimensionamento.
- [ ] O número de balões traduzidos é igual ao do original, página por página (incluindo balões cortados na borda, narrações, placas, créditos e seção de cartas quando houver).
- [ ] Nenhum balão está vazio, duplicado, com texto de outro balão ou com OCR bruto impresso.
- [ ] `scripts/qa_reocr.py` não aponta texto real no idioma original fora do glossário e dos efeitos sonoros preservados.
- [ ] Gate matemático de interior limpo passou (`[SUJO]` = 0) antes de desenhar o texto em PT-BR.
- [ ] Renderização executada em duas etapas (Pass 1: limpar todas as regiões da página; Pass 2: desenhar todos os textos PT-BR) para impedir que um balão vizinho corte letras do anterior.
- [ ] Limpeza completa parede a parede até o contorno preto real — sem pontos, aspas, traços, cacos de 1–2 letras ou halos de anti-aliasing sobrando (conferir balões duplos, lóbulos vizinhos, rabichos longos e caixas de narração em recorte ampliado!).
- [ ] Nenhuma `caixa` de lóbulos vizinhos se sobrepõe em balões duplos/triplos (separar na cintura!).
- [ ] Nenhum contorno de balão foi cortado em formato quadrado (“efeito Paint”) — limpeza feita apenas sobre glifos desconectados da borda externa (em caixas escuras de borda fina, nunca usar `MORPH_CLOSE` atravessando a linha colorida!).
- [ ] Páginas finais auditadas com o mesmo rigor das páginas iniciais (em edições longas, dividir a transcrição e QA em 3 lotes paralelos).
- [ ] Textos curtos em balões ovais (`"SIM. DÁ."`, `"VAI!"`, `"EU SOU GROOT."`) estão bem centralizados dentro do oval real (sem encostar nas laterais nem vazar fora da borda).
- [ ] A ocupação visual de cada balão combina com o original em inglês (sem texto minúsculo boiando em balão grande nem linhas comprimidas encostando na borda).
- [ ] Nenhum `[FALLBACK]` apareceu no log de renderização (toda fala passou por encaixe real e quebra multi-linha).
- [ ] Todas as linhas de cada balão estão centralizadas no mesmo eixo vertical (`anchor_x`).
- [ ] Altura das maiúsculas está em **22 px** (faixa **20–23 px**); se não couber, foi usada `traducao_curta` em vez de diminuir demais a fonte.
- [ ] Nenhum acento (`Á`, `Ã`, `Ç`, `Ê`, `É`, `Ó`, `Õ`, `Ú`) encosta na linha de cima.
- [ ] Ênfase em **negrito itálico** está preservada em todas as palavras destacadas no original.
- [ ] Aspas duplas curvas (`“ ”`) usadas no lugar de aspas simples.
- [ ] Toda fala tem sintaxe brasileira natural, verbo, artigos e ordem normal — entendível sem olhar o original.
- [ ] Negações, opostos e números batem com o original.
- [ ] Concordância de gênero (ex.: personagens femininas sempre no feminino) e termos do glossário consistentes na edição inteira.
- [ ] Piadas e bordões entre páginas continuam conectados.
- [ ] Efeitos sonoros desenhados preservados (sem texto digitado por cima).
- [ ] Páginas renderizadas foram inspecionadas visualmente lado a lado com o original.
- [ ] Lista curta entregue com todos os balões de `confianca <= 3` e a dúvida de cada um.
