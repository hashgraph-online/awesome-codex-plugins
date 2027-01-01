# Preparação do ambiente

1. Confirme a versão 2.2.1 em `reos_doctor`. A prontidão do servidor indica comunicação com ferramentas. A execução remota só é confirmada por uma sessão da versão escolhida. A rota de compilação usa o Xcode do worker do Revyl.
2. Verifique o ambiente local do ReOS, a disponibilidade de REA, a CLI da skill Revyl e o Python com Pillow para a medição integral. Use os executáveis instalados e os caminhos absolutos das entradas. Não altere caches, instale SDKs ou leia credenciais. O arquivo runtime.json guarda as versões de referência.
3. Confira o destino, a conta e a cota na [preparação do Revyl](revyl.md). Não vincule um app pela semelhança do nome. Não crie destino, envie código ou gere cobrança fora do escopo autorizado. Use exclusivamente dados de demonstração no worker. Preserve segredos no gerenciador da conta.
4. Abra um diretório de evidências privado, separado do diretório Git a enviar. As únicas imagens que entram no pacote de testes são imagens autorizadas. Guarde as observações de interface sem dados pessoais. Não inclua URLs assinadas, logs brutos, variáveis de ambiente ou arquivos de outras tarefas.
5. Se uma ferramenta estiver indisponível, identifique a operação bloqueada, o último estado observado e as verificações que ainda podem prosseguir. Não presuma que uma nova versão salva já está carregada pela conversa.
