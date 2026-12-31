# Ordem e uso de cada skill

Leia as fichas na ordem abaixo. A etapa define quando a skill entra, mesmo que um módulo opcional apareça depois de outro da mesma etapa. O fluxo principal sempre começa em [ReOS](../SKILL.md). Os módulos auxiliares são selecionados pelo orquestrador conforme o trabalho e também podem ser usados isoladamente dentro do escopo ReOS.

## Captura e especificação

| Ordem | Skill | Como usar e o que ela entrega |
| --- | --- | --- |
| 1 | [reos](../SKILL.md) | Recebe app, escopo e ambiente. Confirma versão e executa as etapas seguintes, mantendo a matriz de evidências e o contrato entre elas. |
| 2 | [agent-device](../../agent-device/SKILL.md) | Abre o bundle ID no aparelho definido, lê referências acessíveis e navega por toques/rolagem. Exporta inventário de estados, screenshots, snapshots e vídeo quando disponível. Entregue o trajeto exato ao TouchBridge. |
| 3 | [touchbridge-mcp](../../touchbridge-mcp/SKILL.md) | Recebe o trajeto, UDID e IDs de estado. Resolve o contexto, lê a interface e exporta um pacote estruturado com pixels, acessibilidade e camadas normalizadas. Entregue o pacote ao Replica Recon. |
| 4 | [replica-recon](../../replica-recon/SKILL.md) | Converta capturas e documentação em inventário, mapa de rotas, estados, ações, componentes e matriz de requisitos. Marque o que veio de observação e o que é inferência. |
| 5 | [replica-entrepreneur](../../replica-entrepreneur/SKILL.md) | Opcional para pesquisa de produto. Leia avaliações públicas relevantes e sintetize padrões recorrentes com links para priorizar melhorias solicitadas. Entregue os achados à arquitetura, com contexto de versão quando houver. |
| 6 | [replica-architect](../../replica-architect/SKILL.md) | Consuma telas, estados e requisitos e defina rotas tipadas, modelo de dados, estado e serviços do projeto SwiftUI. Ordene o trabalho por um primeiro fluxo completo. |
| 7 | [replica-brand](../../replica-brand/SKILL.md) | Use quando houver identidade nova. Defina nome, identidade, paleta, texto e ativos próprios. Faça a revisão de apropriação antes do desenho e quando a implementação estiver pronta. |
| 8 | [replica-design](../../replica-design/SKILL.md) | Receba referências de design autorizadas ou diretrizes visuais próprias. Transforme a linguagem aprovada em tokens, componentes, estados variantes e padrões de contraste. Distribua esse contrato aos responsáveis pelas telas. |

## Implementação SwiftUI

| Ordem | Skill | Como usar e o que ela entrega |
| --- | --- | --- |
| 9 | [replica-build](../../replica-build/SKILL.md) | Recebe arquitetura, tokens e itens prioritários. Integra shell, navegação, fluxo central e telas seguintes. Atualiza a matriz por estado e cobre loading, vazio, erro e retorno. |
| 10 | [recreate-mobile-ui](../../recreate-mobile-ui/SKILL.md) | Em cada tela, receba screenshot ou mockup do design aplicável, hierarquia e ficha do estado. Use a referência SwiftUI para implementar a estrutura, o estilo e os controles em código. Entregue uma view componível ao Replica Build. |
| 11 | [swiftui-ui-patterns](../../swiftui-ui-patterns/SKILL.md) | Mapeie os componentes da view para primitivas SwiftUI e consulte os padrões de navegação, lista, busca, overlay e apresentação conforme o componente. Entregue uma view integrada com estados e acessibilidade. |
| 12 | [swiftui-liquid-glass](../../swiftui-liquid-glass/SKILL.md) | Dada a view integrada e o SDK alvo, verifique adoção nas barras e controles padrão. Aplique APIs públicas de Liquid Glass só nas superfícies funcionais cabíveis. Entregue contraste, morphing e comportamento verificados no runtime disponível. |
| 13 | [swiftui-view-refactor](../../swiftui-view-refactor/SKILL.md) | Use quando várias implementações trouxerem duplicação ou ownership inconsistente de estado. Extraia apenas os componentes compartilhados e preserve navegação, bindings e previews. Entregue uma estrutura menor e consistente. |
| 14 | [ios-app-intents](../../ios-app-intents/SKILL.md) | Opcional se o projeto pedir Siri, Shortcuts, Spotlight ou outras superfícies suportadas. Modele a ação e as entidades públicas do app novo, integre e verifique a chamada no sistema. |
| 15 | [replica-backend](../../replica-backend/SKILL.md) | Opcional se houver backend do próprio app ou integração autorizada. A partir dos contratos, implemente persistência e APIs oficiais com credenciais do projeto. Com simulador ou sem acesso ao serviço, mantenha fixtures determinísticos e indique a simulação. |

## Compilação, QA e entrega

| Ordem | Skill | Como usar e o que ela entrega |
| --- | --- | --- |
| 16a | [mobilebuildmcp](../../mobilebuildmcp/SKILL.md) | Caminho MCP. Confira os defaults, selecione projeto, scheme e Simulator. Rode build-and-run, confirme UI, execute testes e reúna logs. |
| 16b | [mobilebuildmcp-cli](../../mobilebuildmcp-cli/SKILL.md) | Alternativa à etapa 16a quando o MCP está indisponível ou quando for necessário reproduzir por terminal. Descubra os comandos do workflow e rode o mesmo projeto, scheme, sim e testes. |
| 17 | [ios-simulator](../../ios-simulator/SKILL.md) | Abra a build própria no simulador com Agent Device, percorra os gestos e capture os estados correspondentes. Esse pacote entra na comparação e nos testes de regressão. |
| 18 | [ios-simulator-browser](../../ios-simulator-browser/SKILL.md) | Opcional para exibir uma preview SwiftUI no navegador interno do Codex quando o bridge de preview estiver disponível. Use o scheme/view do projeto. Preview acelera a análise visual e o build completo continua na etapa 16. |
| 19 | [dogfood](../../dogfood/SKILL.md) | Faça QA exploratório da própria implementação além do roteiro previsto. Vincule cada problema a uma ação e evidência. Priorize fluxo principal, acessibilidade e travamentos. |
| 20 | [replica-test](../../replica-test/SKILL.md) | Transforme a matriz em casos positivos e negativos. Faça a adaptação iOS com XCTest/XCUIAutomation e obtenha resultados, reprodução e severidade nos casos que falham. |
| 21 | [replica-diff](../../replica-diff/SKILL.md) | Consuma evidências da referência, da especificação visual do projeto e da própria implementação. Compare comportamento, estados, layout permitido e movimento, com a mesma configuração de captura. Entregue diferenças e reteste. |
| 22 | [ios-debugger-agent](../../ios-debugger-agent/SKILL.md) | Em falha na build própria, confira scheme e ambiente, reproduza o erro, capture os logs e valide a correção. Use o mapeamento de ferramentas em [QA e entrega](qa.md). |
| 23 | [swiftui-performance-audit](../../swiftui-performance-audit/SKILL.md) | Se houver travamento, renderização lenta ou invalidações excessivas na build própria, combine leitura de código e Instruments e ordene correções por impacto. Entregue medição antes/depois quando possível. |
| 24 | [ios-ettrace-performance](../../ios-ettrace-performance/SKILL.md) | Use apenas se um problema de performance pedir tracing detalhado e houver ETTrace/dSYMs. Capture a ação no projeto próprio, alinhe símbolos e interprete o perfil. |
| 25 | [ios-memgraph-leaks](../../ios-memgraph-leaks/SKILL.md) | Para suspeita de vazamento na implementação, reproduza repetindo o mesmo fluxo, capture e compare memgraphs. Entregue referências de objetos relevantes, correção e nova medição. |
| 26 | [replica-launch](../../replica-launch/SKILL.md) | Opcional sob pedido de lançamento. Prepare copy, screenshots do próprio app e checklist da listagem. Entregue revisão ou materiais para o lançamento. |
| 27 | [replica-deploy](../../replica-deploy/SKILL.md) | Opcional depois de QA e autorização de publicação. Adapte o preflight para assinatura, configuração e destino do projeto iOS. Compile para a distribuição solicitada e confirme seu estado. |
| Extra | [android-emulator](../../android-emulator/SKILL.md) | Incluída do Agent Device. Use só se o usuário pedir uma análise adicional de uma versão Android autorizada. Capture evidências Android separadas das do app iOS. A imagem do Android não comprova o comportamento no iPhone. |

## Quando a ordem muda

- **Capturas prontas:** comece em Recon, validando a versão e os limites da evidência. Pule ferramentas de captura para estados já suficientemente documentados.
- **Auditoria sem implementação:** conclua a ficha de ambiente, os estados, as lacunas e as evidências. Pule arquitetura e build.
- **Projeto existente:** faça um build inicial se disponível, preserve tokens e arquitetura e use Diff para comparar com a referência permitida ou uma revisão anterior.
- **Falha de runtime:** passe de QA para a skill de diagnóstico específica, volte ao mesmo teste e confirme a resolução antes de entregar.
- **Falta de ferramenta:** observe por outro meio autorizado, registre a origem da evidência e prossiga com o que for verificável. A ordem depende dos artefatos, não da disponibilidade de um servidor específico.

A origem e o commit de cada pacote estão em [SOURCES.json](../../../SOURCES.json).
