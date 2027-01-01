---
name: replica-diff
description: "Delegue UI e UX a dois subagentes independentes para revisar cada estado, gesto e par de PNGs no fluxo Revyl."
---

# replica-diff

Aplique a [auditoria obrigatória do ReOS](../reos/SKILL.md) em cada build. Use a [matriz da sessão Revyl](../reos/references/percurso.md) e os PNGs de cada ID, inclusive falhas e retornos. Entregue a mesma lista de estados e provas separadamente a dois subagentes que não implementaram as telas. Cada um escreve seu parecer antes de ler o do outro.

- **Subagente de UI** — Revise estado por estado os PNGs da referência no Espelhamento do iPhone e da build no Revyl. Confira áreas seguras, geometria, tipografia, ícones, fundos de Liquid Glass, legibilidade, barras dos gráficos e oclusão pelo teclado. Execute a [comparação de todos os pixels](../reos/references/auditoria-ui-ux.md) com `pixels.py` somente em pares nativos autorizados, independentes e com perfil e conteúdo equivalentes. Uma janela reescalada permite análise qualitativa. Registre pixels divergentes e exclusões. Separe regressões entre builds próprias da comparação com o original.
- **Subagente de UX** — Cruze cada ação com os PNGs anterior e posterior, a árvore, o diário e o estado esperado. Revise alvo, retorno, cancelamento, seleção, foco, erros, acessibilidade e persistência. Compare somas, rótulos e valores desenhados. Para medir movimento, delimite no Zen o mesmo gesto no vídeo da versão. Compare com o trecho da sessão Revyl usando timestamps por quadro e `reos_timing` quando ambas as gravações permitirem a medição. Preserve a incerteza. A duração do comando de gesto não mede a animação.

O coordenador consolida por ID os dois pareceres, a evidência, o impacto e as pendências. Sem um revisor, mantenha a análise correspondente pendente. Sem pares equivalentes, mantenha a igualdade de pixels sem comprovação. O CSV de planejamento de `parity.py` começa com `verified=0` e não comprova execução. Após corrigir, compile novamente com o perfil pareado, repita os mesmos IDs no Revyl e refaça os dois pareceres. Preserve o histórico e encaminhe o IPA da rodada final à [auditoria REA](../replica-deploy/SKILL.md).
