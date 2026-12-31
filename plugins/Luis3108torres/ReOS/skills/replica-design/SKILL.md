---
name: replica-design
description: "Traduza os estados observados no Espelhamento do iPhone para componentes SwiftUI com Liquid Glass e acessibilidade."
---

# replica-design

Siga o [ReOS](../reos/SKILL.md). Use os estados documentados pelo [reconhecimento](../replica-recon/SKILL.md) no Espelhamento do iPhone. Distinga medidas em pontos de estimativas da janela. Para cada ID, identifique o componente do kit oficial da versão alvo em Apple Design Resources e a API pública correspondente em SwiftUI. O kit informa a implementação. A referência visual do app continua sendo o espelhamento.

Use as orientações de Build iOS Apps para [SwiftUI e Liquid Glass](../reos/references/swiftui.md). Defina fontes do sistema, Dynamic Type, SF Symbols, cores semânticas e materiais nativos. Registre áreas seguras, dimensões de toque, foco, seleção, estado pressionado, rótulos e ordem de leitura. Identifique navegação e controles que já recebem o material do sistema para evitar vidro duplicado.

Aplique os papéis semânticos do modelo de [tokens](tokens.json) aos dados do projeto. Execute `python3 -B contrast.py "$TOKENS"` nesta pasta, com o caminho absoluto dos tokens do projeto. O cálculo cobre pares sólidos. Confira a legibilidade de Liquid Glass, gradientes e imagens nos PNGs da build no Revyl, contemplando fundos claros e escuros. Registre variações sem evidência. Entregue as fichas à [implementação](../replica-build/SKILL.md).
