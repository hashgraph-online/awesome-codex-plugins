# ReOS 2.2.1

Entre pela [skill ReOS](skills/reos/SKILL.md). Ela define um procedimento único de reconstrução de iPhone. Cada etapa tem um responsável, uma saída e um critério para avançar. Os módulos auxiliares ficam fora da seleção automática.

| Etapa | Caminho adotado | Prova |
|---|---|---|
| Edição do produto | Notas oficiais da Apple | Versão, data, região e fonte |
| Interface e navegação | Espelhamento do iPhone no Mac | Ficha de cada estado e respectivo retorno |
| Movimento | Vídeo da versão em reprodução no Zen | Intervalo e quadros observados |
| Componentes | Kit oficial da versão nos Apple Design Resources | Mapeamento de componente e disponibilidade |
| Implementação | Build iOS Apps com SwiftUI e Liquid Glass | Projeto com rotas e dados de teste |
| Compilação | Revyl com perfil paired | App do simulador e IPA de aparelho da mesma execução |
| Teste de interação | Sessão Revyl vinculada ao version_id | Eventos, PNGs nativos e árvores |
| Auditoria | Subagentes independentes de UI e UX por estado | Dois pareceres e medição de pixels com pares válidos |
| Conferência do IPA | REA pelo ReOS | Identidade, plataforma, assinatura observada e hash |

Se uma dependência faltar, registre o bloqueio, preserve a evidência anterior e prossiga nas etapas independentes. Não abra uma segunda rota. O [contrato](skills/reos/references/integracao.md) indica o que pode ser concluído.

Os servidores usam stdio. As dependências externas estão em runtime.json. SOURCES.json e notices documentam a procedência. Materiais de compatibilidade preservam o histórico do pacote e não são instruções para conduzir uma reconstrução.

## Instalação e uso autorizado

[Instalação em português](https://github.com/LfTorres31/ReOS/blob/v2.2.1/docs/instalacao.md) · [English instructions](https://github.com/LfTorres31/ReOS/blob/v2.2.1/docs/install.md)

O perfil pareado envia o projeto ao Revyl. Confirme arquivos, destino e cota antes do envio. Reserve a comparação de pixels e a inspeção de binários a projetos próprios ou autorizados. Mantenha capturas e dados privados fora da distribuição.

[MIT](LICENSE) · [Segurança](SECURITY.md) · [Avisos de terceiros](notices/)
