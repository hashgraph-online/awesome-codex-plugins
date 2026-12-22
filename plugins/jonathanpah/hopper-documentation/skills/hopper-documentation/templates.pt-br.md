# Modelos dos documentos

O programa grava os cabeçalhos, os títulos dos blocos e os identificadores finais. Você escreve o conteúdo. Use `N1`, `N2`… para os itens novos em qualquer campo; o programa troca essas referências pelos identificadores finais.

A mensagem traz só o que você precisa ver dos documentos 4, 5 e 6. No bloco `decisions` vêm só as decisões vigentes, com o texto inteiro e sem os dados de controle. No bloco `completed_work` vêm só as funções implementadas desta conversa. No bloco `pending_items` vêm só as pendências abertas, sem a situação e o intervalo. Em uma pasta grande, as listas podem vir parciais, com os itens movidos por último, e uma linha antes do bloco `decisions` avisa. Os itens que não aparecem continuam valendo nos documentos e podem ser citados pelo identificador.

Cite só mensagens do trecho novo ou anteriores a ele e itens existentes na pasta. Use `N1`, `N2`… para itens novos desta resposta. Para falar do que vem depois do trecho novo, escreva sem identificador.

Conte as palavras de cada frase antes de responder. Cada frase tem no máximo 25 palavras, contando a descrição dos itens citados, e cada parágrafo tem no máximo 4 frases. Uma frase que cita 2 ou mais itens vira 2 ou mais frases. A lista de origens fica depois do ponto final da última frase do parágrafo.

## Documento 3, conversa simplificada

O campo `simplified_conversation` é o corpo de 1 bloco. Ele começa com a linha de assunto, que aparece 1 vez só, e segue com parágrafos curtos. Cada parágrafo termina com as mensagens de origem entre parênteses, separadas por vírgula. Essa lista tem só mensagens (`M…`), sem identificadores de item. Um intervalo usa a forma `M3-e4bad083 a M7-e4bad083`.

```markdown
**Assunto: falha do registro automático.**

O registro automático falhou antes da compactação. O programa recusou 2 citações que não estavam iguais na conversa. (M1-e4bad083)
```

Quando o trecho não traz nada relevante, devolva `nothing_relevant` igual a `true` e deixe `simplified_conversation` vazio.

## Documentos 4, 5 e 6, itens

Cada item de `new_items` tem `kind` (`D` decisão, `F` função implementada, `PD` pendência), `text` (1 ou 2 frases), `source` (mensagens do trecho novo ou itens existentes), `status` e, só nas pendências, `recommendation` e `depends_on`. "Função implementada" é qualquer entrega concluída na conversa: código, configuração, documento ou processo.

Situações permitidas:

| Tipo | Situações |
| --- | --- |
| D, decisões | `vigente`, `substituída por <ID>`, `revogada em <M-ID>` |
| F, funções implementadas | `concluída`, `substituída por <ID>`, `desfeita em <M-ID>` |
| PD, pendências | `aberta`, `encerrada em <M-ID> (<motivo curto>)` |

Como o programa grava um item:

```markdown
### PD1-e4bad083
Escrever a spec do modelo de 7 documentos.

- Recomendação: escrever com a skill de spec.
- Depende de: Jonathan dizer que está confortável com o modelo.
- Origem: M66-e4bad083
- Situação: encerrada em M80-e4bad083 (o proprietário autorizou a spec)
- Intervalo da rodada: M56-e4bad083 a M80-e4bad083
```

Antes de criar uma decisão, procure no bloco `decisions` uma decisão com o mesmo sentido. Se ela existir, cite a existente e não crie outra. Com a lista parcial, se o trecho novo citar pelo identificador uma decisão que não está no bloco, use esse identificador. Se a decisão nova muda uma existente, crie a nova e marque a antiga como `substituída por N<n>` em `changes`.

Para mudar a situação de um item que já existe, inclusive de outra conversa da mesma pasta, use `changes`, com o identificador, a situação nova e a origem. A origem de um item novo ou de uma mudança é uma mensagem do trecho novo ou um item existente, nunca uma mensagem de um trecho anterior.

## Documento 7, handoff

As 9 chaves do campo `handoff` viram as 9 seções, nesta ordem: Objetivo; Pautas e estado atual; Próximo passo; Decisões e autorizações vigentes; Restrições vigentes; Descobertas e tentativas descartadas; Pendências e compromissos; Lacunas; Como retomar. Escreva cada seção em parágrafos curtos, de até 4 frases, cada um com as mensagens de origem entre parênteses. O handoff é reescrito inteiro a cada rodada: inclua o que ainda vale do handoff anterior.

O handoff precisa se explicar sozinho, sem abrir os documentos 4, 5 e 6. No texto, todo item citado vem com uma descrição curta, de até 8 palavras, por exemplo `PD24-b2b21be3 (ver se a carga do Mac derruba testes de tempo)`. Não cite um item só pelo identificador. A lista de origens no fim de cada parágrafo continua só com os identificadores.

```markdown
O próximo passo é rodar os testes de tempo no Mac. Eles respondem a PD24-b2b21be3 (ver se a carga do Mac derruba testes de tempo). (M80-e4bad083, M82-e4bad083)
```

## Resumo

O campo `summary` tem até 80 caracteres. Ele vira a linha "Assunto" do handoff e a coluna "Assunto" do índice da pasta.
