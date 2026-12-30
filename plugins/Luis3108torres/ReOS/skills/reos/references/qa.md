# QA e entrega

## Build e navegação

1. No MobileBuildMCP, consulte `session_show_defaults`, confirme projeto/workspace, scheme, destino e configuração, e consulte as ferramentas disponíveis para o workflow instalado. Descubra projeto ou scheme se o contexto estiver incompleto. Prefira build-and-run e verifique launch por screenshot ou descrição de UI. No CLI, consulte `mobilebuildmcp tools` e `mobilebuildmcp simulator --help`.
2. Rode o fluxo principal e os alternativos no Simulator com XCTest/XCUIAutomation ou controle autorizado do projeto. Verifique cada caso da matriz, regressões de navegação, retenção de estado, erro recuperável, teclado, tema e Dynamic Type. Registre resultado e evidência. Use um aparelho real para verificações que dependam do hardware.
3. O Build iOS Apps tem módulos de depuração, prévia, Instruments, memória e performance. Use correspondentes do MobileBuildMCP quando houver equivalência. Se uma skill depender especificamente de XcodeBuildMCP e a ferramenta não existir, siga o setup oficial indicado nela ou use o Xcode local para o mesmo resultado. Apenas habilite o que o caso pede.
4. Em falha de build, guarde o primeiro diagnóstico, corrija a causa e rode de novo o mesmo scheme/destino. O sucesso só vale para a configuração efetivamente testada.

## Comparação

- **Visual:** mesma resolução lógica, tema, escala de texto, orientação e estado. Para alvo autorizado, compare estrutura, métricas e camadas via capturas comparáveis. Use máscaras declaradas para conteúdo que varia, como hora, mapa e dados de rede. Para app de terceiros, valide a aparência contra o design original do projeto e compare com a referência apenas no comportamento e nos padrões nativos observados.
- **Movimento:** repita o gesto sob condições comparáveis. Compare início, estado intermediário, duração aproximada, impressão do movimento, cancelamento e posição final. Declare incerteza de cadência e latência. Valide Reduce Motion separadamente.
- **iOS nativo:** teste vidro sobre conteúdos diferentes, contraste, safe areas, foco, VoiceOver, área de toque, teclado, rotação suportada e navegação de volta. Para mapa, confira interação, escala e overlays no MapKit.
- **Cobertura:** use [Replica Diff](../../replica-diff/SKILL.md) para comparar requisitos e registrar evidências. Um indicador agregado é complemento. Liste recursos centrais não observados, simulados e não verificados separadamente.

Ordene achados por impacto no fluxo principal e acessibilidade, depois consistência visual e polimento. Corrija e recapture o mesmo estado antes de fechar a comparação. Reporte o delta restante.

## Entrega

- Projeto .xcodeproj ou .xcworkspace, arquivos Swift e dependências declaradas; fixtures e assets autorizados ou originais.
- Build reproduzível com versão de Xcode/SDK, scheme, destino e comando ou ferramenta usados. Se não houver build executado, marque como pendente.
- Fichas e matriz com estado dos fluxos, testes, capturas de validação e links para referências permitidas. Inclua as diferenças de comportamento conhecidas.
- Publicação, TestFlight e App Store somente sob pedido explícito e com o projeto já validado.
