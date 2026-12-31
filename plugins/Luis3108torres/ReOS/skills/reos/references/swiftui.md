# Implementação nativa

1. Faça a shell do app e um fluxo completo com dados de teste. Use rotas tipadas e uma fonte clara de estado. Use `NavigationStack`, `NavigationSplitView`, `TabView`, `ToolbarItem`, `sheet` e componentes do sistema de acordo com a plataforma e com o fluxo. Separe dados, estado de navegação e apresentação seguindo a arquitetura existente do projeto.
2. Para cada ficha de tela, abra a referência SwiftUI da [Recreate Mobile UI](../../recreate-mobile-ui/references/swiftui.md). Defina se a comparação visual será com uma referência autorizada ou com uma especificação de design própria. Use primeiro a estrutura, depois tokens, estados, gesto e feedback. Traduza os overlays para componentes navegáveis e acessíveis. Uma tela em preview constitui uma parte do fluxo, não o fluxo completo.
3. Compile com um SDK que suporte Liquid Glass. Prefira componentes que recebem o acabamento do sistema. Use `glassEffect` em controles customizados e `GlassEffectContainer` com identidade estável ao combinar ou mover vidro entre formas. Prefira estilos de botão de vidro nativos quando servirem. Valide contraste e legibilidade com conteúdos claros e escuros atrás do material. Aplique fallback por disponibilidade de versão se o projeto ainda suportar iOS anterior.
4. Use `matchedGeometryEffect` ou transições nativas para relacionar elementos. Use animações SwiftUI, `PhaseAnimator` ou `KeyframeAnimator` para sequências medidas e Core Animation apenas se necessário para um efeito suportado. Verifique início, duração, resposta à interrupção, retorno e Reduce Motion. Preserve press, foco, hit area e ordem de VoiceOver.
5. Para mapas use MapKit real, com `Map` e overlays, pins e câmeras apropriados. Para fluxos de voo, só simule o dado aeronáutico quando não houver fonte oficial integrada. Programe câmera, localização, mídia e permissões com as APIs públicas. Use fixtures para estados que dependem de dados e serviços e identifique quais comportamentos estão simulados.
6. Trate loading, vazios, erros, offline, retorno, restauração e tamanhos de texto com dados reproduzíveis. Faça SwiftUI previews com fixtures e associe testes a IDs estáveis de navegação e controles. Organize componentes conforme as views e estados compartilhados pela interface, evitando duplicação por captura.

Fontes oficiais para comportamento por SDK:

- [Adopting Liquid Glass](https://developer.apple.com/documentation/TechnologyOverviews/adopting-liquid-glass)
- [Applying Liquid Glass to custom views](https://developer.apple.com/documentation/swiftui/applying-liquid-glass-to-custom-views)
- [MapKit for SwiftUI](https://developer.apple.com/documentation/mapkit/mapkit-for-swiftui)
