---
name: ios-debugger-agent
description: "Diagnostique falhas de compilação e de execução iOS com os registros da versão testada no Revyl."
---

## Reconstrução de iPhone

Para reconstruir um app ou uma única tela de iPhone, siga o [roteiro único do ReOS](../reos/SKILL.md). Se esta etapa já veio do ReOS, devolva o resultado por ID ao mesmo fluxo. Quando faltar uma evidência, registre a lacuna e preserve a etapa pendente.

# Diagnóstico de iOS no Revyl

1. Identifique a revisão local, o hash do plano, o esquema e o `build_job_id` de [Revyl paired](../reos/references/revyl.md). Se houver versão e sessão, confirme `version_id`, identificador do app e runtime.
2. Localize o primeiro erro nos registros da execução. Separe falha de compilação, empacotamento, inicialização da sessão, instalação, abertura, seleção de controle e asserção. Verifique o PNG e a árvore imediatamente anteriores à falha. Examine o `.xcresult` somente se a execução o disponibilizou.
3. Registre o ID afetado, o sintoma reproduzível e a causa comprovada. Oculte segredos e dados pessoais. Preserve a tentativa anterior.
4. Após correção de código, gere nova build `paired` e repita os mesmos IDs no Revyl. Confira o ZIP e os hashes de cada artefato. Encaminhe ao ReOS a nova evidência e o erro residual. Reserve diagnósticos internos a projetos autorizados.
