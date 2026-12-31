---
name: dogfood
description: "Faça testes exploratórios no app próprio com dados fictícios e incorpore os defeitos reproduzíveis ao plano do Revyl."
---

## Reconstrução de iPhone

Para reconstruir um app ou uma única tela de iPhone, siga o [roteiro único do ReOS](../reos/SKILL.md). Se esta etapa já veio do ReOS, devolva o resultado por ID ao mesmo fluxo. Quando faltar uma evidência, registre a lacuna e preserve a etapa pendente.

# Teste exploratório do app autorizado

Prepare uma meta reproduzível com dados fictícios. Fixe a build [Revyl paired](../reos/references/revyl.md), a sessão de teste, o estado inicial e os IDs das etapas. Inclua o percurso principal, cancelamento, uma interrupção e o retorno.

Execute no Revyl. Registre em cada estado o gesto, a expectativa, o resultado, um PNG original e a árvore de acessibilidade. Confira teclado, erros recuperáveis, orientação, contraste, rolagem e posição restaurada. Classifique como pendente o que não pôde ser observado.

Acrescente as regressões reproduzíveis ao plano e repita os mesmos IDs após a correção. Entregue os registros aos dois revisores independentes. O de UI verifica cada tela. O de UX verifica cada transição e retorno.
