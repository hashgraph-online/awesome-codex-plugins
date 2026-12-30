# Como as skills trabalham sobre o mesmo fluxo

O ReOS coordena a passagem de artefatos no workspace. Cada módulo lê a saída necessária da etapa anterior, devolve uma atualização verificável e registra o que a próxima etapa precisa consumir. A troca pode ser feita pela leitura dos arquivos ou por uma delegação com caminhos e IDs explícitos. Skills e MCPs não compartilham contexto automaticamente.

## Contrato comum

O coordenador mantém um manifesto com `app_version`, `device_profile`, `flow_id`, `screen_id`, `state_id` e `requirement_id`. Use IDs estáveis ao reabrir uma tela para outra captura. Acrescente evidências com identificadores próprios e indique em qual perfil foram coletadas. Mantenha observações, decisões de implementação e resultados de QA ligados pelos mesmos IDs.

Antes de chamar uma skill, passe os caminhos e IDs das entradas, a lacuna a resolver e o formato de saída esperado. Depois, confira se a saída corresponde aos IDs requisitados e atualize o manifesto. Um módulo pode propor uma correção em outra etapa. O coordenador registra a mudança na fonte responsável e pede nova verificação dos estados afetados.

## Trocas obrigatórias do percurso completo

| Quem produz → quem consome | O que passa | Como o próximo usa | Se faltar |
| --- | --- | --- | --- |
| ReOS → Agent Device | Bundle ID, versão observada, UDID, idioma, tema, escopo e estados prioritários | Abre o alvo correto e atribui um ID por fluxo/estado | Confirma contexto antes da captura. Sem acesso ao app, usa arquivos do usuário com origem registrada. |
| Agent Device → TouchBridge | `flow_id`, `screen_id`, `state_id`, percurso reproduzível, screenshot, refs e timestamp do último gesto | Reabre ou mantém o mesmo estado para vincular uma captura detalhada ao ID já criado | Se o estado divergir, repete o percurso. Sem árvore, registra só vídeo e imagem identificados. |
| Agent Device + TouchBridge → Replica Recon | Evidências do percurso, `manifest.json`, `ui.json`, `editor.json` e screenshot | Junta pela identidade do estado, extrai ações e relaciona origem e destino. Diferencia camadas estimadas de dados de acessibilidade. | Marca o campo sem evidência. Se uma ação for necessária e acessível, solicita uma captura específica. |
| Replica Recon → Replica Architect + Replica Design | Matriz de requisitos, mapa de rotas, estados e referências permitidas | Architect define rotas, modelos e fixtures do projeto. Design define tokens e componentes para as mesmas telas. | Resolve conflito de nomenclatura ou requisito no Recon. Encaminha dúvidas de desenho ao coordenador. |
| Architect + Design → Recreate Mobile UI, Build iOS Apps + Replica Build | Contrato de rota, payload, componente, tokens, dados de teste e ficha da tela | Recreate implementa a view. Build iOS Apps revisa padrões SwiftUI, vidro e movimento. Replica Build liga a view ao fluxo e registra arquivo, rota e identificador acessível. | Se houver incompatibilidade real, devolve uma proposta de ajuste. Nenhuma tela inventa uma nova rota nem redefine tokens sozinha. |
| Replica Build → MobileBuildMCP | Caminho absoluto do projeto/workspace, scheme, destino, fixtures e instrução para chegar ao estado esperado | Executa a build, confirma a interface e gera evidência da implementação ligada ao requisito | Preserva a primeira falha, corrige a causa ou registra a dependência bloqueante. |
| MobileBuildMCP + referência → Replica Test + Replica Diff | Resultado do build, capturas próprias, teste e requisito, evidência original e especificação visual aplicável | Replica Test valida ações, estados e casos alternativos. Replica Diff compara as evidências pertinentes ao mesmo estado e configuração. | Registra `não verificado` para casos sem evidência comparável. |
| QA → módulo que pode corrigir | `requirement_id`, passos, ambiente, resultado esperado e observado, evidência | Recon corrige o entendimento, Design corrige tokens, Build corrige navegação/código, runtime investiga falhas. MobileBuildMCP executa novamente e QA reconfirma. | Marca pendente com causa e impacto, sem elevar o status a verificado. |

Os auxiliares entram pela mesma matriz. Replica Entrepreneur alimenta a prioridade dos requisitos. Replica Brand alimenta o Design. Replica Backend e iOS App Intents implementam requisitos com integrações explícitas. Previews, dogfood e Simulator produzem evidências de UI. Debugger, auditoria SwiftUI, ETTrace e memgraph recebem achados de QA e devolvem causa, correção ou medição. Replica Launch e Deploy consomem apenas o conjunto de funcionalidades e builds efetivamente validados quando o lançamento for solicitado.

## Exemplo fictício de ponta a ponta

1. Agent Device registra `F02 / S03 / default`: tocar em **Filtros** abre `S03 / filters-open`. Voltar pelo gesto fecha o painel sem aplicar a seleção. Salva `REF-012` e o vídeo `REF-013`.
2. TouchBridge reproduz `S03 / filters-open` e exporta `REF-014`, com screenshot, hierarquia e camadas daquele estado. Usa `F02` e `S03` existentes.
3. Replica Recon cria `R-021`: abrir filtros, alterar uma seleção provisória e fechar sem alterar a lista. Architect especifica seleção provisória e seleção aplicada. Design escolhe a composição e os tokens de um painel para o app novo.
4. Recreate Mobile UI escreve `FilterSheet.swift`. Build iOS Apps revisa apresentação nativa, Liquid Glass aplicável e acessibilidade. Replica Build liga o painel à rota da lista, usa fixture determinístico e mapeia o botão para `filters.open`.
5. MobileBuildMCP executa o scheme do app novo e produz `RUN-007`. Replica Test executa `QA-021` sobre `R-021` e percebe que cancelar ainda mudou a lista. Replica Diff vincula a evidência de referência e a do projeto aos mesmos IDs. Replica Build corrige o estado provisório e MobileBuildMCP roda de novo. O teste passa em `RUN-008` e `R-021` muda para `verificado`.

## Linha mínima de acompanhamento

```csv
requirement_id,flow_id,screen_id,state_id,reference_evidence,implementation,test_id,run_id,status
R-021,F02,S03,filters-open,REF-012|REF-013|REF-014,FilterSheet.swift,QA-021,RUN-008,verificado
```

Se a referência mudar de versão, preserve o histórico e recapture somente os estados afetados antes de atualizar os requisitos. Um teste verde da implementação anterior continua ligado à captura e à versão antigas.
