# Revyl com projeto Git local e dois produtos iOS

Use esta rota para um app nativo isolado, com um scheme compartilhado, um produto e destinos arm64. O projeto pode permanecer sem remoto Git. **A compilação envia uma cópia da árvore de trabalho ao Revyl.** Confirme se o usuário autorizou esse envio, o aplicativo de destino, a quantidade de execuções e eventuais custos. Não envie dados de saúde, capturas particulares, segredos ou arquivos alheios ao projeto.

Em uma execução com o launcher da CLI 0.2.181 e Xcode 27.0, o serviço aceitou um ZIP com o app de simulador na raiz e o IPA de aparelho ao lado, dentro de `device/`. O download preservou os dois hashes. Essa observação vale para o ambiente testado. O plano, a imagem do worker, o suporte ao ZIP e as condições da conta podem mudar. Consulte a ajuda da CLI ativa antes de adaptar as opções.

## 1. Preparar localmente

1. Use a CLI autenticada do ambiente. Nos exemplos, defina `R` com o caminho absoluto do launcher fornecido pela skill ativa e confira a versão dele. A CLI global pode ser diferente. Confira a versão, a organização, a cota e os limites sem imprimir dados sensíveis. Se faltar autenticação, use o fluxo oficial de login. Não extraia credenciais do navegador.
2. Trabalhe na raiz de um diretório dedicado ao código autorizado. Em um projeto novo e sem repositório, rode `git init -b main` apenas nessa pasta. Não é necessário criar um remoto, fazer push ou associar o projeto a uma hospedagem Git. Preserve uma configuração existente.
3. Use `reos_prepare` segundo o [contrato](integracao.md). Integre somente os três arquivos de reos/ gerados e confira que o perfil do pacote pareado está habilitado.
4. Em uma configuração nova, execute a inicialização local uma vez. Se já existir `.revyl/config.yaml`, revise o conteúdo antes de acrescentar o perfil. Não use `--force`.

```bash
"$R" --version
if "$R" --intent "Conferir a sessão existente" auth status >/dev/null 2>&1
then
  printf '%s\n' 'Consulta concluída. Confira o destino autorizado.'
else
  printf '%s\n' 'Confira a autenticação antes de continuar.' >&2
  exit 1
fi
"$R" --intent "Conferir os limites da conta sem alterações" billing status --json | python3 -c 'import json,sys; d=json.load(sys.stdin); print({k:d.get(k) for k in ("plan","free_minutes","rates")})'
"$R" --intent "Inicializar a configuração do projeto local" init -y
```

## 2. Ligar o perfil ao app correto

Mantenha o `project.id` gerado pelo `init`. O valor `app_id` identifica o app iOS no Revyl. O `CFBundleIdentifier` identifica o produto iOS e vem do plano. Os três valores cumprem funções diferentes.

Confira o destino com `"$R" --intent "Conferir o destino autorizado" app list --platform ios --json`. Se a criação de um app remoto estiver autorizada e ainda não existir destino, use `"$R" --intent "Criar o destino iOS autorizado" app create --name "$NOME_DO_APP" --platform ios --json` e guarde o campo `id` retornado. Não reutilize um app por semelhança de nome.

Mescle o trecho abaixo na configuração. Preencha os identificadores nos campos correspondentes. Substitua somente `<Produto>` pelo valor exato de `product` em `reos/options.json`. Preserve os outros perfis.

```yaml
project:
  id: "<project.id gerado localmente>"
build:
  framework: ios
  profiles:
    paired:
      ios:
        app_id: "<id do app iOS no Revyl>"
        build_commands:
          - bash reos/revyl-build.sh paired
        output_path: "build/ios/<Produto>.app.zip"
```

```bash
"$R" --intent "Validar o perfil de compilação local" config validate --json
git status --short --ignored
git ls-files --cached --others --exclude-standard
shasum -a 256 reos/flows.json reos/options.json reos/revyl-build.sh
```

Quando o resultado mostrar `status=valid`, `scope=local` e `connected.status=skipped` por ausência de remoto, a validação local passou. A conexão com uma hospedagem Git e a publicação da configuração seguem sem confirmação. Não execute `config push` para resolver esse aviso. Corrija erros de configuração antes do envio. Mantenha fora da árvore de trabalho as credenciais, os resultados anteriores, os arquivos de log e as capturas. Registre a revisão local e as alterações efetivamente incluídas. Um SHA de commit isolado não identifica arquivos não versionados.

## 3. Compilar e acompanhar

Os comandos seguintes pressupõem uma pasta de evidências nova e privada, fora do checkout, indicada pela variável `EVIDENCIAS` já definida. Use os retornos da própria execução. Não publique os JSONs nem o log bruto.

```bash
"$R" --intent "Compilar os destinos iOS autorizados" build --remote \
  --platform ios --build-profile paired --detach --json > "$EVIDENCIAS/build.json"
JOB=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("build_job_id") or sys.exit("Falta build_job_id"))' "$EVIDENCIAS/build.json")
test -n "$JOB" && "$R" --intent "Acompanhar o trabalho de compilação" build status "$JOB" --json > "$EVIDENCIAS/status.json"
```

Confirme que `JOB` não está vazio. Repita apenas o comando de status com intervalo de pelo menos cinco segundos, dentro do prazo autorizado. Uma fila requer espera. Não dispare outra build por causa de um retorno ambíguo. Em bloqueio de plano ou cobrança, pare essa rota sem contratar serviços. Confira `status`, `platform` e `app_id`. Na execução observada o status final foi `success` e o campo do artefato foi `version_id`. Em falha, identifique o primeiro erro no log e documente a etapa interrompida.

```bash
"$R" --intent "Conferir os hashes e o ambiente do worker" build logs "$JOB" > "$EVIDENCIAS/worker.log" 2>&1
grep -E 'REOS_(PLAN_SHA256|PRODUCT|IPA_SHA256|ZIP_SHA256)' "$EVIDENCIAS/worker.log"
```

Na CLI 0.2.181, o texto do build pode sair em stderr. Redirecione os dois fluxos para um log privado. Confira o conteúdo antes de extrair hashes. O worker pode receber um arquivo de código sem a pasta `.git`. Consultar `git rev-parse HEAD` ali pode gerar `fatal: not a git repository`, inclusive em builds que terminam com sucesso. O script dispensa esse comando. Confira o hash de `flows.json` com `REOS_PLAN_SHA256` e registre a versão do Xcode, os avisos e os IDs retornados. O hash do plano cobre somente esse arquivo.

## 4. Baixar, verificar e extrair o IPA

Após confirmar sucesso, selecione o `version_id` desta execução. Não use a versão mais recente por aproximação. Respeite as preferências do usuário sobre downloads locais. Não peça a URL assinada. Copie `SHA_ZIP` e `SHA_IPA` das linhas `REOS_ZIP_SHA256` e `REOS_IPA_SHA256` do log desse job. Se faltarem valores ou houver ambiguidade, mantenha a verificação pendente.

```bash
VERSAO=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print((d.get("status")=="success" and d.get("version_id")) or sys.exit("Build sem sucesso ou sem versão"))' "$EVIDENCIAS/status.json")
test -n "$VERSAO" && "$R" --intent "Baixar o artefato da versão confirmada" build download "$VERSAO" \
  --out "$EVIDENCIAS/paired.zip"
bash reos/revyl-build.sh verify "$EVIDENCIAS/paired.zip" "$SHA_ZIP" "$SHA_IPA" "$EVIDENCIAS/aparelho.ipa"
```

O verificador exige hashes externos, compara os CRCs, o bundle, a versão, o número da build e os destinos Mach-O. Extrai apenas o IPA identificado para um caminho novo. O ZIP deve conter `<Produto>.app/` de simulador e `device/<Produto>.ipa`. O IPA contém `Payload/<Produto>.app/`. O perfil usa Debug para simulador e Release com assinatura ad hoc sem perfil para aparelho. Preserve o processo de assinatura original em produtos com extensões, frameworks embutidos ou provisionamento especial.

## 5. Percorrer um fluxo no simulador autorizado

O [executor revyl-walk.py](../scripts/revyl-walk.py) usa a sessão Revyl de uma **build própria**, já aberta no estado inicial. Ele não instala nem abre o app. A sessão e seu encerramento continuam sob responsabilidade do coordenador. Use uma sessão isolada com exemplos fictícios. Revise todos os passos e exclua ações que enviem dados, façam compras ou alterem contas reais.

1. Pelo conector Revyl, use revyl_start_device_session com platform=ios, app_id confirmado e build_id igual ao version_id. Registre o modelo, a versão do sistema e a aparência selecionada. Aguarde status running. Confira o resultado de início da sessão. Confirme o vínculo entre a sessão, o app autorizado e o `version_id` baixado. Use o nome visível exato da raiz de acessibilidade. O executor registra o ID de build informado e confere o nome do app antes de cada toque. Essa conferência sozinha não comprova a identidade da build.
2. Defina `REOS_DIR` como a pasta desta skill, `R` como o caminho absoluto do launcher, `SID` como o ID da sessão, `VERSAO` como o ID da build, `APP_VISIVEL` como o nome observado, `FLUXO` como um único `flow_id` e `RODADA` como uma pasta nova dentro da pasta privada de evidências.
3. Salve somente um fluxo por plano para manter o mesmo hash no verificador. O primeiro passo observa a tela atual e não pode conter `press`. Cada passo seguinte deve ter um único `press`, com o seletor estável definido no plano. Para controles próprios, adote identificadores id=... e para rótulos nativos use o nome exato. A expectativa `expect` deve ser um trecho distintivo de um rótulo visível. A expressão `Back` também aceita o identificador nativo de retorno. Use apenas um operador por sessão.
4. Sem `--execute` o script recusa a execução. Com essa opção ele percorre um fluxo completo e não retoma uma pasta anterior. O parâmetro opcional `--settle` define uma pausa em segundos depois do toque. A pausa não mede a duração da animação.

```bash
python3 -B "$REOS_DIR/scripts/revyl-walk.py" \
  --launcher "$R" --session-id "$SID" --build-version-id "$VERSAO" \
  --app-name "$APP_VISIVEL" --plan reos/flows.json --flow-id "$FLUXO" \
  --out "$RODADA" --execute
```

Antes de tocar, o executor relê a árvore, verifica o app e o estado anterior e procura um controle único, habilitado e com centro visível. Se o estado divergir ou o alvo for ambíguo, interrompa a rodada. Não reenvie automaticamente uma ação após timeout ou falha. Preserve a evidência original, identifique o problema e, se autorizado, inicie uma nova rodada em outra pasta a partir do estado inicial.

### Exceções de geometria

A tela observada pode expor um seletor de período inteiro sem o botão de dia ou uma linha de interruptor cujo centro não muda o valor. Confira a imagem e a árvore do passo anterior. Somente para uma exceção revisada, acrescente `--points "$MAPA"` ao comando. O mapa JSON é externo ao script e suas chaves são os `requirement_id` do fluxo. O exemplo é fictício e deve ser substituído pelas medidas e pelos textos da sessão.

```json
{
  "periodoDia": {
    "mode": "missing",
    "width": 400, "height": 800,
    "x": 50, "y": 120,
    "require": "Média semanal",
    "anchor": "id=periodo.semanal"
  },
  "mostrarDetalhes": {
    "mode": "inside",
    "width": 400, "height": 800,
    "x": 350, "y": 300,
    "require": "Detalhes desativados"
  }
}
```

- `width`, `height`, `x` e `y` usam **pontos da janela**. Leia a largura e a altura da raiz `AXApplication`. Uma captura em pixels pode ter escala 2× ou 3×. As dimensões precisam ser exatamente iguais e `require` precisa corresponder ao texto integral de um elemento visível.
- Em `missing`, o seletor do plano deve estar ausente da árvore inteira e a âncora deve identificar um único elemento habilitado. Se o botão voltar a aparecer, revise o mapa.
- Em `inside`, o alvo precisa ser único e habilitado. O ponto deve estar dentro do seu retângulo. Esse ponto substitui o centro antes do primeiro toque. O executor nunca toca nos dois locais.
- Guarde o mapa e o hash ao lado da rodada. Mudanças de layout, idioma, tamanho ou conteúdo exigem nova inspeção. Um ponto aprovado em uma tela não autoriza tocar na mesma posição em outro estado.

Cada passo observado produz `trees/<id>.json`, `frames/<id>.png` e uma linha em `events.jsonl` com os campos `session_id`, `build`, `time`, `plan_sha256`, `id`, `action`, `xy`, `expect`, `matched`, `tree_sha256` e `frame_sha256`. O evento inicial usa `open` e `xy=null`. A saída 0 indica que todas as expectativas textuais do fluxo foram encontradas. A saída 1 conserva a expectativa ausente com `matched=false`. A saída 2 indica uma recusa, erro da CLI ou leitura incompleta. Uma ação sem observação confirmada permanece pendente. Registre também o status da sessão, o encerramento e a revisão visual independente.

Confira a [matriz da rodada](percurso.md) com IDs obtidos diretamente do provedor. Conserve eventos e erros de tentativas interrompidas. Inspecione visualmente qualquer falha de seletor. Um botão de perfil no título expandido pode ser visível e faltar na árvore. Só use uma exceção de geometria após verificar a captura atual e a âncora. Se o controle aparecer na leitura seguinte, reavalie o mapa.

## 6. Encerrar e declarar o alcance

Finalize somente a sua sessão com revyl_stop_device_session. Confirme completed por revyl_get_device_session. Confira novamente a cota. Guarde os IDs de sessão, app e versão e o estado terminal. Não exponha URLs de download assinadas.

O perfil compila e empacota. Ele não executa XCTest. Documente os testes do modelo e a execução no simulador separadamente. Se a build pareada falhar, registre a causa e corrija dentro desse perfil. Se o ambiente impedir a correção, mantenha a entrega correspondente pendente. Não inicie outro pipeline.
