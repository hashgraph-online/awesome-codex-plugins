---
name: replica-test
description: "Execute os fluxos da build pareada no Revyl com PNG, árvore e diário por estado."
---

# replica-test

Siga o [ReOS](../reos/SKILL.md). Execute os testes do app exclusivamente no Revyl, em sessão isolada da versão pareada do projeto autorizado. O coordenador opera a sessão. Os revisores trabalham com os registros.

1. Complete o [plano](test-plan.md) e preserve a versão original fora dos resultados. Confirme no Revyl o app, o dispositivo, a sessão, o `version_id` e o estado inicial. Use dados fictícios.
2. Percorra um fluxo por rodada com [revyl-walk.py](../reos/references/revyl.md). O primeiro passo observa a tela aberta. Para os demais, confira a condição anterior, um alvo único e habilitado e a expectativa após cada toque. Registre PNG, árvore, ação, ponto e hashes no diretório inédito da rodada.
3. Se a árvore omitir o alvo, confira o PNG e condicione a exceção `missing` à geometria, texto e âncora única. Se o centro de uma linha não ativar a chave, use `inside` no próprio interruptor com texto e geometria verificados. Releia o valor de destino. Não transfira coordenadas entre ambientes.
4. Em caso de interrupção, preserve os arquivos, registre o defeito e confira o estado antes de agir novamente. Reinicie o plano em nova pasta após corrigir a causa. Documente rolagem, digitação e deslizes avulsos na mesma sessão Revyl, com seus próprios IDs, ações e PNGs antes e depois.
5. Confira a [matriz da rodada](../reos/references/percurso.md) com `reos_verify_revyl`. Encaminhe os mesmos IDs, PNGs, árvores e diário para os [dois revisores independentes](../replica-diff/SKILL.md). Encerre a sessão própria após coletar as provas. Separe os resultados sobre dados fictícios das integrações pendentes.
