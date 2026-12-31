---
name: ios-simulator
description: "Confira a versão de simulador gerada pelo perfil paired e execute o plano da sessão Revyl."
---

## Reconstrução de iPhone

Para reconstruir um app ou uma única tela de iPhone, siga o [roteiro único do ReOS](../reos/SKILL.md). Se esta etapa já veio do ReOS, devolva o resultado por ID ao mesmo fluxo. Quando faltar uma evidência, registre a lacuna e preserve a etapa pendente.

# Execução no simulador do Revyl

1. Siga a [receita Revyl paired](../reos/references/revyl.md). Confira o hash do plano, o `build_job_id`, o `version_id` e o bundle da compilação bem-sucedida.
2. Vincule a sessão dedicada ao app e à versão exatos. Registre o modelo e o runtime do iPhone observado. Use o produto `.app` para iPhoneSimulator. Reserve o IPA de aparelho à auditoria do artefato pelo REA.
3. Confirme a tela inicial do projeto autorizado antes de tocar. Percorra o plano do Revyl com dados fictícios. Registre por ID a ação, o PNG em resolução original, a árvore de acessibilidade, a resposta visível e o retorno.
4. Se a abertura falhar, confira o estado da sessão, a instalação, o bundle e o primeiro erro. Se o alvo ficar ambíguo, interrompa a interação e registre a evidência. Encerre apenas a sessão criada para este teste.
5. Devolva os resultados aos revisores independentes de UI e UX. Confira a versão e repita no Revyl os mesmos IDs corrigidos.
