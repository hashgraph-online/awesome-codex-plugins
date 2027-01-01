# Contrato entre etapas

O plano versionado é a fonte independente do teste. Parta do [modelo JSON](../scripts/cloud/flows.example.json). Cada arquivo contém um único elemento em `flows`, com `flow_id`, `bundle_id` e `steps`. Cada passo exige `requirement_id` exclusivo, `screen_id`, `state_id` e `expect` distintivo. O primeiro observa a tela atual. Os seguintes usam `press`. Não recalcule a expectativa usando o resultado.

| Etapa | A próxima etapa recebe | Critério para avançar |
|---|---|---|
| Referência | Fonte e fichas de tela, gesto e retorno | Variante e origem anotadas. Hipóteses identificadas. |
| Implementação | Rotas, IDs de controles e dados sintéticos | Cada ID tem um estado reproduzível e um resultado verificável. |
| Preparação | Projeto, scheme compartilhado, produto, plano e destino novo | `reos_prepare(project, scheme, app_name, flows, destination)` produz `reos/options.json`, `reos/flows.json` e `reos/revyl-build.sh`. |
| Build paired | Identificador do app, job, version_id, log e arquivo pareado | Status de sucesso. Versão, destinos dos binários, hash do plano e dois hashes de artefatos conferidos. |
| Execução | Sessão vinculada à versão, events.jsonl, frames e trees | Todos os IDs na ordem do plano. Uma ação interrompida permanece pendente. |
| Auditoria | Relatório de integridade e dois pareceres por estado | Imagens inspecionadas, gestos revisados e divergências descritas. A equivalência estrita exige par válido e medição sem divergências. |
| Entrega | IPA, SHA-256 e relatório estático | Identidade compatível com a execução. Estado de assinatura e instalação informado. |

O gerador recebe o projeto relativo à raiz do código, nome do produto sem extensão, plano e destino absolutos. Conserve o hash do plano efetivamente gerado antes do envio. Exporte os resultados para outra pasta. Para repetir a execução, preserve os IDs e crie uma nova pasta. Uma correção no plano exige nova versão do plano e nova execução.
