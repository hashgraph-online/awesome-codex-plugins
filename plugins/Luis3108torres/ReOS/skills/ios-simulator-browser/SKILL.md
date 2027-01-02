---
name: ios-simulator-browser
description: "Confira visualmente a sessão Revyl da versão exata e os estados capturados no simulador de iPhone."
---

## Reconstrução de iPhone

Para reconstruir um app ou uma única tela de iPhone, siga o [roteiro único do ReOS](../reos/SKILL.md). Se esta etapa já veio do ReOS, devolva o resultado por ID ao mesmo fluxo. Quando faltar uma evidência, registre a lacuna e preserve a etapa pendente.

# Revisão da sessão do Revyl

Abra a sessão vinculada ao `version_id` de [Revyl paired](../reos/references/revyl.md). Confira o nome do aplicativo e o estado inicial. Reserve um único operador por sessão. Se outra pessoa estiver navegando, mantenha o controle com ela e anote a interrupção.

Vincule cada PNG da sessão à árvore de acessibilidade, ao ID de estado e à ação registrada. Confira diretamente na imagem se o alvo está legível e livre do teclado e das barras. Uma ocorrência na árvore pode estar fora da área visível. Ao revisar gestos, use o vídeo e confira os estados inicial e final no PNG.

Para novas interações, execute o plano no Revyl em uma rodada separada e preserve a anterior. Identifique as capturas como registro de execução. Entregue os PNGs aos dois revisores independentes, um de UI e outro de UX. A documentação de prévia local atende somente a pedidos explícitos e isolados de prévia.
