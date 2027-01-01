---
name: recreate-mobile-ui
description: "Implemente uma tela autorizada com seus estados. Para reconstruir uma interface de iPhone, siga o roteiro único do ReOS."
---

## Reconstrução de iPhone

Para reconstruir um app ou uma única tela de iPhone, siga o [roteiro único do ReOS](../reos/SKILL.md). Se esta etapa já veio do ReOS, devolva o resultado por ID ao mesmo fluxo. Quando faltar uma evidência, registre a lacuna e preserve a etapa pendente.

# Implementar uma tela por vez

1. **Identifique o estado.** Use a versão confirmada nas notas oficiais da Apple. Receba do ReOS a ficha com o ID, a referência visual obtida pelo Espelhamento do iPhone e o vídeo dos gestos e transições analisado no Zen. Registre as condições de captura. Reserve um mockup original para trabalhos de design isolados e explícitos.
2. **Meça a tela.** Registre limites das áreas seguras, regiões, hierarquia, tipografia, cores, espaçamentos, raios, ícones, sombras e proporções. Separe medidas observadas e estimativas. Use o kit oficial da Apple da versão escolhida. Em projetos de terceiros, mantenha identidade, dados, textos e ativos próprios.
3. **Implemente a composição.** Use Build iOS Apps com [SwiftUI](references/swiftui.md) e [Liquid Glass](../swiftui-liquid-glass/SKILL.md). Comece pelos controles do sistema. Preserve pressão, foco, teclado, navegação, rolagem e retorno previstos na ficha. Teste alturas de tela distintas quando cobertas pelo plano. Evite dependências e elementos sem função observada.
4. **Verifique a tela.** Compile no [Revyl com o perfil paired](../reos/references/revyl.md). Teste no Revyl a versão gerada. Registre a ação, o PNG original, a árvore de acessibilidade e o retorno para cada ID. Aplique a [lista de conferência](references/fidelity-checklist.md).
5. **Entregue as evidências.** Dois subagentes independentes da implementação e entre si revisam cada estado com os PNGs. O de UI verifica componentes e compara cada pixel de pares equivalentes. O de UX verifica cada gesto e seu retorno com a sequência de PNGs e o vídeo. Preserve divergências, corrija e repita os IDs. Sem par nativo comparável, mantenha a fidelidade 1:1 sem confirmação. Encaminhe o artefato autorizado ao REA para auditoria.

## Consultas independentes

Os documentos sobre outros frameworks e famílias de estilo são exclusivos de pedidos isolados e explícitos. Para um mockup original, um [DESIGN.md já existente](references/design-md-integration.md) pode esclarecer nomes e convenções do projeto. Não invente estados ausentes nem baixe recursos de terceiros para preencher lacunas da reconstrução.
