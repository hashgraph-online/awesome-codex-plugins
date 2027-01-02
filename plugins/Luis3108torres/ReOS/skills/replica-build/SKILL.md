---
name: replica-build
description: "Implemente a interface com Build iOS Apps em SwiftUI e Liquid Glass e compile no Revyl com o perfil paired."
---

# replica-build

Siga a rota do [ReOS](../reos/SKILL.md). Use Build iOS Apps para a [implementação SwiftUI](../reos/references/swiftui.md). Toda compilação ocorre no Revyl com o perfil `paired`.

1. Monte um percurso completo com navegação raiz, seleção, detalhe, apresentação, cancelamento e retorno. Separe views, modelos e dados de demonstração. Mantenha o estado compartilhado no menor ancestral comum. Acrescente os demais estados definidos nas fichas.
2. Use controles do sistema, materiais oficiais e Liquid Glass nativo. Para elementos personalizados use `glassEffect` com identidade estável. Agrupe efeitos relacionados em `GlassEffectContainer`. Preserve alvos acessíveis, rótulos semânticos e `accessibilityIdentifier` únicos. Relacione arquivos e divergências aos IDs do plano.
3. Siga a [receita pareada do Revyl](../reos/references/revyl.md). Confira autorização, destino, cota, árvore a enviar, scheme, produto, bundle ID e hash do plano. Exclua capturas pessoais, segredos e resultados anteriores. Execute `reos_prepare` conforme o [contrato](../reos/references/integracao.md), confira os três arquivos gerados, valide o perfil e dispare a compilação remota com `--build-profile paired`.
4. Acompanhe o mesmo job até o estado final. Diante de falha, preserve o primeiro erro e a tentativa. Em sucesso, confirme o `version_id` e verifique os hashes do ZIP e do IPA contra o log do job. Aponte os [testes Revyl](../replica-test/SKILL.md) ao .app dessa versão. Reserve o IPA pareado para a [auditoria do pacote](../replica-deploy/SKILL.md).
