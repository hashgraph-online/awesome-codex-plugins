# Conferência da entrega

1. Confira no Revyl o app, o job, o version_id e a sessão encerrada. Confronte o hash do plano preservado no projeto com o registrado pelo worker e com o log de eventos. Exija correspondência dos dois arquivos com os hashes do job. Uma compilação bem-sucedida não prova os testes do aplicativo.
2. Aplique [verificação de cada ação](percurso.md) e [auditoria por dois subagentes](auditoria-ui-ux.md). Mantenha separadas contagens de textos, candidatos geométricos, ações demonstradas, pares de pixels válidos e aprovações. Não preencha lacunas por extrapolação.
3. Para movimento, recorte o mesmo evento lógico nos registros da versão original e da execução de teste. Marque os tempos dos quadros em duas tabelas CSV com coluna pts_s em segundos. Use `reos_timing` para comparar duração e o maior intervalo entre quadros. Uma pausa da automação não mede o tempo da animação. Sem vídeo comparável, registre a duração pendente.
4. Use `reos_inspect` sobre o IPA extraído, confira o bundle, arquitetura, destino, versão, mínimo do sistema e identificadores de evidência. Após validar a estrutura do pacote próprio, extraia-o no diretório temporário local do sistema conforme o procedimento abaixo. Confira a assinatura do bundle com `codesign --verify --strict` e a presença do perfil de provisionamento. Assinatura ad hoc local sem perfil exige nova assinatura para instalação no aparelho comum.
5. Entregue os arquivos, a lista de alterações, os resultados por ID, o que é simulado, custo e saldo observados, sessões encerradas, elementos retidos e itens de teste removidos. Publicação em loja e instalação física dependem de escopo e provas próprios.
## Conferir a assinatura sem interferência da sincronização

No Mac, crie uma pasta temporária exclusiva no diretório temporário do sistema. Ao extrair o .app em uma pasta sincronizada, o provedor de arquivos pode adicionar com.apple.FinderInfo e fazer a verificação estrita falhar. Não remova atributos do original nem refaça a assinatura para obter um resultado positivo.

O trecho abaixo se aplica ao produto próprio simples, já validado pelo empacotador Revyl. Defina IPA com o caminho absoluto desse arquivo e SHA_IPA com o hash do log da mesma execução. A pasta é removida ao sair. Nenhum código do app é executado.

```bash
python3 -B - "$IPA" "$SHA_IPA" <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, subprocess, sys

ipa = Path(sys.argv[1])
with ipa.open('rb') as f:
    h = hashlib.sha256()
    for block in iter(lambda: f.read(1024 * 1024), b''):
        h.update(block)
if h.hexdigest() != sys.argv[2].lower():
    raise SystemExit("O hash diverge do worker")
with TemporaryDirectory(prefix="reos-assinatura-") as folder:
    subprocess.run(["/usr/bin/unzip","-q",str(ipa),"-d",folder],check=True)
    apps = list((Path(folder)/"Payload").glob("*.app"))
    if len(apps) != 1 or apps[0].is_symlink():
        raise SystemExit("Produto ambíguo")
    app = apps[0]
    subprocess.run(["/usr/bin/codesign","--verify","--strict",str(app)],check=True)
    info = subprocess.run(["/usr/bin/codesign","--display","--verbose=2",str(app)],
                          check=True,stderr=subprocess.PIPE,text=True).stderr
    print("Assinatura de integridade local", "Signature=adhoc" in info)
    print("Perfil presente", (app/"embedded.mobileprovision").is_file())
PY
```

Registre somente o estado observado. A conferência da integridade do pacote não confirma que a assinatura é aceita pelo dispositivo.
