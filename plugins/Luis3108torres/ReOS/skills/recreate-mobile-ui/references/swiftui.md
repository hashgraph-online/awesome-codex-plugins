# SwiftUI por tela e estado

Para reconstruir telas de iPhone, siga o [roteiro único do ReOS](../../reos/SKILL.md). Quando o coordenador já tiver fornecido a ficha, aplique estas orientações com Build iOS Apps e devolva o componente no mesmo ID.

## Composição

- Preserve o destino, o histórico de navegação por aba e os pontos de entrada. Use `NavigationStack`, `TabView`, `ScrollView`, `List`, `VStack`, `HStack`, `ZStack` e `LazyVGrid` conforme a hierarquia observada no Espelhamento do iPhone.
- Use `.safeAreaInset`, `.toolbar`, `.sheet` e `.overlay` nas regiões correspondentes. Evite sobrepor barras extras às que o sistema já fornece. Confira o conteúdo que passa sob o teclado e a barra de abas.
- Reproduza os contornos com `RoundedRectangle`, `UnevenRoundedRectangle`, `Capsule` e `Circle`. Preserve a forma de cada estado selecionado, inclusive nas bordas do carrossel.

## Estilo e material

- Relacione as medidas observadas ao kit oficial da Apple da versão fixada. Comece pelas fontes semânticas. Refine com `.font(.system(size:weight:design:))` quando necessário. Teste o texto ampliado.
- Use `.foregroundStyle`, `.background`, `.overlay`, `.shadow` e `.opacity` nas superfícies de conteúdo. Use SF Symbols nos ícones do sistema e recursos próprios nas ilustrações. Identifique imagens provisórias e preserve suas proporções.
- Aplique [Liquid Glass nativo](../../swiftui-liquid-glass/SKILL.md) aos controles previstos. Confira contraste, raio e agrupamento sobre o conteúdo real em cada estado.

## Interação e prova

- Preserve o feedback de pressão com `ButtonStyle`, a área acionável e a ordem de acessibilidade. Implemente a rolagem prevista e o retorno ao estado anterior. Derive a duração do movimento do vídeo identificado no Zen.
- Em gráficos, confira barras, legendas e posição de cada rótulo em relação ao centro de sua marca. Registre o desvio em pixels no PNG renderizado e confira os totais e as unidades no estado detalhado.
- Compile com Revyl `paired`. Teste a mesma versão no Revyl. Entregue as capturas e os IDs aos dois revisores independentes conforme a [lista de conferência](fidelity-checklist.md).
