---
name: replica-deploy
description: "Audite no REA o IPA de aparelho da build pareada do Revyl e registre assinatura e limites de instalação."
---

# replica-deploy

Siga o [ReOS](../reos/SKILL.md) e preencha a [conferência da entrega](preflight.md). Use somente o IPA de aparelho produzido pela [compilação pareada Revyl](../reos/references/revyl.md) da versão testada. Não recompile na entrega.

1. Relacione o job concluído, `version_id`, hash do plano e sessão de QA. Confira os SHA-256 do ZIP e do IPA contra o log da mesma execução. Separe o .app de simulação do IPA de iPhoneOS. Em discrepância, isole o arquivo e interrompa a atribuição de identidade.
2. Faça a [auditoria estática pelo REA](../reos-binario/SKILL.md) com `reos_inspect` e o caminho absoluto do IPA autorizado. Confira bundle ID, versão, build, arquitetura, destino Mach-O, extensões, assinatura, entitlements e provisionamento. Registre hashes, operações, IDs de evidência e lacunas. Não atribua ao REA um resultado sem evidência correspondente.
3. Entregue o IPA identificado com seu hash e os [pareceres por estado](../replica-diff/SKILL.md). Explique a situação de assinatura. Uma assinatura ad hoc sem perfil não demonstra instalação no iPhone. Mantenha a instalação física sem comprovação. Não publique o pacote automaticamente.
