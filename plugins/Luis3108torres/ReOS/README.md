# ReOS

Plugin para auditar apps iOS na versão atual da App Store, documentar os fluxos observáveis e implementar um projeto SwiftUI com Liquid Glass nativo. Comece por [ReOS](skills/reos/SKILL.md). O [inventário](skills/reos/references/inventario.md) mostra o uso, a posição no fluxo e as entradas e saídas de cada skill. O [contrato de integração](skills/reos/references/integracao.md) mostra os arquivos e IDs usados na passagem entre elas, com um exemplo completo.

## Começar

1. Selecione **ReOS** e indique o link da App Store, as telas ou fluxos prioritários e se há um projeto SwiftUI existente.
2. Com Mac, Xcode e iPhone disponíveis, siga a [preparação da captura](skills/reos/references/captura.md). Para trabalhar a partir de arquivos, anexe screenshots, vídeo e a versão do app, se conhecida.
3. Escolha o resultado pretendido, como auditoria, implementação de uma única tela ou projeto navegável com QA. O ReOS identifica os estados observáveis, escolhe as skills e registra o que pôde validar.

Em apps de terceiros, o ReOS recria os fluxos com um design próprio. Para design de propriedade do usuário ou autorizado, compare também a fidelidade visual. O pacote inclui instruções e configurações de ferramentas locais. Os executáveis são instalados separadamente no Mac.

## Componentes

As 29 skills incluem o método ReOS, a integração TouchBridge e as skills de Agent Device, Replica Skill, Recreate Mobile UI, Build iOS Apps e MobileBuildMCP. Veja [SOURCES.json](SOURCES.json) e [avisos das fontes](notices/) para atribuição e commits.
