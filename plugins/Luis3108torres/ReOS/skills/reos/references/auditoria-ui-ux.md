# Auditoria independente por tela e estado

Em cada reconstrução, antes da entrega e depois de cada correção, faça duas revisões independentes. O orquestrador distribui os mesmos IDs do [plano](integracao.md) a dois subagentes que não implementaram a tela. Nenhum recebe o parecer do outro antes de concluir. Se o ambiente não permitir delegar, registre “revisão independente pendente”. Uma autoavaliação não preenche esse campo.

## 1. Fixar o escopo

- Monte o inventário por rota, tela, estado e ação. Inclua o retorno e, quando existirem, teclado, pesquisa, erro, vazio, seleção, modais, cancelamento, restauração, temas e tamanhos de texto. Cada linha ganha um `requirement_id` estável. Explicite o que ficou fora do plano.
- Registre origem, data, versão do app ou sistema, modelo, contexto e restrições. Em terceiros, observe somente interfaces permitidas. Use identidade, dados e ativos próprios. Reserve a igualdade de pixels a pares próprios ou autorizados em condições controladas. Um vídeo comprimido, uma foto promocional, uma janela espelhada ou uma moldura de marketing podem orientar a análise qualitativa. Eles não fornecem um par nativo comparável.
- Para o teste estrito, obtenha dois PNGs independentes no tamanho nativo, com a mesma configuração e conteúdo sintético. Use frames estáveis e registre posição da rolagem, foco e teclado. Para Liquid Glass, congele também o fundo sob cada controle. Não redimensione, recorte, rotacione ou retoque para elevar a pontuação. Mantenha material sensível fora de repositórios, relatórios compartilhados e serviços remotos.

## 2. Medir cada pixel

Use [pixels.py](../scripts/pixels.py) a partir de `skills/reos`. O script lê o plano original independente do ZIP. O Python com Pillow é necessário apenas para esta medição e seus testes. Em um Mac com o runtime do Codex, verifique o intérprete já disponível antes de considerar uma instalação.

```sh
PY="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
"$PY" -B -c 'from PIL import Image; print(Image.__version__)'
"$PY" -B scripts/test_pixels.py
```

Se a dependência faltar, mantenha a medição integral pendente. A revisão semântica continua independente. Para iniciar um diretório de trabalho vazio, defina `CASE` e `PLAN` com caminhos absolutos. Preserve manifestos anteriores.

```sh
mkdir -m 700 "$CASE" && "$PY" -B scripts/pixels.py --init "$PLAN" > "$CASE/audit.json"
```

Preencha o modelo emitido. Use `implementer` para o ID do responsável pela implementação. Em cada lado registre o caminho relativo ao manifesto, SHA-256 do arquivo, versão e build observadas, ID independente da captura e campos do perfil, todos como texto. Confira os hashes com a origem e com a matriz produzida por [reos_verify_revyl](percurso.md). Use `shasum -a 256 arquivo.png` para calcular o hash local. O gerador deixa campos em branco para evitar inferências.

| Campo | Como preencher |
| --- | --- |
| source | `device` ou `simulator`. Reserve `synthetic-test` para o teste do próprio comparador. |
| device, os_build, orientation, scale | Modelo exato, iOS com build, orientação, escala `1x`, `2x` ou `3x`. |
| locale, theme, dynamic_type | Idioma e região, tema e categoria de texto. |
| accessibility, display_zoom | Contraste, transparência, movimento, negrito e zoom. |
| fixture, frame | ID da massa de teste sintética, instante do evento e estado de foco, teclado e rolagem. |

O script aceita PNG RGB ou RGBA de 8 bits até 40 MiB e 6,5 milhões de pixels. Verifica resolução e metadados selecionados de cor. Não faz conversão perceptual de gamas. O perfil informado precisa ser confirmado pelo orquestrador. Diferenças ou lacunas bloqueiam a comparação estrita. Em `masks`, use `[]` por padrão. Uma exceção dinâmica exige retângulo em pixels de origem superior esquerda e justificativa, por exemplo `[{"rect":[10,6,80,24],"reason":"Hora do sistema"}]`. Toda máscara limita o resultado a parcial ou divergente, mesmo que cubra um único pixel idêntico. Máscaras não protegem dados privados.

```sh
"$PY" -B scripts/pixels.py "$PLAN" "$CASE/audit.json" "$CASE/medicao"
```

O primeiro relatório indica as revisões pendentes. Em cada diff, preto indica igualdade, rosa indica qualquer diferença RGBA e azul indica exclusão. A caixa `changed_bbox` usa esquerda, topo, direita e base com os dois últimos limites exclusivos. Compare `changed_px` com `changed_before_masks_px` e `masked_px`. O pico `max_delta_rgba` inclui a área excluída. Examine o mapa e os dois originais, ampliando divergências sem interpolação.

## 3. Delegar e registrar pareceres

**Subagente UI** — revise todos os IDs individualmente. Registre arquivo ou quadro, geometria em pontos e pixels, alinhamento, tipografia, cores, símbolos, recortes, áreas seguras, cantos, gráficos, material, fundo e camadas. Compare com o kit da versão anotada em [Apple Design Resources](https://developer.apple.com/design/resources/) quando disponível. Confira no código e na árvore quais controles usam SwiftUI ou UIKit reais. Avalie o vidro em execução com fundos distintos, temas, contraste e transparência reduzida. Liste desvios com coordenadas, impacto, correção e condição de reteste. Uma referência de design por si só não comprova o material em execução.

**Subagente UX** — para cada ID, reproduza pré-condição, toque ou gesto, resultado e caminho de volta. Registre ordem de foco, alvos de toque, gesto cancelado, transição interrompida, persistência, erros e acessibilidade. Confira o bundle, os IDs de controles e o estado posterior no log, na árvore e na gravação. Separe observação de replay, execução pessoal e leitura de código. Para movimento, use janelas do mesmo evento em [QA](qa.md). Um PNG isolado não atesta interação. Háptica, VoiceOver e resposta física ficam pendentes quando não exercitados.

Para pares válidos, cada subagente grava seu parecer JSON independente em arquivo por ID, relativo à pasta do caso. Inclua `requirement_id`, `screen_id`, `state_id`, `plan_sha256`, `reference_sha256`, `candidate_sha256`, `role` (`ui` ou `ux`), `agent` (ID), `verdict` (`pass`, `fail` ou `blocked`) e `findings` (texto com evidência, esperado, observado, impacto e ação). Use `blocked` para fatos impossíveis de verificar e preserve os achados qualitativos mesmo sem par válido. Aponte cada parecer no campo `reviews` do estado.

```json
{
  "ui": {"file":"ui/R01.json","sha256":"substituir pelo hash do parecer UI"},
  "ux": {"file":"ux/R01.json","sha256":"substituir pelo hash do parecer UX"}
}
```

## 4. Conciliar antes de entregar

```sh
"$PY" -B scripts/pixels.py "$PLAN" "$CASE/audit.json" "$CASE/revisao"
```

O código de saída 0 indica que todos os pares fornecidos para o plano têm igualdade RGBA integral e dois pareceres favoráveis com identificadores distintos dos do implementador e entre si. O código 1 indica revisão pendente, bloqueio por estado, máscara ou divergência. O código 2 indica falha de entrada, dependência ou execução. Preserve `report.json`, mapas, pareceres, log de origem, versão e hashes por rodada. Se um par estiver bloqueado, registre a revisão qualitativa fora da contagem estrita.

Confira a autoria e o conteúdo de cada parecer. O utilitário testa vínculos e declarações, sem autenticar revisores ou provar que o teste ocorreu. Investigue conflitos, corrija e recapture os mesmos IDs em nova pasta. Publique a contagem por estado, as diferenças aceitas e os pontos não verificados. Só declare igualdade de pixels nos pares efetivamente comparados sem máscara e com zero diferença. Não estenda isso à experiência completa, à identidade do código ou ao hardware.
