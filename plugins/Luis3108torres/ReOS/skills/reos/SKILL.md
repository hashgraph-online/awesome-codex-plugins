---
name: reos
description: Use para analisar apps iOS na versão atual da App Store, documentar telas, estados, gestos, navegação e animações observáveis e implementar os fluxos em SwiftUI com Liquid Glass nativo. Coordena Agent Device, TouchBridge MCP, Replica Skill, Recreate Mobile UI, Build iOS Apps e MobileBuildMCP no mesmo projeto.
---

# ReOS

Use esta skill como ponto de entrada. Trabalhe de fora para dentro, a partir da interface em execução, gravações autorizadas e documentação pública. Entregue código SwiftUI original, arquitetura consistente e evidência da execução. Use as demais skills deste plugin como módulos de trabalho. As regras de escopo abaixo se aplicam também quando uma skill auxiliar é chamada diretamente.

- Em apps próprios ou com permissão para reproduzir o design, persiga fidelidade visual e funcional aos estados capturados, respeitando o escopo e os ativos autorizados.
- Em apps proprietários de terceiros, mapeie o comportamento e os padrões nativos, preserve a finalidade dos fluxos e implemente composição, identidade, textos e ativos próprios que sejam visualmente distintos. Compare o funcionamento com a referência e a aparência com a especificação visual aprovada do projeto.
- Observe somente a interface disponível pelos meios normais. Depuração, profiling, automação de testes e inspeção de implementação são para o projeto próprio ou autorizado. Use APIs públicas e dados de demonstração para dependências sem integração própria. Preserve dados de terceiros e não contorne autenticação, sandbox, DRM ou restrições de captura.

## Passagem de trabalho entre skills

Antes de chamar um módulo, informe IDs, arquivos de entrada, lacuna e saída esperada. As ferramentas registram evidência no workspace. O próximo módulo lê essa evidência e devolve uma alteração ligada ao mesmo requisito. O coordenador atualiza o manifesto e encaminha lacunas a quem pode resolvê-las. Siga o [contrato de integração](references/integracao.md) para todas as passagens, incluindo correção e reteste.

## Fluxo principal

| Etapa | Carregue e use | Saída para a próxima etapa |
| --- | --- | --- |
| 1. Identificar referência | Confirme produto, região, desenvolvedor, versão e data na App Store. Consulte [captura e ambiente](references/captura.md). Identifique uma vez o hardware e o escopo de reprodução visual. | Ficha com versão pública, versão observada, instalação, OS, dispositivo, idioma, aparência e permissões. |
| 2. Explorar e capturar | Use [Agent Device](../agent-device/SKILL.md) para navegar, fazer inventário, coletar vídeo e snapshots acessíveis. Use [TouchBridge MCP](../touchbridge-mcp/SKILL.md) para capturas estruturadas nos estados-chave. Trabalhe um controlador por aparelho. | Capturas com IDs, gravações e trilhas de gesto, ligações entre estados e lacunas verificáveis. |
| 3. Mapear comportamento | Use [Replica Recon](../replica-recon/SKILL.md) para inventário e fluxos e [Replica Architect](../replica-architect/SKILL.md) para o modelo do novo app. Use [Replica Design](../replica-design/SKILL.md) para tokens e contratos. Consulte [contrato de evidências](references/evidencias.md). | Matriz de funcionalidades, modelo de estados e dados, rotas, tokens, estados de erro e especificação de movimento. |
| 4. Distribuir análise e integrar | Quando houver subagentes, delegue uma tela por agente, com o mesmo contrato de evidências e com ownership separado. Um agente de consistência compara todas as fichas. O coordenador resolve contratos de navegação, componentes, tokens e conflitos antes da implementação paralela ou merge. Sem subagentes, faça as mesmas revisões em passagens individuais. | Especificações por tela e uma especificação comum aprovada pelo coordenador. |
| 5. Implementar SwiftUI | Use [Recreate Mobile UI](../recreate-mobile-ui/SKILL.md) uma tela por vez, [Replica Build](../replica-build/SKILL.md) para o fluxo navegável e as skills da OpenAI de [padrões SwiftUI](../swiftui-ui-patterns/SKILL.md) e [Liquid Glass](../swiftui-liquid-glass/SKILL.md). Leia [implementação nativa](references/swiftui.md). | Projeto Xcode navegável, com componentes reutilizáveis, código Swift, previews e fixtures demonstrativos. |
| 6. Compilar e validar | Use [MobileBuildMCP](../mobilebuildmcp/SKILL.md) ou [CLI](../mobilebuildmcp-cli/SKILL.md) para build, execução, testes e logs. Use [Replica Test](../replica-test/SKILL.md) e [Replica Diff](../replica-diff/SKILL.md) para cobertura funcional e comparação. Siga [QA e entrega](references/qa.md). | Build e testes comprovados ou marcados como pendentes. Diferenças priorizadas, corrigidas e verificadas. |
| 7. Entregar | Entregue arquivos Swift, projeto, instrução reproduzível de build e dossiê de evidências. Inclua versão inspecionada, ações testadas, lacunas e justificativa das principais decisões. | Entrega local verificável, sem publicar automaticamente. |

## Atalhos por intenção

- **Só auditar:** etapas 1–4, sem criar projeto.
- **Uma tela a partir de arquivos:** registre as limitações da referência, use as etapas 3, 5 e 6 apenas para o escopo observado.
- **Só reconstruir/validar um projeto existente:** preserve a arquitetura e use o que já está documentado. Execute build e QA na primeira oportunidade.
- **Sem Mac conectado:** conclua a análise com arquivos fornecidos, escreva o código e marque build e execução como pendentes. Relatórios da loja e screenshots promocionais não comprovam estados ou duração de animações.
- **Mais módulos:** para ver todas as skills, os pontos de entrada e as versões fixadas das fontes, consulte [inventário](references/inventario.md).
