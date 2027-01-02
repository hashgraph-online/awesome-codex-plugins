---
name: reos
description: "Audite e reconstrua interfaces de iPhone. Observe o original pelo Espelhamento, implemente em SwiftUI com Build iOS Apps, compile e teste no Revyl, audite cada tela com dois subagentes e confira o IPA com REA."
---

# ReOS 2.2.1 · roteiro único

Use esta skill como ponto de entrada. Trabalhe de fora para dentro, a partir da interface em execução, gravações autorizadas e documentação pública. Entregue código SwiftUI original, arquitetura consistente e evidência da execução. Use as demais skills deste plugin como módulos de trabalho. As regras de escopo abaixo se aplicam também quando uma skill auxiliar é chamada diretamente.

- Em apps próprios ou com permissão para reproduzir o design, persiga fidelidade visual e funcional aos estados capturados, respeitando o escopo e os ativos autorizados.
- Em apps proprietários de terceiros, mapeie o comportamento e os padrões nativos, preserve a finalidade dos fluxos e implemente composição, identidade, textos e ativos próprios que sejam visualmente distintos. Compare o funcionamento com a referência e a aparência com a especificação visual aprovada do projeto.
- Observe somente a interface disponível pelos meios normais. Depuração, profiling, automação de testes e inspeção de implementação são para o projeto próprio ou autorizado. Use APIs públicas e dados de demonstração para dependências sem integração própria. Preserve dados de terceiros e não contorne autenticação, sandbox, DRM ou restrições de captura.

Siga a sequência abaixo. Não ofereça um menu de métodos, não troque de provedor e não peça ao usuário que escolha a ferramenta. Aplique apenas as etapas pertinentes ao pedido. A falta de uma dependência gera uma lacuna naquela etapa. Registre o último resultado confirmado e continue o que for independente. Se a pessoa já autorizou uma ação dentro do escopo, respeite essa autorização.

## 1. Delimitar

Execute `reos_doctor`. Confira a [preparação](references/captura.md). Registre produto, edição, país, idioma, ambiente, fluxos e entrega. Fixe a edição pública nas notas oficiais da Apple. Separe a versão anunciada da publicada, instalada e simulada. Para um pacote próprio entregue para análise, use [REA](../reos-binario/SKILL.md) antes de inferir a tecnologia.

## 2. Observar, medir e especificar

1. Observe a interface original no [Espelhamento do iPhone](references/canais.md). Use a navegação normal e preserve o estado pessoal. Registre uma [ficha por tela e estado](references/evidencias.md), incluindo ações, respostas, erros e caminhos de volta.
2. Para a duração de movimento, analise no Zen um vídeo identificado da edição. Marque o intervalo, os cortes e os limites da medição. Preserve a diferença entre o vídeo e a variante vista no aparelho.
3. Mapeie os controles ao kit de interface da versão nos Apple Design Resources. Classifique medidas exatas e estimadas. Use identidade, ativos, textos e dados sintéticos próprios.
4. Congele o plano segundo o [contrato](references/integracao.md). Cada estado tem um requisito, um destino observável e um ID reutilizado nos retestes. Uma linha planejada começa com zero verificações.

## 3. Implementar

Use [Build iOS Apps com SwiftUI](references/swiftui.md) para construir um caminho navegável completo, com componentes reais do sistema, Liquid Glass nativo e identificadores acessíveis. Ligue as demais telas à mesma arquitetura. Execute verificações do modelo com dados determinísticos. Preserve as limitações de serviços simulados.

## 4. Compilar no Revyl

Chame `reos_prepare` uma vez sobre uma pasta nova. Revise os três arquivos gerados. Aplique a [receita Revyl](references/revyl.md) com projeto Git local, sem envio a hospedagem de código. Confirme a autorização para o destino, o envio ao provedor e a cota. Use somente o perfil `paired`. Acompanhe a execução até o fim. Extraia o IPA pelo verificador com os dois hashes do log. Registre o ID do job e o ID da versão.

## 5. Testar a build

Abra a sessão Revyl do app de simulador dessa versão. Aplique o [percurso](references/percurso.md). Registre imagem, árvore e evento por estado. Execute `reos_verify_revyl` com os IDs do provedor e o plano independente. Inspecione texto, recorte, sobreposição, área de toque e mudança concreta. Documente gestos avulsos à parte. Encerre a sua sessão e confira o consumo.

## 6. Auditar cada estado com dois subagentes

A [auditoria visual e de interação](references/auditoria-ui-ux.md) é obrigatória a cada build. Envie os mesmos IDs a um revisor de UI e a um de UX, ambos independentes da implementação e entre si. Exija dois pareceres por ID. O primeiro verifica cada componente e todos os pixels dos pares válidos. O segundo verifica ação, resultado, gesto, cancelamento e retorno. Cada falha pede correção e novo teste do mesmo ID. Preserve o histórico. Sem os dois pareceres, registre a revisão pendente.

Não aceite uma captura espelhada como PNG nativo. Use “1:1” apenas no estado com par autorizado e equivalente, sem máscara, zero pixels diferentes e dois pareceres favoráveis. Não extrapole para o restante do produto.

## 7. Conferir e entregar

Confira o IPA com [REA](../reos-binario/SKILL.md). Concilie os [resultados](../reos-evidencias/SKILL.md), publique a lista das mudanças e separe compilação, assinatura, provisionamento, instalação, execução e fidelidade. Entregue os artefatos solicitados, os limites e as instruções para reproduzir o teste. Remova temporários próprios e preserve dados e caches anteriores.
