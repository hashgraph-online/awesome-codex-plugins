# imzala.net: yapay zekâ eklentisi

[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dasimokat%252Fimzala-eklenti%26metric%3Drelease)](https://hol.org/registry/plugins/asimokat%2Fimzala-eklenti?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=asimokat%2Fimzala-eklenti&ref=plugin-author-847694a3)
[![Mentioned in Awesome Antigravity Plugins](https://img.shields.io/badge/Awesome-Antigravity%20Plugins-6366f1?logo=google&logoColor=white)](https://github.com/biTQ-m/awesome-antigravity-plugins)

**GÜNLÜK GÜNCELLENİR, HEP TAZE:** yeni kararlar ve Resmî Gazete her gün arşive eklenir.

Bu depo imzala.net hukuk, içtihat, kanun, sözleşme ve arabuluculuk arşivini Claude dışındaki yapay zekâ araçlarına bağlayan eklentidir. Aynı içerik birkaç aracın eklenti biçimiyle birlikte durur; her araç kendi dosyasını okur. Claude için ayrı hukuk deposu: [asimokat/imzala-claude-eklenti](https://github.com/asimokat/imzala-claude-eklenti). *(SMMM, YMM ve muhasebe büroları için özel Mali Müşavir & Vergi eklentileri: [asimokat/imzala-musavir-eklenti](https://github.com/asimokat/imzala-musavir-eklenti) ve [asimokat/imzala-musavir-claude](https://github.com/asimokat/imzala-musavir-claude)).*

Arşivde 11,7 milyon Türk yargı ve düzenleyici kurul kararı, madde madde yürürlükteki mevzuat, kararlar arası çift yönlü atıf ağı, usul/icra süresi ve 19 modlu hukuk/vergi/aktüerya/infaz hesaplayıcıları, doktrin künyeleri, Resmî Gazete tam metni, TÜRKPATENT bültenleri, kanun maddesi haritası ile TCMB/TÜİK/GİB verisi ve 22 resmî rakam cetveli bulunur. Yapay zekâ cevabı kendisi yazar; kararın ve kanun maddesinin metnini, künyesini ve resmî kaynak bağlantısını arşivden alır.

**English:** [tools, connection and sign-in for any MCP client](#english)

## İçindekiler

| Parça | Ne yapar |
|---|---|
| `plugin.json`, `.antigravity-plugin/plugin.json` | Eklenti tanımları (Agent Plugins / OpenAI / Kiro ve Google Antigravity Marketplace biçimleri). |
| `mcp.json`, `mcp_config.json`, `gemini-extension.json` | `https://mcp.imzala.net/mcp` adresindeki uzak MCP sunucusuna bağlanır (26 alet; girişsiz hesaplama kapısı: `https://mcp.imzala.net/hesaplama`). Arşive veri yazılmaz. |
| `skills/get-started` | İlk bağlantıyı ve ilk soruları anlatır. |
| `skills/ictihat-arastirma` | Arama yöntemi: kelime ve anlam araması birlikte, karar ve kanun maddesi okunmadan atıf yok, künye doğrulama, çift yönlü atıf ağı ve deterministik süre/hesaplama/infaz motoru. |
| `skills/dilekce-yazimi` | Dilekçe biçimi ve `md2udf.py` ile UYAP'ın UDF biçimine dönüştürme. |
| `agents/kunye-denetcisi.md`, `agents/ictihat-arastirmacisi.md` | Salt okunur künye/alıntı denetçisi ve izole içtihat araştırma alt-ajanları (Google Antigravity). |
| `rules/AGENTS.md` | Her zaman açık kısa çalışma kuralları (Google Antigravity ve Gemini CLI tarafından kullanılır). |
| `deepseek-harness/` | DeepSeek Harness için yama parçası, kurallar ve kurulum betiği. |

## Kurulum

| Araç | Kurulum |
|---|---|
| Codex | `codex plugin marketplace add asimokat/imzala-eklenti` |
| Gemini CLI | `gemini extensions install https://github.com/asimokat/imzala-eklenti` |
| Google Antigravity | `agy plugin install https://github.com/asimokat/imzala-eklenti` ya da depoyu `~/.gemini/config/plugins/imzala` klasörüne kopyalayıp Antigravity'yi yeniden başlatın. Elle eklenmiş bir `imzala` MCP sunucusu varsa aletler iki kez görünmesin diye onu kaldırın. |
| Qwen Code | `qwen extensions install asimokat/imzala-eklenti` |
| GitHub Copilot CLI | `copilot plugin install asimokat/imzala-eklenti` |
| Kiro | Powers → Add Custom Power → `https://github.com/asimokat/imzala-eklenti` |
| Cline | Cline'a "https://github.com/asimokat/imzala-eklenti deposundaki llms-install.md'ye göre imzala MCP sunucusunu kur" deyin ya da `llms-install.md`'deki girdiyi MCP ayarlarına ekleyin. |
| JetBrains Junie | `/extensions marketplace add asimokat/imzala-claude-eklenti` (Claude biçimindeki depo) |
| Google Workspace (Gmail · Docs · Sheets · Takvim) | [Google Workspace Marketplace'ten kur](https://workspace.google.com/marketplace/app/imzalanet_legal_tax_tr/493099381807) (App ID: `493099381807`) |
| Cursor, VS Code, Goose, Perplexity ve diğerleri | MCP sunucusu olarak `https://mcp.imzala.net/mcp` adresini ekleyin (Streamable HTTP). |

İlk kullanımda imzala.net giriş sayfası açılır: e-postanızı yazın, gelen 6 haneli kodu girin ve izin verin. Giriş ekranını desteklemeyen araçlar için [mcp.imzala.net/anahtar](https://mcp.imzala.net/anahtar) adresinden kişisel anahtar alınır ve `Authorization: Bearer imz_…` başlığıyla kullanılır.

### DeepSeek Harness

DeepSeek Harness uzak MCP sunucusuna giriş ekranıyla bağlanamaz; kişisel anahtar kullanılır.

1. [mcp.imzala.net/anahtar](https://mcp.imzala.net/anahtar) adresinden anahtarınızı alın. Anahtar `imz_` ile başlar.
2. Depoyu indirip açın ve PowerShell'de şunu çalıştırın: `powershell -ExecutionPolicy Bypass -File deepseek-harness\kur.ps1`
   Betik `~/.dsh/profiles/desktop/cordis.patch.yml` dosyasının yedeğini alıp imzala girdisini ekler. Skill'leri `~/.dsh/skills` altına kopyalar, kısa kuralları `~/.dsh/AGENTS.md` dosyasına yazar ve anahtarı sorar.
3. DeepSeek Harness'tan tamamen çıkıp uygulamayı yeniden açın. Pencereyi kapatmak yetmez, çünkü uygulama arka planda çalışmaya devam eder. Sistem tepsisindeki simgeye sağ tıklayıp Çıkış'ı (Quit) seçin. Aletler `mcp__imzala__ictihat_ara` gibi adlarla görünür.
4. Anahtarı değiştirdiğinizde betiği `-AnahtarYenile` ile yeniden çalıştırın, sonra uygulamadan yine tamamen çıkıp açın.

Anahtar yalnız `IMZALA_ANAHTAR` kullanıcı ortam değişkeninde durur. Yapılandırma dosyasına ya da sohbete yazılmamalıdır.

Elle kurmak isterseniz:
- `deepseek-harness/cordis.patch.yml` içeriğini profilinizin `cordis.patch.yml` dosyasının sonuna ekleyin.
- `skills/` altındaki klasörleri `~/.dsh/skills/` altına kopyalayın.
- `IMZALA_ANAHTAR` adında bir kullanıcı ortam değişkeni tanımlayın.

## Ne gönderir, ne saklar

- Eklenti yalnız `https://mcp.imzala.net/mcp` adresine bağlanır. Kanca ve yerel sunucu içermez.
- `md2udf.py` dönüştürücüsü Python'un kendi kütüphaneleriyle çalışır, ağa bağlanmaz ve yalnız bir dilekçe UDF'ye çevrilirken çalışır.
- `deepseek-harness/kur.ps1` yalnız DeepSeek Harness kurulumunda elle çalıştırılır ve ağa bağlanmaz. Önce yedek alır, sonra `~/.dsh` altındaki dosyaları değiştirir. İsterseniz `IMZALA_ANAHTAR` kullanıcı ortam değişkenini de yazar.
- Arama aletlerinin sorgu metni sunucuda kaydedilmez. Derin araştırmada sorunun ilk 300 karakteri iş kaydına yazılır ve araştırma Google Gemini ile yürütülür.
- Ayrıntı: [API gizlilik bildirimi](https://imzala.net/api-gizlilik) · [API kullanım koşulları](https://imzala.net/api-kosullar)

Hizmet ücretlidir; her yeni hesap 14 günlük denemeyle başlar. Hesap ve planlar: [imzala.net/yapay-zeka](https://imzala.net/yapay-zeka)

## Destek

Sorular ve sorun bildirimi için: [imzala.net/yardim](https://imzala.net/yardim). Gizlilik politikası: [imzala.net/api-gizlilik](https://imzala.net/api-gizlilik).

## English

This plugin connects AI tools to the imzala.net Turkish case-law and legislation archive, updated daily, through a remote MCP server at `https://mcp.imzala.net/mcp` (26 tools; nothing is written to the archive). The same content ships in several formats side by side: Agent Plugins (`plugin.json`, `mcp.json`, `skills/`), Google Antigravity (`.antigravity-plugin/plugin.json`, `mcp_config.json`, `rules/AGENTS.md`), Gemini CLI (`gemini-extension.json`, `rules/AGENTS.md`) and DeepSeek Harness (`deepseek-harness/`: a `cordis.patch.yml` fragment that connects with a personal API key, plus an installer script). It includes a research-method skill, a Turkish petition-writing skill with a Markdown-to-UDF converter (standard-library Python, no network access) and an onboarding skill. Sign-in is by e-mail code (OAuth 2.1 with dynamic client registration and client ID metadata documents); tools without OAuth can use a personal API key as a Bearer token. The service is paid and starts with a 14-day trial. The content is in Turkish.

<!-- Bu bölüm asimokat/imzala-claude-eklenti README'sindeki İngilizce bölümle aynıdır; ikisi birlikte güncellenir. -->
### Tools

The server exposes 26 tools. Twenty-five are read-only (`readOnlyHint: true`). `arastirma_baslat` is not read-only: each call starts a deep-research job and uses 10 units of the account's monthly quota. It deletes or changes nothing, and no tool writes to the archive. Tool descriptions and parameters are in Turkish.

| Tool | What it does | Read-only |
|---|---|---|
| `ictihat_ara` | Keyword search across 11.6 million decisions (Court of Cassation, Council of State, Constitutional Court, ECtHR, Court of Accounts, regional and first-instance courts, tax rulings, and regulatory boards). Filters by court, year, civil or criminal branch, outcome, document type and the statute article a decision relies on. Each hit has the citation, a document ID, a snippet and the official source link. | yes |
| `ictihat_semantik` | Semantic search: takes a plain-language sentence and finds decisions close in meaning even when the words differ (vector index of 28.7 million passages). | yes |
| `karar_getir` | Returns a decision (or open-access `CC BY` / `CC0` article) by document ID: the operative part (default), the passage around a given term, or the full text in pages, headed by the citation and the official source link. | yes |
| `kunye_dogrula` | Checks whether a citation exists (zero quota cost). From the docket and/or decision number it returns the real court, date, outcome and source link, flags a court or date that does not match, and lists near matches when the citation is not found. | yes |
| `alinti_dogrula` | Deterministically verifies whether a quoted sentence appears word-for-word in the target decision (`...` ellipses and `[...]` brackets supported), highlights any added/omitted words, and flags whether the quote sits in the binding majority reasoning/holding or in a non-binding dissenting opinion (`karşı oy` / `muhalefet şerhi`) (zero quota cost). | yes |
| `metinden_atif_denetle` | Bulk-audits an entire petition, brief, expert report, or legal memo (up to 50,000 chars) in a single call: extracts all case citations, surrounding verbatim quotes, and statute references; checks existence, court/date match, verbatim accuracy, and dissenting-opinion traps; and drafts court-ready objection language for defective citations (zero quota cost). | yes |
| `mevzuat_ara` | Searches Turkish legislation (statutes, decree-laws, presidential decrees, regulations) by title, law number, or topic, returning full title, enactment and Official Gazette dates, and top matching articles. | yes |
| `mevzuat_icinde_ara` | Searches inside a specific statute or regulation for terms and lists matching articles with snippets. | yes |
| `mevzuat_getir` | Retrieves the verbatim text of specific article(s) (including provisional, additional, andbis/repeated articles such as `344`, `Ek 1`, `Geçici 2`, or comma-separated `343,344,345`), table of contents, or paged text of a statute or regulation. | yes |
| `sure_hesapla` | Deterministic procedural and enforcement deadline calculator under HMK, CMK, İYUK, İİK (`Arts. 62, 78, 89, 106, 168`), and VUK/6183, accounting for electronic service (`UETS +5 days`), judicial recess (`adli tatil`), financial recess (`mali tatil`), suspended days (`duran_gun`), weekends, official holidays, and 2024–2035 religious holidays. | yes |
| `hukuk_hesapla` | 19-mode deterministic legal & tax calculator: tiered statutory/commercial/public interest (`3095`, `6183`, `VUK`, plus `TBK Art. 100` partial-payment deduction), 2026–2027 attorney fee schedule (`AAÜT`), 2026 mediation fee schedule & deadlines (`AAT` / `HUAK`), labor receivables (`1475 Art. 14` severance, `4857` notice, annual leave, overtime/UBGT), `TRH-2010` actuarial bodily-injury/dependency damages (`aktuerya`), matrimonial property regime (`TMK Arts. 218–241` DAPA/surplus & mortgaged asset ratio), statutory inheritance & reserved shares (`TMK Arts. 495–506` exact fractions), criminal & civil statute of limitations (`TCK Arts. 66–68`, `TBK`, `KTK Art. 109`), enforcement cover sheet (`icra_kapak`), `TBK Art. 344` CPI rent increase (`kira_artis`), 12-month cumulative payroll & employer SSI cost (`bordro`), shareholder/cash `adat` interest, corporate tax & `KKEG` (`kurumlar_vergisi`), 2026 court/enforcement fees, `SMM`, VAT withholding, and Law No. 5275 criminal sentence execution (`infaz`, `infaz_ictima`, `infaz_lehe`). | yes |
| `karar_atiflari` | Bidirectional decision-to-decision citation graph across the Court of Cassation (`Yargıtay`, `HGK`, `İBK`), Council of State (`Danıştay`), Regional Courts of Appeal (`BAM`), and Constitutional Court (`AYM`): lists both later decisions citing a given decision and earlier decisions it cites. | yes |
| `benzer_kararlar` | Lists decisions that rest on the same legal grounds as a given decision, or later citing decisions (`atifYapanlar`). | yes |
| `kurum_karari_ara` | Unified search across 21 regulatory boards and public institutions, including `BTK` (Information and Communication Technologies Authority), `HSK` (Council of Judges and Prosecutors), `TBB`, `Ticaret Sicili Gazetesi` (`TTSG`), Competition Authority, Public Procurement Authority (`KİK`), Data Protection Authority (`KVKK`), `BDDK`, `SPK`, Court of Accounts (`Sayıştay`), Ombudsman (`KDK`), `TİHEK`, Advertising Board, Tax Administration rulings (`GİB`), `SGK`, `MASAK`, `KGK`, and `TÜRMOB`. | yes |
| `aym_ara` | Dedicated Constitutional Court (`Anayasa Mahkemesi`) search with filters for individual application vs. norm review and violation/annulment outcomes. | yes |
| `aihm_ara` | Dedicated European Court of Human Rights (`ECtHR / AİHM`) search prioritizing official Turkish translations. | yes |
| `madde_haritasi` | For a statute article (for example `hmk` 107), shows how the decisions relying on it are distributed: which courts, outcome rates and the trend by year. Returns aggregate counts, not individual decisions. | yes |
| `doktrin_ara` | Searches 98,651 theses and law-journal articles. Returns title, citation, abstract and link for copyrighted works (`FSEK Art. 35`), and enables full-text access via `karar_getir` for verified open-access (`CC BY` / `CC0`) articles. | yes |
| `resmi_gazete_ara` | Full-text search of the Official Gazette of the Republic of Türkiye from 27 June 2000 onward: more than 110,000 documents, including notices. | yes |
| `turkpatent_bulten_ara` | Searches the official bulletins of the Turkish Patent and Trademark Office (`TÜRKPATENT`): Trademark, Design, Patent/Utility Model, Geographical Indication, and Public Notification bulletins, returning publication dates, statutory objection deadlines under Industrial Property Code No. 6769 (`SMK`), full-text matches, and official PDF links. | yes |
| `hukuk_gundemi` | Legislative agenda: bills before the Turkish Parliament with their status, recent amendments published in the Official Gazette and legal-press headlines, each in the source's own words. | yes |
| `veri_getir` | Official figures used in legal calculations: the central bank's advance and rediscount interest rates, price indices (consumer, producer, construction and services), exchange rates for 43 currencies, tax calendar, VAT rates, public late-payment/deferral rate history, 22 official statutory threshold/rate tables (`cetvel`: severance cap, minimum wage, social security bases, administrative fines, revaluation rate, etc.), and TÜRKPATENT bulletin deadlines, with the source named. | yes |
| `hukuk_rehberi` | Zero-quota methodology and formatting guide covering Turkish case-law research, legislation lookup, deadline/fee calculation, petition drafting, UYAP `.udf` XML specification, and the 228-app / 145-workflow SMMM/YMM & UYAP Portal Atlas (`konu="portallar"`). | yes |
| `abonelik_karti` | Returns the signed-in account's plan, remaining quota, and renewal dates (zero quota cost). | yes |
| `arastirma_baslat` | Starts a deep-research job for a broad legal question and returns a job ID. The report is usually ready in about 4 minutes and ties every claim to a verified citation and a verbatim quote. | **no**: starts a job and uses quota |
| `arastirma_sonuc` | Returns the report of a deep-research job by its job ID. While the job is still running, it waits up to 40 seconds and then returns the progress. | yes |

### Connecting from any MCP client

- Endpoint: `https://mcp.imzala.net/mcp` (full 26-tool archive, OAuth 2.1 / Bearer key)
- Zero-auth public calculator endpoint: `https://mcp.imzala.net/hesaplama` (exposes `sure_hesapla` and 19-mode `hukuk_hesapla` with no sign-in required)
- Transport: Streamable HTTP
- Authorization: OAuth 2.1 with sign-in by e-mail code, or a personal API key sent as a Bearer token
- MCP Registry name: `net.imzala/ictihat`
- Glama connector: [![imzala.net MCP connector](https://glama.ai/mcp/connectors/net.imzala/ictihat/badges/score.svg)](https://glama.ai/mcp/connectors/net.imzala/ictihat)
- Product Hunt: [![imzala.net on Product Hunt](https://api.producthunt.com/widgets/embed-image/v1/featured.svg?post_id=1332561&theme=neutral)](https://www.producthunt.com/products/imzala-net?embed=true&utm_source=badge-featured&utm_medium=badge&utm_campaign=badge-imzala-net)
- Google Workspace Add-on (Gmail, Docs, Sheets, Calendar) — available from the Google Workspace Marketplace: [![Get it from the Google Workspace Marketplace](https://workspace.google.com/static/img/marketplace/en/gwmBadge.svg)](https://workspace.google.com/marketplace/app/imzalanet_legal_tax_tr/493099381807)
  <sub>Google Workspace Marketplace and the Google Workspace Marketplace logo are trademarks of Google LLC.</sub>

Clients that support remote servers and OAuth need only the URL; they start the sign-in on first use. The configuration format depends on the client. A common form:

```json
{
  "mcpServers": {
    "imzala": { "url": "https://mcp.imzala.net/mcp" }
  }
}
```

VS Code (`.vscode/mcp.json`) uses `"servers"` and `"type": "http"` for the same entry. In Claude Code: `claude mcp add --transport http imzala https://mcp.imzala.net/mcp`.

Clients that can only start local (stdio) servers can use the `mcp-remote` bridge, which opens the same browser sign-in:

```json
{
  "mcpServers": {
    "imzala": { "command": "npx", "args": ["-y", "mcp-remote@0.1.37", "https://mcp.imzala.net/mcp"] }
  }
}
```

### Sign-in with an e-mail code (OAuth 2.1)

What the user sees:

1. The client opens an imzala.net page in the browser.
2. The user types an e-mail address. A 6-digit code is sent to it. The code is valid for 10 minutes and allows 5 attempts.
3. The user enters the code. A consent page names the requesting application, and the user clicks **İzin ver** (Allow).
4. The browser returns to the client, which receives its tokens.

There is no password. A new e-mail address gets an account automatically, starting with a 14-day trial. After the first sign-in the browser keeps a 30-day cookie, so connecting another application from the same browser skips the code; the consent click is still required. The user can turn the cookie off on the consent page. Limits: 5 codes per hour and 10 per 24 hours for one e-mail address, and 20 per hour from one IP address.

For client developers:

- An unauthenticated request to `/mcp` returns `401` with `WWW-Authenticate: Bearer resource_metadata="https://mcp.imzala.net/.well-known/oauth-protected-resource/mcp", scope="ictihat"`.
- Authorization server metadata: `https://mcp.imzala.net/.well-known/oauth-authorization-server`
- Client registration: Dynamic Client Registration (RFC 7591) at `https://mcp.imzala.net/register`, or a Client ID Metadata Document (an HTTPS URL used as `client_id`). Public clients only (`token_endpoint_auth_method: none`).
- Authorization code flow with PKCE, `S256` only. Scopes: `ictihat`, plus `offline_access` for a refresh token. Resource indicator, if sent: `https://mcp.imzala.net/mcp`. Redirect URIs must be HTTPS or loopback HTTP (`localhost`, `127.0.0.1`, `[::1]`).
- Access tokens last 1 hour. Refresh tokens last 30 days and are replaced at each use.

### Personal API key (clients without OAuth)

1. Open https://mcp.imzala.net/anahtar and sign in with the e-mail code.
2. Create a key. It starts with `imz_` and is shown only once. When creating a new key you can revoke the old ones.
3. Send it with every request as a Bearer token in the `Authorization` header. Enter the key where the client keeps secrets, such as its token or header field, together with the server URL above.

Keep the key out of repositories and shared configuration files. Clients with OAuth support sign in with the e-mail code and need no key or header.

### Check the connection

Call `kunye_dogrula` with `esas` `2023/1532` and `karar` `2024/250`. The answer should report Yargıtay 3. Hukuk Dairesi (Court of Cassation, 3rd Civil Chamber), 18.01.2024, ONAMA (affirmed).

Support: https://imzala.net/yardim · Privacy policy: https://imzala.net/api-gizlilik · Terms of use: https://imzala.net/api-kosullar

## Lisans

MIT, bkz. [LICENSE](LICENSE). Lisans yalnız bu depodaki eklenti dosyalarını kapsar; imzala.net hizmeti ve arşiv içeriği [kullanım koşullarına](https://imzala.net/api-kosullar) tabidir.
