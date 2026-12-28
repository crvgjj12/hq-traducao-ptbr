# Checklist Final de QA — `hq-traducao-ptbr`

Só entregue o PDF quando **todos** os itens passarem:

- [ ] A arte saiu na resolução original, sem margens brancas nem redimensionamento.
- [ ] O número de balões traduzidos é igual ao do original, página por página (incluindo balões cortados na borda, narrações, placas, créditos e seção de cartas quando houver).
- [ ] Nenhum balão está vazio, duplicado, com texto de outro balão ou com OCR bruto impresso.
- [ ] `scripts/qa_reocr.py` não aponta texto real no idioma original fora do glossário e dos efeitos sonoros preservados.
- [ ] Limpeza completa até perto do contorno — sem pontos, traços ou halos de anti-aliasing sobrando (conferir balões duplos e emendas!).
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
