---
name: replica-brand
description: "Defina uma identidade própria para o projeto de iPhone e confira nomes, textos, cores e marcas remanescentes."
---

# replica-brand

Aplique este módulo do [ReOS](../reos/SKILL.md) quando o escopo incluir identidade de produto. Preserve as decisões já aprovadas. Use os nomes e ativos do projeto autorizado. Registre as diferenças intencionais para a auditoria.

## Nome e verificações

Parta da proposta aprovada em `replica/fixes.md` quando existir. Considere sonoridade, escrita, significado nos idiomas alvo e risco de confusão com nomes existentes. Recomende um nome e justifique a escolha. Registre para cada verificação a data, a origem e o resultado. Marque como pendente tudo que não pôde ser conferido.

Consulte o registro oficial de marcas de cada mercado alvo, o registro do domínio, a App Store e os perfis públicos relevantes. A triagem não comprova disponibilidade jurídica. Não compre domínios nem reserve usuários durante essa etapa.

## Sistema visual e voz

1. Use os papéis semânticos do [design](../replica-design/SKILL.md) e uma paleta própria. Registre os pares de texto e fundo em `replica/design/tokens.json`. Confira o contraste dos pares sólidos pelo procedimento de design. Reserve a legibilidade de Liquid Glass à inspeção dos PNGs no Revyl.
2. Descreva a ideia visual em uma frase e especifique a forma da marca, legibilidade em tamanho reduzido e ícone de 1.024 × 1.024 px. Evite reutilizar letras, formas, combinações e ilustrações distintivas do original. Registre os ativos de divulgação incluídos no pedido.
3. Defina três características de voz e cinco exemplos de uso. Revise as dez mensagens mais frequentes, incluindo entrada, estados vazios, botões, confirmações e erros. Use textos próprios.

## Conferência

Escreva as decisões em `replica/brand.md`. Em `replica/brand.json` liste nomes em `avoid`, domínios em `domains` e cores em `colors`. Na raiz do projeto, defina `SKILL_DIR` como o caminho absoluto deste módulo e rode `python3 -B "$SKILL_DIR/sweep.py" . --config replica/brand.json`.

O código de saída 1 indica ocorrências. Confira nomes de arquivos, identificadores e textos. Revise à mão ícones e outros recursos visuais. Documente coincidências legítimas e corrija resíduos sem remover atribuições obrigatórias. Após alterações no app, retorne à [build pareada](../replica-build/SKILL.md) e aos testes no Revyl.
