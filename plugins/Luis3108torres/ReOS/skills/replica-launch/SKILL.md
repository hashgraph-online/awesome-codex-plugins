---
name: replica-launch
description: "Revise os metadados e os PNGs da versão auditada para preparar uma ficha da App Store quando solicitada."
---

# replica-launch

Use este módulo dentro do [ReOS](../reos/SKILL.md) apenas para preparar os materiais de loja solicitados. Trabalhe a partir da [versão auditada pelo REA](../replica-deploy/SKILL.md) e do parecer dos dois revisores. Vincule cada captura própria à versão pareada no Revyl e ao estado em que o recurso foi demonstrado. Exclua capturas do espelhamento e dados pessoais.

Documente versão, idiomas, privacidade e recursos realmente disponíveis. Identifique simulações e limitações. Crie a ficha do projeto seguindo o campo `app_store` de [listing.example.json](listing.example.json). Nesta pasta, execute `python3 -B listing.py "$FICHA"` com o caminho absoluto do JSON do projeto. Revise os avisos e confira as regras vigentes da Apple. O relatório não garante aprovação. Não envie a ficha sem pedido específico.
