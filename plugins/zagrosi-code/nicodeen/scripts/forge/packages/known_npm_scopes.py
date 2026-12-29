"""The best-known scopes on npm, and the most downloaded packages in them.

SCOPES holds the scopes with at least three packages among the first 10,000 of npm-high-impact in December 2026, and SCOPED the 1,947
names with a scope among the first 5,000, each scope followed by its packages (https://github.com/wooorm/npm-high-impact, MIT, see NOTICE.md).
"""

SCOPES = """
actions ag-ui ai-sdk algolia amplitude angular angular-devkit angular-eslint ant-design antfu anthropic-ai apidevtools apm-js-collab apollo appium asamuzakjp assistant-ui
ast-grep astrojs atlaskit auth0 aws-amplify aws-cdk aws-crypto aws-sdk azure babel better-auth biomejs braintree bufbuild bugsnag bull-board bundled-es-modules capacitor
changesets chat-adapter chevrotain clerk cloudflare codemirror commitlint composio connectrpc contenthook cspell csstools cucumber cypress datadog discordjs dnd-kit docsearch
docusaurus dotenvx duckdb earendil-works edge-runtime effect electric-sql electron eloqnt emmetio emnapi emotion envelop esbuild eslint eslint-community eslint-react ethereumjs
ethersproject expo expressive-code fastify firebase floating-ui foliojs-fork fontsource fontsource-variable formatjs fortawesome fullcalendar gitbeaker github google-cloud
googleapis graphql-codegen graphql-tools graphql-yoga hapi headlessui hey-api hocuspocus hono huggingface humanfs humanwhocodes iconify img inquirer internationalized intlify
inversifyjs ionic isaacs jest jimp jitl jridgewell jsep-plugin jsonjoy.com keyv langchain langfuse launchdarkly lexical lezer libsql lingui lit livekit loaders.gl lukeed luma.gl
lydell mantine manypkg mapbox maplibre mariozechner mastra mdx-js mediabunny metamask microsoft modelcontextprotocol module-federation motionone msgpackr-extract mui mux napi-rs
nestjs next nivo noble node-minify node-rs nodelib npmcli nuxt nx oclif octokit oozcitak open-draft openai openclaw openfeature opentelemetry orpc orval oslojs otplib oven
oxc-parser oxc-resolver oxfmt oxlint parcel peculiar pierre playwright pnpm poppinss portabletext posthog prisma protobuf-ts protobufjs pulumi radix-ui rc-component react-aria
react-dnd react-email react-google-maps react-hook react-native react-native-community react-navigation react-pdf react-router react-spring react-stately react-types reactflow
redis redocly redux-saga remix-run remotion reown rjsf rolldown rollup rrweb rspack rushstack sanity sapphire scalar scure secretlint segment semantic-release sendgrid sentry
sentry-internal shadcn shikijs sideway sigstore sindresorhus sinonjs slack smithy solana solid-primitives statsig stoplight storybook streamdown stryker-mutator supabase sveltejs
svgr swc swc-node tailwindcss tanstack tauri-apps temporalio testing-library textlint tiptap trpc ts-graphviz tsconfig turbo turf types typescript typescript-eslint ucast uiw
unrs uppy upstash vanilla-extract vercel vis.gl visx vitejs vitest volar vscode vue vueuse wallet-standard walletconnect wdio webassemblyjs webpack-cli whatwg-node workflow wry
xhmikosr xterm yarnpkg zag-js
"""

SCOPED = """
@0no-co graphql.web @aashutoshrathi word-wrap @acemir cssom @actions http-client core io exec github @adobe css-tools @adraffy ens-normalize @agentclientprotocol sdk @ai-sdk
provider provider-utils gateway openai anthropic react google openai-compatible mcp @alcalzone ansi-tokenize @algolia requester-browser-xhr requester-node-http client-common
client-search client-analytics recommend client-personalization requester-fetch monitoring client-query-suggestions client-abtesting ingestion abtesting client-insights @alloc
quick-lru @ampproject remapping @angular core compiler common platform-browser compiler-cli forms cli router @angular-devkit core schematics schematics-cli architect @antfu
install-pkg @anthropic-ai sdk claude-agent-sdk claude-code claude-agent-sdk-linux-x64 claude-code-linux-x64 @apideck better-ajv-errors @apidevtools json-schema-ref-parser
swagger-parser openapi-schemas swagger-methods @apm-js-collab code-transformer tracing-hooks code-transformer-bundler-plugins @apollo client @ardatan relay-compiler @asamuzakjp
css-color dom-selector nwsapi generational-cache @asteasolutions zod-to-openapi @astrojs internal-helpers prism telemetry markdown-satteri compiler-rs compiler-binding compiler
compiler-binding-linux-x64-gnu @aws lambda-invoke-store @aws-cdk cloud-assembly-schema @aws-crypto util sha256-js supports-web-crypto sha256-browser crc32 sha1-browser crc32c
@aws-sdk types token-providers core credential-provider-web-identity credential-provider-node credential-provider-env credential-provider-ini nested-clients
credential-provider-sso credential-provider-http xml-builder signature-v4-multi-region credential-provider-login credential-provider-process middleware-sdk-s3 client-s3
util-endpoints util-user-agent-node middleware-user-agent middleware-host-header region-config-resolver middleware-logger middleware-recursion-detection util-user-agent-browser
util-locate-window s3-request-presigner checksums middleware-flexible-checksums middleware-expect-continue middleware-ssec client-sts middleware-bucket-endpoint client-sso
middleware-location-constraint credential-providers credential-provider-cognito-identity util-arn-parser middleware-websocket client-bedrock-runtime eventstream-handler-node
client-secrets-manager client-sqs middleware-sdk-sqs client-lambda client-dynamodb middleware-endpoint-discovery util-format-url middleware-eventstream lib-storage dynamodb-codec
client-cognito-identity crc64-nvme client-ssm client-kms util-utf8-browser util-dynamodb endpoint-cache lib-dynamodb client-sesv2 client-cloudwatch-logs client-cloudwatch
client-cloudfront client-sns client-ecs @axe-core playwright @azure msal-common core-rest-pipeline abort-controller msal-node core-auth core-util msal-browser logger core-client
core-tracing identity core-lro core-paging core-http-compat storage-blob storage-common core-xml keyvault-common keyvault-keys @azure-rest core-client @babel parser types
helper-validator-identifier code-frame helper-string-parser generator traverse runtime template core helper-compilation-targets helpers helper-module-imports compat-data
helper-module-transforms helper-globals helper-validator-option helper-plugin-utils helper-annotate-as-pure plugin-syntax-jsx helper-create-class-features-plugin
helper-member-expression-to-functions helper-replace-supers helper-skip-transparent-expression-wrappers plugin-syntax-typescript helper-optimise-call-expression
plugin-transform-modules-commonjs plugin-transform-typescript plugin-syntax-import-attributes plugin-transform-react-jsx-source plugin-transform-react-jsx-self preset-typescript
plugin-transform-destructuring plugin-transform-classes helper-create-regexp-features-plugin plugin-syntax-nullish-coalescing-operator plugin-transform-block-scoping
plugin-transform-for-of plugin-transform-arrow-functions plugin-transform-parameters helper-define-polyfill-provider plugin-transform-async-to-generator
plugin-syntax-optional-chaining plugin-transform-class-properties plugin-transform-optional-chaining plugin-transform-shorthand-properties plugin-transform-unicode-regex
helper-wrap-function helper-remap-async-to-generator plugin-transform-nullish-coalescing-operator plugin-transform-template-literals plugin-transform-regenerator
plugin-transform-named-capturing-groups-regex plugin-syntax-object-rest-spread plugin-transform-private-methods plugin-syntax-class-properties
plugin-transform-async-generator-functions plugin-transform-private-property-in-object plugin-transform-object-rest-spread plugin-syntax-optional-catch-binding
plugin-syntax-async-generators plugin-syntax-numeric-separator plugin-syntax-json-strings plugin-transform-class-static-block plugin-syntax-logical-assignment-operators
plugin-transform-optional-catch-binding plugin-transform-export-namespace-from plugin-syntax-top-level-await plugin-transform-logical-assignment-operators
plugin-syntax-import-meta plugin-transform-spread plugin-transform-literals plugin-syntax-private-property-in-object plugin-transform-computed-properties plugin-syntax-bigint
plugin-syntax-class-static-block plugin-transform-function-name preset-env plugin-transform-sticky-regex plugin-transform-property-literals
plugin-transform-member-expression-literals plugin-transform-react-jsx plugin-transform-modules-systemjs plugin-transform-modules-umd plugin-transform-exponentiation-operator
plugin-transform-object-super plugin-transform-typeof-symbol plugin-transform-modules-amd plugin-transform-dotall-regex plugin-transform-duplicate-keys
plugin-proposal-private-property-in-object plugin-syntax-import-assertions plugin-transform-block-scoped-functions plugin-transform-reserved-words
plugin-transform-react-display-name plugin-bugfix-safari-id-destructuring-collision-in-function-expression plugin-transform-new-target
plugin-bugfix-v8-spread-parameters-in-optional-chaining plugin-transform-unicode-escapes plugin-transform-numeric-separator preset-modules plugin-transform-unicode-property-regex
plugin-transform-dynamic-import plugin-bugfix-v8-static-class-fields-redefine-readonly plugin-transform-json-strings plugin-transform-unicode-sets-regex
plugin-transform-react-jsx-development plugin-transform-react-pure-annotations plugin-transform-explicit-resource-management plugin-transform-runtime
plugin-transform-regexp-modifiers plugin-bugfix-firefox-class-in-computed-class-key plugin-syntax-unicode-sets-regex plugin-syntax-decorators
plugin-transform-duplicate-named-capturing-groups-regex plugin-bugfix-safari-class-field-initializer-scope plugin-proposal-decorators preset-react plugin-syntax-dynamic-import
plugin-syntax-flow plugin-transform-flow-strip-types highlight plugin-bugfix-safari-rest-destructuring-rhs-array helper-split-export-declaration
plugin-proposal-export-default-from plugin-syntax-export-default-from plugin-proposal-class-properties helper-function-name helper-simple-access runtime-corejs3
helper-environment-visitor plugin-proposal-object-rest-spread register plugin-transform-react-constant-elements helper-hoist-variables eslint-parser
plugin-proposal-optional-chaining plugin-proposal-nullish-coalescing-operator plugin-proposal-private-methods plugin-syntax-export-namespace-from
plugin-proposal-numeric-separator preset-flow helper-builder-binary-assignment-operator-visitor @balena dockerignore @base-ui utils react @bcoe v8-coverage @better-auth utils
core telemetry prisma-adapter drizzle-adapter memory-adapter mongo-adapter kysely-adapter @better-fetch fetch @biomejs biome cli-linux-x64 cli-linux-x64-musl @blazediff core
@borewit text-codec @braintree sanitize-url @bramus specificity @bruits satteri-linux-x64-gnu @bufbuild protobuf @cacheable utils memory @capacitor core cli @capcut jianying-mcp
@capsizecss unpack @cfworker json-schema @changesets types git parse config cli assemble-release-plan pre changelog-git get-dependents-graph apply-release-plan write read errors
should-skip-package @chevrotain types utils gast cst-dts-gen regexp-to-ast @clack core prompts @clerk shared backend @cloudflare workerd-linux-64 unenv-preset kv-asset-handler
workers-types vite-plugin workers-utils @codemirror search lang-javascript view lang-css lang-json commands theme-one-dark lang-yaml lint lang-markdown lang-sql lang-xml @colordx
core @colors colors @commander-js extra-typings @commitlint types load resolve-extends execute-rule config-validator is-ignored parse cli config-conventional read rules ensure
lint top-level message to-lines format @connectrpc connect @conventional-changelog git-client template @cspotcode source-map-support @csstools css-tokenizer css-parser-algorithms
css-calc color-helpers css-color-parser css-syntax-patches-for-csstree selector-specificity media-query-list-parser selector-resolve-nested postcss-progressive-custom-properties
postcss-cascade-layers postcss-is-pseudo-class postcss-oklab-function postcss-hwb-function postcss-normalize-display-values postcss-stepped-value-functions postcss-unset-value
postcss-font-format-keywords @ctrl tinycolor @cucumber messages gherkin @cypress request @dabh diagnostics @dagrejs graphlib dagre @datadog pprof native-appsec native-metrics
native-iast-taint-tracking libdatadog wasm-js-rewriter browser-core browser-rum-core libdatadog-extras libdatadog-wasm browser-rum @date-fns tz @dimforge rapier3d-compat
@discoveryjs json-ext @dnd-kit utilities accessibility core sortable modifiers @dotenvx dotenvx primitives @drizzle-team brocli @dual-bundle import-meta-resolve @earendil-works
pi-ai pi-telemetry pi-tui pi-agent-core @ecies ciphers @edge-runtime primitives vm @edsdk n1ed-react flmngr-ckeditor5 @egjs hammerjs @electric-sql pglite pglite-tools
pglite-socket @electron get asar notarize universal @electron-internal extract-zip @emnapi runtime core wasi-threads @emotion memoize unitless hash is-prop-valid weak-memoize
utils cache sheet serialize babel-plugin react use-insertion-effect-with-fallbacks styled @envelop instrumentation core types @epic-web invariant @es-joy jsdoccomment @esbuild
linux-x64 linux-arm64 darwin-arm64 win32-x64 darwin-x64 win32-arm64 linux-loong64 android-arm64 linux-arm linux-ia32 win32-ia32 freebsd-x64 freebsd-arm64 openbsd-x64 linux-s390x
linux-riscv64 linux-mips64el android-arm linux-ppc64 android-x64 netbsd-x64 sunos-x64 aix-ppc64 openbsd-arm64 netbsd-arm64 openharmony-arm64 @esbuild-kit core-utils esm-loader
@eslint js core plugin-kit config-array config-helpers object-schema eslintrc compat @eslint-community eslint-utils regexpp @exodus bytes @expo json-file config-plugins plist
config config-types env image-utils require-utils prebuild-config spawn-async package-manager code-signing-certificates osascript metro-config devcert fingerprint cli sudo-prompt
xcpretty schema-utils metro devtools log-box router-server local-build-cache-provider dom-webview metro-runtime inline-modules metro-file-map sdk-runtime-versions vector-icons
@expo-google-fonts material-symbols @faker-js faker @fast-csv format parse @fastify busboy error merge-json-schemas fast-json-stringify-compiler ajv-compiler forwarded proxy-addr
deepmerge cors accept-negotiator static send @firebase util component logger database-types auth-interop-types app-types database app-check-interop-types database-compat auth app
app-compat analytics storage auth-compat firestore app-check remote-config messaging installations messaging-compat storage-compat app-check-compat functions-compat functions
firestore-compat performance firestore-types auth-types remote-config-types messaging-interop-types app-check-types analytics-compat performance-compat functions-types
installations-compat storage-types webchannel-wrapper analytics-types remote-config-compat performance-types ai data-connect installations-types @flmngr flmngr-react @floating-ui
dom core utils react-dom react vue @fontsource inter @fontsource-variable inter @formatjs icu-skeleton-parser icu-messageformat-parser fast-memoize intl-localematcher
ecma402-abstract @gar promise-retry promisify @google genai @google-cloud promisify paginator storage projectify firestore common precise-date pubsub @googlemaps js-api-loader
@graphql-codegen plugin-helpers visitor-plugin-common typescript schema-ast typescript-operations add core cli typed-document-node client-preset gql-tag-operations @graphql-hive
signal @graphql-tools utils merge schema executor-common delegate wrap batch-execute relay-operation-optimizer url-loader executor executor-http optimize graphql-tag-pluck
executor-graphql-ws import graphql-file-loader load code-file-loader executor-legacy-ws json-file-loader github-loader git-loader apollo-engine-loader documents
@graphql-typed-document-node core @grpc proto-loader grpc-js @hapi hoek topo address pinpoint formula tlds @headlessui react @hexagon base64 @hey-api openapi-ts @hono node-server
zod-validator @hookform resolvers @humanfs node core types @humanwhocodes module-importer retry config-array object-schema @iarna toml @iconify types utils @img
sharp-libvips-linux-x64 sharp-linux-x64 colour sharp-libvips-linuxmusl-x64 sharp-linuxmusl-x64 sharp-wasm32 sharp-libvips-linux-arm64 sharp-linux-arm64
sharp-libvips-linuxmusl-arm64 sharp-linuxmusl-arm64 sharp-darwin-arm64 @inquirer type core figures confirm ansi external-editor prompts select input checkbox rawlist password
search expand number editor @internationalized number date string @ionic utils-terminal utils-process utils-subprocess utils-stream @ioredis commands @isaacs cliui ttlcache
fs-minipass brace-expansion balanced-match string-locale-compare @istanbuljs schema load-nyc-config @jest types schemas transform fake-timers environment expect-utils console
test-result source-map reporters test-sequencer globals expect core pattern diff-sequences get-type snapshot-utils create-cache-key-function environment-jsdom-abstract
@joshwooding vite-plugin-react-docgen-typescript @jridgewell trace-mapping sourcemap-codec resolve-uri gen-mapping remapping source-map set-array @js-joda core @js-sdsl
ordered-map @jsdevtools ono @jsep-plugin regex assignment @jsonjoy.com buffers util base64 codegen json-pointer json-pack fs-node-builtins fs-snapshot fs-node-to-fsa fs-node
fs-node-utils fs-print fs-fsa fs-core @juggle resize-observer @keyv serialize bigmap @kurkle color @kwsites file-exists promise-deferred @langchain core @leichtgewicht ip-codec
@levischuck tiny-cbor @lexical list utils selection clipboard html history dragon text rich-text link markdown table plain-text hashtag mark react overflow yjs devtools-core
@lezer common lr json html css highlight javascript yaml markdown xml python @lit reactive-element @lit-labs ssr-dom-shim @livekit protocol @lmdb lmdb-linux-x64 @lovable.dev
vite-plugin-dev-server-bridge @lukeed csprng ms uuid @manypkg find-root get-packages @mapbox node-pre-gyp unitbezier point-geometry vector-tile tiny-sdf jsonlint-lines-primitives
@maplibre maplibre-gl-style-spec geojson-vt vt-pbf mlt @marijn find-cluster-break @mdx-js react mdx @mediapipe tasks-vision @mermaid-js parser @microsoft tsdoc @mixmark-io domino
@modelcontextprotocol sdk core server client ext-apps node @module-federation sdk runtime error-codes runtime-core webpack-bundler-runtime runtime-tools @monaco-editor loader
react @mongodb-js saslprep @msgpack msgpack @msgpackr-extract msgpackr-extract-linux-x64 @mswjs interceptors @mui utils types private-theming system styled-engine material
core-downloads-tracker icons-material x-internals x-date-pickers @napi-rs wasm-runtime canvas canvas-linux-x64-gnu lzma-linux-x64-gnu canvas-linux-x64-musl nice
nice-linux-x64-gnu keyring @neondatabase serverless @nestjs common core platform-express testing schematics mapped-types cli swagger config @next env swc-linux-x64-gnu
eslint-plugin-next swc-linux-x64-musl swc-linux-arm64-gnu @noble hashes ciphers curves @nodable entities @nodelib fs.walk fs.scandir fs.stat @nolyfill is-core-module @npmcli fs
agent promise-spawn git package-json redact run-script node-gyp installed-package-contents name-from-folder map-workspaces move-file arborist metavuln-calculator query @nuxt kit
@nx devkit nx-linux-x64-gnu js workspace @oclif core plugin-help @octokit types openapi-types request-error request endpoint plugin-paginate-rest core graphql auth-token
plugin-rest-endpoint-methods plugin-request-log rest plugin-retry auth-oauth-device oauth-authorization-url oauth-methods auth-oauth-user auth-oauth-app webhooks-types auth-app
plugin-throttling @one-ini wasm @oozcitak util infra url dom @open-draft deferred-promise logger @openai codex @opencode-ai plugin sdk @opentelemetry core resources api-logs
semantic-conventions api instrumentation sdk-trace-base sdk-metrics sdk-logs otlp-transformer otlp-exporter-base sdk-trace context-async-hooks exporter-trace-otlp-http
sdk-trace-node exporter-logs-otlp-http exporter-metrics-otlp-http exporter-trace-otlp-proto otlp-grpc-exporter-base exporter-trace-otlp-grpc exporter-zipkin instrumentation-http
propagator-b3 exporter-logs-otlp-proto exporter-metrics-otlp-proto instrumentation-pg propagator-jaeger exporter-logs-otlp-grpc exporter-metrics-otlp-grpc instrumentation-undici
sdk-node exporter-prometheus sql-common redis-common instrumentation-mongodb instrumentation-mysql instrumentation-ioredis instrumentation-hapi instrumentation-kafkajs
instrumentation-dataloader instrumentation-express instrumentation-amqplib instrumentation-knex instrumentation-mongoose instrumentation-mysql2 instrumentation-graphql
instrumentation-koa instrumentation-tedious instrumentation-generic-pool instrumentation-lru-memoizer instrumentation-fs instrumentation-connect configuration
instrumentation-redis instrumentation-grpc instrumentation-nestjs-core instrumentation-winston instrumentation-bunyan resource-detector-azure resource-detector-gcp
instrumentation-aws-sdk instrumentation-net instrumentation-runtime-node instrumentation-pino resource-detector-aws instrumentation-restify instrumentation-aws-lambda
instrumentation-router instrumentation-cassandra-driver instrumentation-dns instrumentation-memcached auto-instrumentations-node sdk-trace-web resource-detector-container
instrumentation-socket.io resource-detector-alibaba-cloud instrumentation-cucumber instrumentation-oracledb instrumentation-openai propagator-aws-xray
instrumentation-host-metrics @oslojs encoding @oven bun-linux-x64 @oxc-parser binding-linux-x64-gnu binding-linux-x64-musl binding-linux-arm64-gnu @oxc-project types runtime
@oxc-resolver binding-linux-x64-gnu binding-linux-x64-musl binding-linux-arm64-gnu @oxc-transform binding-linux-x64-gnu @oxfmt binding-linux-x64-gnu binding-linux-x64-musl
@oxlint binding-linux-x64-gnu binding-linux-x64-musl plugins binding-linux-arm64-gnu @oxlint-tsgolint linux-x64 @panva hkdf @paralleldrive cuid2 @parcel watcher
watcher-linux-x64-glibc watcher-linux-x64-musl watcher-linux-arm64-glibc @pdf-lib upng standard-fonts @peculiar asn1-schema utils asn1-ecc asn1-x509 asn1-pkcs8 asn1-pfx
asn1-pkcs9 x509 asn1-x509-attr asn1-rsa asn1-csr asn1-cms json-schema asn1-android webcrypto @phenomnomnominal tsquery @phosphor-icons react @pinojs redact @pkgjs parseargs @pkgr
core @playwright test mcp @pmmmwh react-refresh-webpack-plugin @pnpm exe.linux-x64 npm-conf network.ca-file config.env-replace exe.linux-x64-musl exe.linux-arm64 types exe
linux-x64 @polka url @popperjs core @poppinss dumper exception colors @posthog core types browser-common @preact signals-core @prisma get-platform debug fetch-engine engines
engines-version client config instrumentation driver-adapter-utils dev client-runtime-utils query-plan-executor studio-core adapter-pg streams-local @protobufjs utf8 codegen
base64 pool eventemitter fetch float aspromise path inquire @puppeteer browsers @radix-ui react-slot react-primitive react-compose-refs react-context primitive
react-use-layout-effect react-use-controllable-state react-presence react-use-callback-ref react-id react-use-effect-event react-portal react-dismissable-layer react-focus-scope
react-focus-guards react-collection react-direction react-roving-focus react-dialog react-use-size react-arrow react-popper react-use-rect rect react-visually-hidden react-tabs
react-popover react-dropdown-menu number react-menu react-use-previous react-use-is-hydrated react-tooltip react-select react-label react-use-escape-keydown react-toggle
react-separator react-collapsible react-checkbox react-switch react-avatar react-accordion react-radio-group react-scroll-area react-progress react-alert-dialog
react-toggle-group react-slider react-hover-card react-context-menu react-navigation-menu react-aspect-ratio react-toast react-menubar react-toolbar react-accessible-icon
react-form react-password-toggle-field react-one-time-password-field react-icons @react-aria focus interactions utils ssr @react-email render body container head link text button
row hr section column html components preview code-block img tailwind heading markdown font code-inline @react-native normalize-colors codegen js-polyfills babel-plugin-codegen
dev-middleware debugger-frontend gradle-plugin virtualized-lists community-cli-plugin babel-preset debugger-shell assets-registry metro-babel-transformer metro-config asset-utils
@react-native-async-storage async-storage @react-navigation routers core @react-pdf stylesheet font primitives textkit fns types render image layout renderer reconciler
@react-spring core types shared animated rafz @react-stately utils @react-three fiber @react-types shared @redis client json search time-series bloom @redocly ajv openapi-core
config @reduxjs toolkit @remirror core-constants @remix-run router route-pattern @repeaterjs repeater @rolldown pluginutils binding-linux-x64-gnu binding-linux-x64-musl
binding-linux-arm64-gnu plugin-babel binding-linux-arm64-musl binding-darwin-arm64 binding-win32-x64-msvc @rollup rollup-linux-x64-gnu pluginutils rollup-linux-x64-musl
plugin-commonjs plugin-node-resolve plugin-replace plugin-babel rollup-linux-arm64-gnu plugin-terser plugin-json rollup-linux-arm64-musl rollup-darwin-arm64 rollup-win32-x64-msvc
@rspack binding core binding-linux-x64-gnu lite-tapable @rtsao scc @rushstack eslint-patch node-core-library ts-command-line terminal @scalar helpers openapi-types json-magic
types openapi-upgrader @scarf scarf @schematics angular @schummar icu-type-parser @scure base bip39 bip32 @sec-ant readable-stream @selderee plugin-htmlparser2 @semantic-release
error @sentry core node browser conventions opentelemetry react cli server-utils replay browser-utils cli-linux-x64 feedback node-core replay-canvas bundler-plugins types
vercel-edge nextjs babel-plugin-component-annotate utils bundler-plugin-core webpack-plugin server-runtime-injection vite-plugin cloudflare @sentry-internal feedback
replay-canvas replay browser-utils tracing @shadcn registry @shikijs types langs themes engine-oniguruma core engine-javascript vscode-textmate primitive transformers @shuding
opentype.js @sideway formula pinpoint address @sigstore bundle protobuf-specs sign core tuf verify @silvia-odwyer photon-node @simple-git argv-parser args-pathspec @simple-libs
child-process-utils stream-utils @simplewebauthn server browser @sinclair typebox @sindresorhus is merge-streams @sinonjs fake-timers commons samsam @slack types web-api logger
socket-mode @smithy types node-http-handler core signature-v4 fetch-http-handler util-utf8 credential-provider-imds util-buffer-from is-array-buffer protocol-http util-middleware
node-config-provider smithy-client middleware-stack util-hex-encoding util-base64 middleware-endpoint property-provider url-parser middleware-serde util-stream middleware-retry
shared-ini-file-loader config-resolver hash-node util-retry util-defaults-mode-node invalid-dependency middleware-content-length util-defaults-mode-browser util-uri-escape
util-endpoints util-body-length-browser querystring-builder util-body-length-node querystring-parser service-error-classification util-config-provider util-waiter
abort-controller eventstream-codec eventstream-serde-node eventstream-serde-browser md5-js eventstream-serde-config-resolver hash-blob-browser hash-stream-node
eventstream-serde-universal uuid chunked-blob-reader-native chunked-blob-reader middleware-compression @so-ric colorspace @socket.io component-emitter @solana errors codecs-core
codecs-numbers @solid-primitives static-store resize-observer rootless event-listener utils @speed-highlight core @stablelib base64 @standard-schema spec utils @stoplight types
yaml yaml-ast-parser @storybook react-dom-shim icons react global builder-vite addon-docs react-vite addon-a11y csf-plugin addon-vitest addon-links theming components @stripe
stripe-js react-stripe-js @stryker-mutator util @stylistic eslint-plugin @supabase postgrest-js auth-js realtime-js functions-js supabase-js storage-js phoenix ssr node-fetch
@sveltejs acorn-typescript @svgr core babel-plugin-transform-react-native-svg babel-plugin-svg-em-dimensions babel-plugin-replace-jsx-attribute-value plugin-jsx babel-preset
babel-plugin-transform-svg-component babel-plugin-add-jsx-attribute hast-util-to-babel-ast babel-plugin-remove-jsx-attribute babel-plugin-remove-jsx-empty-expression
babel-plugin-svg-dynamic-title plugin-svgo webpack @swc helpers core types counter core-linux-x64-gnu core-linux-x64-musl jest cli core-linux-arm64-gnu @szmarczak http-timer
@tailwindcss oxide node oxide-linux-x64-gnu oxide-linux-x64-musl vite postcss oxide-wasm32-wasi typography oxide-linux-arm64-gnu @tanstack query-core react-query virtual-core
react-virtual store react-store table-core react-table router-core history react-router router-plugin router-utils router-generator virtual-file-routes react-query-devtools
query-devtools devtools-event-client start-plugin-core start-client-core start-storage-context react-start react-start-client react-start-server start-server-core react-start-rsc
start-fn-stubs match-sorter-utils pacer-lite form-core @temporalio common proto @testing-library dom jest-dom react user-event @tiptap core extension-text extension-document
extension-paragraph extension-bold pm extension-hard-break extension-code extension-strike extension-italic extension-heading extension-floating-menu extension-bubble-menu
extension-link extension-underline extension-blockquote extension-code-block extension-list-item extension-bullet-list extension-dropcursor extension-ordered-list
extension-gapcursor starter-kit extensions extension-list react extension-list-keymap extension-horizontal-rule extension-image extension-placeholder extension-table suggestion
extension-text-style extension-text-align extension-mention markdown @tokenizer token inflate @tootallnate once quickjs-emscripten @trpc server @trysound sax @ts-morph common
@tsconfig node14 node10 node16 node12 @tufjs models canonical-json @turbo linux-64 @turf helpers invariant meta @tweenjs tween.js @tybys wasm-util @types node estree react
react-dom json-schema unist chai babel__traverse ms babel__template yargs ws babel__generator babel__core hast aria-query debug send d3-interpolate pg d3-shape d3-time mdast
d3-path trusted-types deep-eql d3-scale d3-color express express-serve-static-core connect serve-static d3-timer yargs-parser istanbul-reports d3-ease istanbul-lib-coverage
body-parser d3-array http-errors range-parser istanbul-lib-report estree-jsx retry lodash use-sync-external-store geojson qs json5 stack-utils prop-types tough-cookie jest mime
d3-selection resolve d3-transition d3-geo semver d3-zoom jsonwebtoken eslint d3-time-format uuid d3-format d3-drag jsdom cors graceful-fs node-fetch eslint-scope
http-cache-semantics normalize-package-data d3-force d3-hierarchy d3-scale-chromatic d3-delaunay d3-quadtree d3-polygon triple-beam d3-fetch d3-brush d3 d3-axis d3-random d3-dsv
d3-contour parse-json d3-dispatch doctrine yauzl whatwg-mimetype mdx aws-lambda pg-pool statuses pako fs-extra ssh2 validator request qrcode react-transition-group caseless
linkify-it js-yaml three markdown-it webxr keyv cookiejar minimatch superagent supertest mdurl set-cookie-parser long methods stats.js cacheable-request raf responselike cookie
luxon mysql http-proxy d3-chord jsesc whatwg-url glob validate-npm-package-name minimist nodemailer bonjour serve-index prismjs html-minifier-terser react-reconciler
sinonjs__fake-timers tedious connect-history-api-fallback bun sockjs katex multer phoenix node-forge web-bluetooth papaparse google.maps react-test-renderer esrecurse bunyan
memcached nlcst sanitize-html shimmer dockerode docker-modem hoist-non-react-statics js-cookie offscreencanvas emscripten lodash-es pdfkit ssh2-streams readable-stream prettier
webidl-conversions leaflet cookie-parser scheduler har-format sax css-font-loading-module hammerjs dom-webcodecs compression dompurify argparse bcryptjs sizzle web-push tmp
canvas-confetti mime-types history better-sqlite3 pngjs mocha oracledb turndown wrap-ansi passport q @typescript typescript-linux-x64 typescript6 typescript-linux-arm64 vfs
@typescript-eslint types typescript-estree visitor-keys scope-manager utils parser tsconfig-utils type-utils eslint-plugin project-service experimental-utils @typespec
ts-http-runtime @ungap structured-clone @unrs resolver-binding-linux-x64-gnu resolver-binding-linux-x64-musl resolver-binding-linux-arm64-gnu @upsetjs venn.js @upstash redis
@urql core @use-gesture core react @valibot to-json-schema @vercel oidc cli-config cli-exec functions nft blob analytics detect-agent sandbox @visx group shape curve scale vendor
point responsive event grid @vitejs plugin-react plugin-vue plugin-react-swc plugin-basic-ssl @vitest spy mocker pretty-format utils expect snapshot runner coverage-v8 ui browser
istanbul-lib-report browser-playwright istanbul-lib-coverage @volar source-map typescript language-core language-service @vscode l10n @vue shared compiler-dom compiler-core
compiler-sfc compiler-ssr reactivity runtime-dom server-renderer runtime-core devtools-api language-core devtools-kit devtools-shared test-utils @vueuse shared core metadata
@webassemblyjs wast-printer wasm-parser wasm-gen wasm-edit utf8 ast helper-wasm-bytecode leb128 wasm-opt helper-buffer helper-api-error helper-wasm-section
floating-point-hex-parser ieee754 helper-numbers @webcontainer env @webgpu types @webpack-cli serve info configtest @whatwg-node promise-helpers fetch node-fetch disposablestack
@workflow serde @wry trie equality context @xhmikosr decompress-tar decompress-tarbz2 decompress-targz decompress decompress-unzip @xmldom xmldom is-dom-node @xstate fsm @xterm
xterm addon-fit @xtuc ieee754 long @xyflow system react @yarnpkg lockfile @yuku-toolchain types @zip.js zip.js @zkochan js-yaml @zone-eu mailsplit
"""
