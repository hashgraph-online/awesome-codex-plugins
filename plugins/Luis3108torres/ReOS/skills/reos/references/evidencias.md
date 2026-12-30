# Contrato de evidências

## Ficha do ambiente

Registre link da loja, versão pública e data da consulta, versão instalada se visível, dispositivo, iOS/build, orientação, tamanho em pontos e resolução em pixels, idioma, região, estilo claro/escuro, Dynamic Type, redutores de movimento/transparência e estado da conta. Identifique fonte e horário de cada captura. Para vistas responsivas, capture pelo menos mais um tamanho representativo se houver acesso.

## Ficha por tela e estado

| Campo | Registro |
| --- | --- |
| Identidade | `screen_id`, nome, estado, fluxo e procedência |
| Evidências | Screenshot, screenshot sem dados privados para compartilhamento, hierarquia e vídeo com timestamps quando houver |
| Rotas | Pré-condição, ponto de entrada, destino, caminho de volta, cancelamento e estado retido |
| Controles | Rótulo, papel, ação, conteúdo visível, posição aproximada, área de toque e ordem de leitura |
| Interações | Evento, alvo, coordenada em pontos quando necessária, limiar observável, feedback e estado de destino |
| Variações | Default, loading, vazio, erro, offline, permissão negada, seleção, edição, teclado ou modal, quando observáveis |
| Implementação | Componente previsto, token compartilhado, fixture ou integração oficial e caso de teste associado |
| Confiança | `observado`, `inferido` ou `não verificado`, com referência ou lacuna |

No inventário de fluxos, use `origem → ação → destino` e indique caminhos alternativos, cancelamento ou retorno. Cada requisito testável deve apontar para pelo menos um estado, uma evidência e uma forma de teste. Classifique o que implementou como `implementado`, `verificado`, `simulado`, `pendente` ou `fora do escopo`. Mantenha etiquetas de evidência e status de implementação independentes.

## Ficha de movimento

Registre evento de início, primeira mudança visível, estado intermediário, quadro final e conclusão. Meça duração pela diferença de timestamps. Em vídeo com taxa variável use o timestamp real dos quadros, e em gravação de baixa cadência declare a margem de erro. Anote posição, escala, opacidade, recorte, camadas, resistência e interrupção/cancelamento. Descreva easing ou spring como estimativa quando só houver imagem. Haptics só são confirmados por observação no aparelho ou especificação autorizada.

Exemplo fictício: `F03 / S04 → filtro aberto`. O toque ocorre em 1,04 s, a primeira mudança aparece em 1,08 s e o painel estabiliza em 1,37 s. O movimento observado entre mudança e estabilização dura aproximadamente 290 ms. O gesto de fechar ainda está sem captura.

## Delegação e consistência

Cada analista recebe exatamente uma tela ou família de estados inseparáveis, IDs de captura, ações existentes, restrições de ativos e perguntas abertas. Produz a ficha e uma lista curta de componentes e diferenças. Só o coordenador dirige um aparelho por vez. Analistas em paralelo trabalham com os arquivos já capturados.

O analista de consistência cruza nomenclatura de rotas, safe areas, toolbar, espaçamento, tipografia, elementos de vidro, navegação de retorno, vocabulário, estados e VoiceOver. O coordenador consolida o trabalho e abre as verificações de movimento, iOS nativo, visual e cobertura. Se não houver agentes delegados, execute as quatro verificações como passes independentes.

## Organização sugerida no projeto

```text
evidence/
  manifest.md
  reference/
  implementation/
  screen-map.md
  flows.md
  motion.md
  feature-matrix.csv
  qa.md
```

Use esta organização ou a já adotada pelo projeto. Armazene capturas privadas somente sob o controle do usuário. IDs ou caminhos podem ser entregues mesmo quando imagens não devem ser distribuídas.
