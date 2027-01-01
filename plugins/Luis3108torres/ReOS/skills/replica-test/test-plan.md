# Registro do teste no Revyl

Use um plano versionado por fluxo do [ReOS](../reos/SKILL.md). Registre `flow_id`, `bundle_id` e `steps`. O gerador inclui o caminho do produto de simulação. Para cada passo mantenha `requirement_id`, `screen_id`, `state_id` e um `expect` distintivo. Omita `press` no estado inicial. Nos demais passos informe um único `press` com o identificador do alvo. Use o nome acessível exato quando o controle do sistema não expuser um identificador.

Defina dados fictícios, ação, resultado, cancelamento, retorno e recuperação. Documente as pré-condições do mapa de pontos. Guarde o hash do plano, a versão pareada e a sessão. Para cada ID, associe PNG, árvore, entrada no diário, divergências, correção e nova execução. Mantenha gestos avulsos em um registro próprio.
