# Conferência de fidelidade por estado

Siga o [roteiro único do ReOS](../../reos/SKILL.md). Preencha cada item com o ID, o resultado e a evidência. Registre uma lacuna para cada item que não pôde ser conferido.

## Identificação

- A versão pública vem das notas oficiais da Apple? As versões instalada e simulada estão registradas separadamente?
- A ficha identifica a tela observada pelo Espelhamento do iPhone e o intervalo do vídeo analisado no Zen para movimentos?
- A sessão Revyl está vinculada à versão exata da build `paired` e ao plano?

## Parecer independente de UI

- Cada região tem os componentes previstos, com hierarquia, margens, tipografia, cores, raios, sombras, ícones e tamanhos conferidos?
- Há controles reais do sistema, correspondência com o kit da Apple e contraste legível no Liquid Glass?
- Os gráficos têm dados, eixos, rótulos alinhados, unidades e totais coerentes? O teclado e a barra inferior deixam as ações visíveis?
- O par de PNGs nativos é autorizado e equivalente? Se for, compare todos os pixels, registre a diferença e localize as regiões divergentes. Uma captura espelhada serve à observação visual. Ela não comprova igualdade de pixels.

## Parecer independente de UX

- Para cada ID, o PNG anterior, o gesto registrado e o PNG seguinte demonstram a mudança de estado?
- Os controles respondem à pressão, ao foco e ao teclado? A rolagem alcança o conteúdo? O cancelamento e o retorno preservam posição e dados?
- O vídeo cobre o início e o fim da transição sem cortes? Os tempos estimados estão separados das medições?

## Encerramento

Use dois subagentes distintos, independentes da implementação e entre si. Exija um parecer de cada um por ID. Refaça os mesmos estados no Revyl após corrigir falhas. Aplique os critérios de [auditoria do ReOS](../../reos/references/auditoria-ui-ux.md) antes de afirmar fidelidade 1:1. Entregue o IPA autorizado ao REA para conferência.
