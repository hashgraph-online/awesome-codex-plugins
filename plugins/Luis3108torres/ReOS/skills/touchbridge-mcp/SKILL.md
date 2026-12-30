---
name: touchbridge-mcp
description: Use depois da navegação inicial do ReOS para capturar screenshots, hierarquia de acessibilidade e camadas normalizadas em um iPhone conectado ou no Simulator por meio do TouchBridge MCP.
---

# TouchBridge MCP

Aplique o [escopo do ReOS](../reos/SKILL.md). Este módulo integra o servidor TouchBridge e usa sua API de captura de interface.

1. Carregue o [guia de captura](../reos/references/captura.md). Confirme o servidor `touchbridge` com `doctor`. Execute `get_execution_context` antes de operar. Use `list_devices` e passe o UDID nas ações seguintes. Em iPhone físico, quando necessário, use `setup_device` para obter os passos de assinatura e inicialização do WebDriverAgent.
2. Receba do Agent Device o ID do fluxo, a tela, o estado e a etapa que levam à captura. Deixe o Agent Device em pausa durante o registro. Se os dois controladores competirem pelo runner, use sessões sequenciais e reproduza o estado anterior pelas mesmas ações.
3. Use `describe_screen` para a hierarquia visível e `scan_ui` para papéis, ações e posições em pontos. Use `get_screenshot` para uma leitura rápida e `capture_design_snapshot` para os estados que entrarão na implementação. Confira o esquema do servidor antes de fornecer argumentos.
4. Leia `manifest.json` e sua versão de contrato. Vincule `screen.png`, `ui.json` e `editor.json` ao mesmo ID de tela/estado. `editor.json` representa elementos derivados da captura. Valide-os contra os pixels e registre as lacunas de desenho ou acessibilidade. Não trate isso como árvore interna de SwiftUI ou arquivo de design original.
5. Screenshots e previews podem conter pixels sensíveis mesmo quando os metadados foram redigidos pelo servidor. Use dados de teste e higienize arquivos antes de anexar, compartilhar ou persistir. Se o dispositivo ou o app impedir a captura, use material fornecido pelo usuário e registre quais campos ficaram sem evidência.
