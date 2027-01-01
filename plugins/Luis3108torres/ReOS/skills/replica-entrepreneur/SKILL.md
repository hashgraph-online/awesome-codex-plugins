---
name: replica-entrepreneur
description: "Priorize melhorias solicitadas com evidência de avaliações públicas da App Store e mantenha as hipóteses separadas da reconstrução."
---

# replica-entrepreneur

Use este módulo do [ReOS](../reos/SKILL.md) somente quando o pedido incluir pesquisa de oportunidades. Avaliações descrevem experiências relatadas. Para a versão use as notas oficiais da Apple. Para a interface use o Espelhamento do iPhone. Não mude os requisitos da reconstrução com base em comentários.

## Coleta e classificação

1. Leia as avaliações públicas da página do app na App Store, registrando loja regional e data da consulta. Comece pelas recentes e inclua notas intermediárias. Busque uma amostra de cem avaliações quando disponíveis. Informe a quantidade real, o período e as lacunas. Respeite os termos da loja e retire duplicatas.
2. Em `replica/reviews.csv`, use os campos `source,url,date,rating,text`. Preserve apenas trechos exatos e curtos, com links verificáveis e sem informações pessoais. Não invente notas, autores, datas, falas nem URLs. Não publique relatos como depoimentos promocionais.
3. Na raiz do projeto, defina `SKILL_DIR` como o caminho absoluto deste módulo e execute `python3 -B "$SKILL_DIR/reviews.py" replica/reviews.csv --out replica/feedback.md`. Confira os critérios em [themes.json](themes.json). O script dá mais peso a notas baixas e recentes. Examine manualmente as críticas sem tema.
4. Ordene problemas existentes, funções solicitadas e necessidades sem atendimento. Inclua contagem e evidência vinculada por tema. Com menos de três relatos ou apenas uma fonte, o script sinaliza evidência limitada. Mantenha essa ressalva para a amostra da App Store. Evite generalizar resultados.

## Proposta

Registre em `replica/fixes.md` as prioridades por evidência e esforço, com o impacto, tamanho estimado, IDs e condição de aceitação. Recomende uma proposta para o público atendido. Registre melhorias autorizadas no plano de trabalho com `original=no` e IDs próprios. Encaminhe as mudanças de interface à [implementação](../replica-build/SKILL.md) e as decisões de identidade à [marca](../replica-brand/SKILL.md). Preserve separadamente a cobertura dos estados do app de referência.
