---
name: replica-backend
description: "Isole os serviços autorizados atrás de protocolos Swift e forneça dados fictícios reproduzíveis ao Revyl."
---

# replica-backend

Siga o [ReOS](../reos/SKILL.md). Trabalhe apenas com os serviços que o projeto está autorizado a usar. Nunca deduza endpoints privados a partir da interface de terceiros.

Defina o contrato em Swift com métodos `async throws`. Implemente a comunicação autorizada com `URLSession` e `Codable`, tempo limite, cancelamento e tentativas limitadas para operações idempotentes. Atualize a interface no `MainActor` e respeite a camada de persistência do projeto. Mantenha tokens de sessão no Keychain e segredos de servidor fora do código, do envio ao Revyl, dos artefatos e dos logs.

Injete uma implementação determinista com dados fictícios para o [percurso no Revyl](../replica-test/SKILL.md). Prepare cenários de indisponibilidade, falha de autenticação, retorno e restauração. Simule compras sem transações reais. Identifique cada integração simulada e deixe explícito o que falta comprovar no serviço real.
