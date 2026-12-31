# Como revisar uma rodada real

## Antes de tocar

- Preserve o plano e o hash do commit de origem. Mantenha um único fluxo por arquivo Revyl, com `flow_id`, `bundle_id` e `steps`. O gerador insere o caminho do produto de simulador. Cada passo recebe `requirement_id`, `screen_id`, `state_id` e `expect`. O primeiro observa. Os demais recebem `press`. Use identificadores únicos e textos curtos que distingam os estados.
- Confirme no provedor o ID da sessão em execução, o ID da versão instalada, o nome do app aberto e o dispositivo. O registro local repete os IDs informados. A integridade desses arquivos não comprova a origem do binário por si só.
- Execute a [sequência de toques](revyl.md) com diretório inédito. Use `--execute` somente para o trecho já revisado. O executor de toques deixa rolagem, digitação e retornos por gesto para uma operação separada. Se houver uma interrupção, inspecione primeiro. Conserve também o evento que falhou e não repita uma ação mutável às cegas.

## Leitura dos resultados

1. Chame `reos_verify_revyl(directory, plan, session_id, build_id, app_name)` com os caminhos absolutos de uma única rodada e do plano original. Aponte para o diretório que contém events.jsonl, frames e trees. O verificador rejeita hashes trocados, sequência incorreta, ações diferentes do plano, IDs inesperados e mistura de sessões.
2. Leia os contadores e o campo de erro. `matched` conta correspondências textuais registradas e reencontradas. `geometry_candidates` conta ocorrências únicas sem alerta geométrico. Analise a matriz linha a linha. Investigue duplicidade, recorte e sobreposição com abas e teclado. A árvore pode omitir um ícone ou expor um link invisível. Um controle aparente pode estar desabilitado. Os veredictos funcional e de pixels continuam pendentes até a inspeção apropriada.
3. Confira os pixels e efeitos por estado. Um título e uma escala corretos podem acompanhar um gráfico vazio. Conte barras e amostras positivas, compare totais e legendas, confira seleção e histórico. No cancelamento, compare total, período, foco, lista e persistência antes e depois. Em retornos sem mudança, faça também comparação integral entre os dois PNGs próprios.
4. Quando o controle estiver sob uma barra, guarde a imagem inicial e faça uma rolagem com origem no conteúdo. Capture de novo e abra o destino. Em uma chave nativa agrupada, o centro da linha pode não mudar o valor. Leia o estado antes e depois. Inspecione o botão real e registre um ponto interno condicionado no mapa de exceções de uma nova tentativa. Não reutilize as coordenadas de outro dispositivo.
5. Registre gestos avulsos, digitação fictícia e imagens em um complemento separado com os mesmos IDs de sessão e versão e hashes próprios. Não os transforme retroativamente em passos automáticos aprovados. Solicite [dois pareceres por estado](auditoria-ui-ux.md), corrija o produto e repita o mesmo plano. Separe as limitações encontradas de diferenças deliberadas.

## Caso de regressão que motivou o verificador

Em um ensaio com 16 estados, a árvore contemplou as 16 expectativas, incluindo uma atrás da barra. Quatro textos tinham múltiplas correspondências. Havia 11 candidatos geométricos e 15 textos legíveis no primeiro quadro de cada estado. Um passo extra de rolagem revelou o link, que abriu o detalhe. Em uma segunda build, as barras de dois gráficos voltaram a aparecer apesar de a contagem de textos ter permanecido igual. Use o caso para testar o processo. Não use as contagens como meta ou limiar para outros apps.

Na terceira versão, o link passou a aparecer acima da barra. Os 16 textos ficaram visíveis e 12 foram candidatos geométricos únicos. Um toque direto abriu o destino e as quatro fases do sono renderizaram. Um gráfico semanal manteve seus rótulos deslocados apesar de todas as expectativas de texto terem passado.
