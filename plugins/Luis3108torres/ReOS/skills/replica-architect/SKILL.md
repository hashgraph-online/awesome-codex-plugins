---
name: replica-architect
description: "Modele a navegação em SwiftUI, os estados observáveis e os dados de demonstração do fluxo Revyl."
---

# replica-architect

Siga o [ReOS](../reos/SKILL.md) a partir das fichas da [observação](../replica-recon/SKILL.md). Preserve o modelo de dados e os serviços já existentes no projeto. Use Build iOS Apps para estruturar a nova interface em SwiftUI.

1. Desenhe as rotas tipadas em `NavigationStack`. Modele a seleção de `TabView`, a apresentação de folhas, a ação de voltar e o estado preservado no cancelamento. Associe cada rota aos IDs do plano.
2. Defina o dono de cada estado de tela, da persistência e das tarefas assíncronas. Isole a rede segundo o [contrato de serviços](../replica-backend/SKILL.md). Prepare dados fictícios reproduzíveis sem credenciais.
3. Especifique o fluxo completo com sucesso, carregamento, vazio, falha, recuperação e restauração quando aplicáveis. Dê um identificador acessível estável a cada alvo e um resultado observável a cada ação.
4. Preencha o [registro](architecture.md) com o produto e o scheme que alimentarão a compilação pareada no Revyl. Passe as rotas ao [design](../replica-design/SKILL.md).
