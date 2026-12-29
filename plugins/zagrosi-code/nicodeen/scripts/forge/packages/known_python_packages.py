"""The most downloaded packages of PyPI, to tell a well-known name from one that only looks like it.

NAMES holds the first 4,000 names, the most downloaded first, counted from PyPI's public download log for September to December 2026:
`SELECT project, sum(count) AS c FROM pypi.pypi_downloads_per_month WHERE month >= '2026-09-01' GROUP BY project ORDER BY c DESC` on ClickPy.
"""

NAMES = """
boto3 packaging typing-extensions idna certifi urllib3 charset-normalizer requests cryptography pyyaml cffi pluggy pygments python-dateutil pycparser pydantic pydantic-core
setuptools click numpy anyio six annotated-types botocore typing-inspection pytest iniconfig h11 attrs markupsafe httpx httpcore protobuf s3transfer python-dotenv pyjwt pandas
starlette platformdirs opentelemetry-api jinja2 uvicorn rpds-py pillow jsonschema tzdata pathspec filelock jmespath referencing jsonschema-specifications fsspec aiobotocore
markdown-it-py tomlkit rich multidict mdurl aiohttp yarl pip propcache annotated-doc websockets fastapi frozenlist tqdm googleapis-common-protos sniffio aiosignal
aiohappyeyeballs pydantic-settings python-multipart pyasn1 wrapt pytz google-auth trove-classifiers sqlalchemy greenlet ruff lxml tenacity jiter pyarrow zipp truststore httpx2
httpcore2 pyasn1-modules hatchling pyparsing importlib-metadata scipy regex wheel watchfiles grpcio-status psutil grpcio openai soupsieve openpyxl et-xmlfile google-api-core
opentelemetry-semantic-conventions coverage sse-starlette distro opentelemetry-sdk beautifulsoup4 mcp shellingham mypy-extensions typer dnspython docstring-parser huggingface-hub
cachetools wcwidth colorama proto-plus editables s3fs uvloop pytest-asyncio defusedxml opentelemetry-proto tomli httptools requests-oauthlib networkx more-itertools fonttools
oauthlib virtualenv exceptiongroup pytest-cov opentelemetry-exporter-otlp-proto-common sortedcontainers redis hf-xet werkzeug distlib psycopg2-binary msgpack mako alembic
opentelemetry-exporter-otlp-proto-http tiktoken threadpoolctl requests-toolbelt prompt-toolkit scikit-learn cloudpickle orjson tokenizers email-validator httpx-sse itsdangerous
psycopg pytest-xdist tabulate execnet pypdf psycopg-binary isodate anthropic joblib mypy rsa python-discovery nodeenv matplotlib h2 hpack zstandard hyperframe pyopenssl tzlocal
kiwisolver google-cloud-core azure-core ruamel-yaml opentelemetry-instrumentation websocket-client uv pynacl chardet msal contourpy bcrypt flask cycler keyring langchain
jaraco-functools google-cloud-storage jaraco-classes google-crc32c prometheus-client blinker jeepney sympy google-cloud-bigquery google-genai secretstorage jaraco-context
xlsxwriter librt mpmath google-resumable-media dill identify langchain-core pre-commit jsonpointer decorator narwhals xxhash cfgv gitpython docker grpcio-tools asgiref sentry-sdk
pymupdf authlib deprecated docutils backoff toml smmap traitlets webencodings asn1crypto asyncpg ptyprocess uritemplate joserfc gitdb rapidfuzz azure-identity
opentelemetry-util-http aiofiles flatbuffers pexpect google-api-python-client python-docx msal-extensions playwright jsonpatch onnxruntime google-auth-httplib2 httplib2
fastjsonschema mcp-types executing sqlparse tornado pytest-json-ctrf opentelemetry-exporter-otlp-proto-grpc babel google-auth-oauthlib structlog griffelib gunicorn async-timeout
black pytest-timeout markdown tinycss2 grpc-google-iam-v1 jedi pyzmq ipython parso transformers brotli asttokens paramiko xmltodict pypdfium2 snowflake-connector-python
matplotlib-inline litellm azure-storage-blob pure-eval python-pptx beartype ast-serialize pyproject-hooks reportlab aioitertools stack-data watchdog pyee build cachecontrol
cyclopts python-json-logger jsonref jupyter-core pathable nbformat jsonschema-path pyperclip multiprocess isort debugpy langsmith opentelemetry-exporter-otlp-common rich-rst
croniter types-pyyaml google-cloud-aiplatform py-key-value-aio pytest-mock marshmallow sqlglot cython jupyter-client slack-sdk fastuuid setuptools-scm safetensors lark awscli
awswrangler nest-asyncio uuid-utils poetry-core duckdb databricks-sdk fastmcp loguru typedload uncalled-for caio opentelemetry-instrumentation-asgi xlrd lz4 fastmcp-slim
opentelemetry-instrumentation-fastapi kubernetes tomli-w pymysql aiofile opentelemetry-exporter-http-transport pycryptodome vcs-versioning openapi-pydantic pytokens
types-requests ghapi argon2-cffi-bindings semver termcolor text-unidecode aiosqlite argon2-cffi opentelemetry-instrumentation-requests python-slugify rfc3339-validator cbor2
mdit-py-plugins graphql-core shapely faker types-protobuf pymongo ipython-pygments-lexers mistune mccabe pdfminer-six deprecation wsproto bleach invoke typing-inspect hypothesis
requests-file linkify-it-py arrow llvmlite polars numba toolz comm ruamel-yaml-clib datasets responses mmh3 importlib-resources py4j ipykernel typeguard scramp
opentelemetry-instrumentation-httpx langchain-protocol argcomplete opentelemetry-exporter-otlp durationpy markdownify jsonpath-ng psycopg2 nbclient torch polars-runtime-32
opencv-python-headless smart-open pdfplumber nbconvert pycodestyle antlr4-python3-runtime botocore-stubs google-cloud-secret-manager textual pydantic-extra-types deepdiff
cssselect2 pandocfilters psycopg-pool jupyterlab-pygments plotly backports-zstd langgraph pendulum bracex types-s3transfer installer requests-aws4auth wcmatch langgraph-sdk
click-plugins ormsgpack datadog msrest dulwich langgraph-checkpoint pycryptodomex kombu redshift-connector pymupdf4llm amqp types-toml langgraph-prebuilt pyright zope-interface
billiard pyflakes ty humanize grpclib pg8000 celery click-repl vine aiohttp-retry pkginfo django click-didyoumean av humanfriendly semantic-version absl-py pymupdf-layout
dataclasses-json types-certifi moto tree-sitter pyspark simplejson modal boolean-py license-expression flask-cors json5 ijson synchronicity google-cloud-resource-manager stripe
portalocker colorlog prettytable future posthog triton nltk pygithub webcolors boto3-stubs orderly-set confluent-kafka py cyclonedx-python-lib rich-toolkit temporalio fastapi-cli
phonenumbers packageurl-python ddtrace imageio filetype py-serializable thrift pysocks langchain-openai opentelemetry-instrumentation-threading isoduration pytest-rerunfailures
fakeredis poetry google-cloud-pubsub dateparser fqdn azure-keyvault-secrets bytecode freezegun nexus-rpc crashtest nvidia-nccl-cu13 uri-template cleo types-python-dateutil pyphen
nh3 olefile ecdsa flake8 peewee altair nest-asyncio2 apscheduler limits astroid zopfli json-repair weasyprint pip-requirements-parser inflection tldextract async-lru envier
langchain-text-splitters rfc3986-validator pgvector coloredlogs pylint mypy-boto3-s3 pyotp statsmodels pydyf trio strands-agents testcontainers libcst pymssql pip-api msgspec
graphviz databricks-sql-connector opentelemetry-instrumentation-logging backports-tarfile qrcode pip-audit entrypoints opensearch-py widgetsnbextension grimp
agent-client-protocol omegaconf amazon-ion azure-common claude-agent-sdk cattrs jupyterlab-widgets opentelemetry-instrumentation-sqlalchemy stevedore tinyhtml5 patsy ipywidgets
setproctitle pycountry lazy-loader pbs-installer pytest-split curl-cffi hiredis jupyter-server send2trash opentelemetry-instrumentation-dbapi google-cloud-appengine-logging
cuda-bindings fastapi-cloud-cli google-cloud-firestore types-awscrt ml-dtypes elasticsearch rignore lazy-object-proxy findpython genai-prices logfire-api aioboto3
google-cloud-logging import-linter cuda-pathfinder google-cloud-audit-log pytest-runner opencv-python dask pydantic-ai-slim fastar outcome h5py passlib pydantic-graph
rfc3987-syntax gspread terminado soundfile jupyterlab langchain-google-vertexai snowballstemmer fastavro clickhouse-connect jupyter-events fpdf2 zeep jupyter-server-terminals
opentelemetry-instrumentation-wsgi xgboost strenum partd click-option-group locket cramjam python-jose graphql-relay pyroaring graphene postgrest realtime respx jupyterlab-server
storage3 holidays supabase seaborn notebook pillow-heif unidiff uc-micro-py scikit-image notebook-shim nvidia-cudnn-cu13 langfuse opentelemetry-instrumentation-urllib3 overrides
pyodbc bandit sentencepiece py-partiql-parser jupyter-lsp selenium opentelemetry-instrumentation-django langchain-community ujson db-dtypes gcsfs nodejs-wheel-binaries
nvidia-cublas djangorestframework lupa ply pytesseract inflect pybreaker unidecode supabase-auth boltons opentelemetry-instrumentation-psycopg2 html5lib bidict supabase-functions
mlflow-skinny mashumaro nvidia-nvjitlink appdirs strictyaml aenum questionary sqlmodel events nvidia-nccl-cu12 nvidia-nvshmem-cu13 gevent ninja yamllint types-pytz nvidia-cufft
cuda-toolkit nvidia-cusolver mysql-connector-python nvidia-cuda-nvrtc tifffile diff-cover diskcache nvidia-cusparse simple-websocket cloudpathlib tblib oauth2client
nvidia-cuda-runtime awscrt delta-spark nvidia-cuda-cupti python-engineio python-socketio nvidia-cusparselt-cu13 glom dbt-adapters face opentelemetry-instrumentation-flask
zope-event catalogue python-magic dacite opentelemetry-instrumentation-urllib pytimeparse retry trio-websocket fastcore pyarrow-hotfix pytest-django
opentelemetry-instrumentation-aiohttp-client dbt-common ordered-set imageio-ffmpeg einops griffe opentelemetry-instrumentation-redis nvidia-cufile pyproj datadog-api-client
validators nvidia-nvtx socksio parsedatetime jsonconversion retrying azure-monitor-opentelemetry-exporter mergedeep magika azure-mgmt-core spacy dbt-core requirements-parser
openapi-schema-validator ctranslate2 murmurhash langchain-anthropic pyiceberg snowflake-sqlalchemy thinc factory-boy srsly slowapi docopt blis pymdown-extensions
openapi-spec-validator google-re2 types-setuptools preshed pytest-metadata cymem shortuuid twilio papermill rfc3986 adal google-cloud-monitoring wasabi semgrep markitdown
python-http-client sentence-transformers accelerate time-machine google-cloud-bigquery-storage lightgbm agate sendgrid swifter confection cssselect streamlit mlflow spacy-legacy
pyrsistent spacy-loggers mock weasel django-cors-headers grpcio-health-checking hvac leather universal-pathlib dask-expr elastic-transport gql pytest-env eval-type-backport
ansicolors ua-parser cedarpy dbt-extractor basedpyright cached-property flit-core pandas-stubs fire schema cchardet jupyter-builder azure-storage-queue imagesize pydeck
pathvalidate emoji pybase64 py-spy lxml-html-clean simple-salesforce configargparse maxminddb pybind11 uv-build requests-mock oracledb azure-storage-file-datalake
azure-keyvault-keys sphinx texttable daff yt-dlp dbt-protos maturin great-expectations nvidia-curand pdf2image faster-whisper ua-parser-builtins id snowplow-tracker
opentelemetry-exporter-prometheus types-jsonschema blake3 google-pasta opt-einsum pydot hyperlink alabaster levenshtein langchain-google-genai mammoth aws-requests-auth
python-utils pooch resolvelib whitenoise oscrypto flask-login msoffcrypto-tool hatch-vcs cairocffi genson service-identity py-cpuinfo jwcrypto progressbar2 tld
sphinxcontrib-serializinghtml pywin32 swebench opentelemetry-distro cobble sphinxcontrib-jsmath immutabledict pbr firebase-admin sphinxcontrib-htmlhelp sphinxcontrib-qthelp
sphinxcontrib-applehelp sphinxcontrib-devhelp cron-descriptor torchvision vulture kafka-python nvidia-cudnn-cu12 tensorboard jira natsort pycares pydub mlflow-tracing cairosvg
rdflib wandb ddtrace-internal yfinance cfn-lint oss2 logfire ansible-core nvidia-cublas-cu12 slack-bolt pandas-gbq vcrpy azure-servicebus aiodns sqlalchemy-utils
datamodel-code-generator pypdf2 parse openai-agents langcodes htmldate bs4 feedparser hydra-core youtube-transcript-api lazy-importer opentelemetry-instrumentation-grpc
typer-slim ftfy mkdocs readme-renderer onnx aws-xray-sdk groq django-filter ghp-import courlan bitarray cmake twine langchain-classic pyyaml-env-tag pathlib-abc sagemaker
frozendict trafilatura tox tree-sitter-javascript google-cloud-kms jsonpickle pydata-google-auth pyathena databricks-labs-blueprint types-cachetools nvidia-cuda-nvrtc-cu12 trino
ldap3 pyspnego pyserial nvidia-ml-py opentelemetry-instrumentation-botocore types-urllib3 mkdocs-get-deps types-cffi nvidia-cufft-cu12 pytest-httpx drf-spectacular
nvidia-cusparse-cu12 pytest-html opentelemetry-resourcedetector-gcp nvidia-cusolver-cu12 sounddevice deptry ray asyncssh opentelemetry-propagator-aws-xray skops rich-click
types-redis google-cloud-spanner nvidia-nvjitlink-cu12 aws-lambda-powertools nvidia-cuda-runtime-cu12 django-stubs-ext qdrant-client huey rich-argparse mysqlclient
nvidia-curand-cu12 dockerfile-parse detect-installer prometheus-fastapi-instrumentator formulaic types-pyopenssl mistralai pyclipper ratelimit grpc-interceptor mkdocs-material
interface-meta nvidia-cuda-cupti-cu12 optuna prek jsonlines watchtower pyrfc3339 poetry-plugin-export opentelemetry-semantic-conventions-ai h3 django-extensions pfzy geopandas
readchar sshtunnel icalendar inquirerpy aiokafka opentelemetry-resource-detector-azure incremental neo4j python-hcl2 mini-swe-agent mkdocs-material-extensions python-gitlab
django-storages opencensus-context twisted griffecli aws-cdk-asset-awscli-v1 opencensus paginate msrestazure azure-core-tracing-opentelemetry types-paramiko google-cloud-tasks
pyogrio cronsim nvidia-nvtx-cu12 html2text justext jpype1 makefun soxr backrefs trimesh pip-tools lockfile tree-sitter-typescript constantly ipdb jupyter-console pytest-randomly
google-cloud-speech parameterized automat resend tensorboard-data-server azure-monitor-opentelemetry pywavelets jupyter cachebox fasteners binaryornot django-stubs mypy-boto3-sqs
avro numexpr keyrings-google-artifactregistry-auth pika python-gnupg azure-cosmos tyro jsonpath-python kubernetes-asyncio pytest-repeat pikepdf pydocket syrupy bool-hybrid-array
tree-sitter-python a2a-sdk google-cloud-bigtable opentelemetry-instrumentation-asyncpg rfc8785 chevron pyelftools ollama aiolimiter flask-sqlalchemy dbt-semantic-interfaces
faiss-cpu google-ads toposort polyfactory tree-sitter-bash asyncer python-ulid google-cloud-storage-control cdp-use opensearch-protobufs nvidia-cusparselt-cu12 sseclient-py
django-redis python-levenshtein uritools geoip2 google-cloud-run pydeequ torchmetrics aiosmtplib gremlinpython meson granian xarray launchdarkly-eventsource
opentelemetry-instrumentation-celery dunamai pox mypy-boto3-dynamodb pathos py-vapid geventhttpclient obstore langgraph-checkpoint-postgres langchain-google-community ppft
lightning-utilities argparse gast jax google-cloud-dataproc snowflake-snowpark-python pyqwest keras jaxlib clickhouse-driver asgi-lifespan langdetect azure-mgmt-resource
azure-batch multitasking smdebug-rulesconfig pytest-playwright crc32c tensorflow pyproject-api colorclass pywebpush types-boto3 geographiclib python-snappy pyroscope-io
aiohttp-cors pytest-benchmark kfp uuid7 geopy webauthn puremagic monotonic gcloud-aio-auth line-bot-sdk launchdarkly-server-sdk librosa pytest-socket timm pysftp segno
mypy-boto3-lambda rtree simpleeval junitparser types-deprecated easygui openinference-semantic-conventions patchelf oletools paho-mqtt
opentelemetry-instrumentation-system-metrics types-aiobotocore fuzzywuzzy pytorch-lightning pyrefly sqlfluff rq pyrate-limiter uuid6 gcloud-aio-storage crcmod primp pcodedmp
httpx-ws jellyfish pyinstaller-hooks-contrib inflate64 pyinstaller python-frontmatter wtforms types-aiobotocore-s3 google-adk aiomysql giturlparse altgraph
mypy-boto3-secretsmanager contextlib2 cohere locust pyppmd google-cloud-vision expiringdict py7zr apache-airflow-providers-common-sql pglast acryl-datahub colorful
openinference-instrumentation iso8601 pybcj pandera detect-secrets scantree dirhash minio burner-redis office365-rest-python-client google-cloud-compute multivolumefile
compressed-rtf user-agents ezdxf dependency-injector pylatexenc elevenlabs deltalake python-calamine svix pydantic-evals edge-tts fastparquet blessed memray agent-detector
audioop-lts ffmpeg-python dagster-pipes python-daemon num2words datetime azure-data-tables uvicorn-worker mutagen langchain-aws netaddr ebcdic extract-msg
cloud-sql-python-connector resvg-py azure-ai-documentintelligence http-ece junit-xml roman-numerals adlfs dpath python-bidi feedparser-sgmllib dagster tree-sitter-c meson-python
apprise pyxlsb mypy-boto3-ec2 azure-storage-file-share coolname astor mypy-boto3-cloudformation rank-bm25 jaydebeapi opentelemetry-instrumentation-psycopg rtfde
amplitude-analytics mypy-boto3-sts instructor shap django-debug-toolbar pyinstrument flask-wtf gepa thefuzz dagster-shared xmlsec statsd peft mypy-boto3-rds types-croniter
google-cloud-dlp harbor-rewardkit pycrypto microsoft-kiota-http types-aiofiles django-timezone-field microsoft-kiota-authentication-azure pytest-base-url azure-mgmt-compute
opencv-contrib-python azure-mgmt-storage motor azure-keyvault-certificates google-cloud-trace microsoft-kiota-abstractions slicer firecrawl-anydoc pyproject-metadata sentinels
metricflow pytest-json-report types-openpyxl zizmor google-cloud-texttospeech cloudevents nvidia-cuda-cccl python-crontab google-cloud-translate types-markdown cytoolz pydash
pytzdata google-ai-generativelanguage scikit-build-core protobuf3-to-dict kaleido sqlalchemy-bigquery cel-python dj-database-url c7n-org ag-ui-protocol mongomock
opentelemetry-exporter-gcp-trace atpublic pypika std-uritemplate flower pickleshare xlwt microsoft-kiota-serialization-json tritonclient azure-datalake-store jsonschema-rs etils
deepagents microsoft-kiota-serialization-text prefect bottle korean-lunar-calendar e2b tree-sitter-java scp ansible azure-eventhub astunparse tree-sitter-rust msgraph-core ifaddr
workos pgpy bottleneck browser-harness libclang pkgutil-resolve-name tree-sitter-go red-black-tree-mod restrictedpython google-cloud-dataplex django-environ azure-monitor-query
aliyun-trace aliyun-semantic-conventions pint types-psutil daytona-api-client-async asyncio nvidia-cufile-cu12 daytona-api-client fetch-use arro3-core autobahn mutmut backcall
daytona-toolbox-api-client-async daytona-toolbox-api-client dotenv harbor jsii marshmallow-enum ortools protobuf-py-ext tree-sitter-c-sharp constructs livekit-protocol json-rpc
sqlalchemy-spanner atlassian-python-api txaio tree-sitter-languages elementpath pytest-sugar livekit-api cssutils supervisor flexparser flexcache userpath pyzipper nemo-relay
pypng daytona protobuf-py types-html5lib configparser pamqp publication mypy-protobuf auth0-python striprtf markdown2 dbt-core-experimental-parser jsondiff google-cloud-iam
screeninfo smbprotocol partial-json-parser google-generativeai fabric browser-use types-tabulate types-psycopg2 parse-type python-socks z3-solver standardwebhooks xmlschema
cookiecutter google-cloud-language protego flask-limiter priority tavily-python djangorestframework-simplejwt aws-sam-translator pep517 fastspec
microsoft-kiota-serialization-multipart microsoft-kiota-serialization-form connectrpc dagster-graphql pefile dash w3lib pipenv zstd pyopengl azure-ai-projects
aliyun-python-sdk-core whenever pywin32-ctypes braintrust aiocache click-default-group waitress chromadb funcy databricks-cli parsimonious eth-hash google-cloud-videointelligence
xyzservices eth-utils bazel-runfiles types-boto3-s3 requests-ntlm eth-typing autopep8 deepmerge azure-kusto-data aws-cdk-lib aiormq typesafe-sdk google-cloud-build aio-pika
audioread django-celery-beat fastembed hypercorn dagster-webserver pytest-testmon url-normalize plumbum ddgs uv-dynamic-versioning python3-saml cachelib py-rust-stemmers highspy
google-cloud-container djangorestframework-stubs mando openai-harmony livekit circuitbreaker python-telegram-bot radon mixpanel speechrecognition looker-sdk pprintpp aniso8601
eth-abi mkdocstrings grpcio-reflection mkdocs-autorefs sqlite-vec mkdocstrings-python pyahocorasick apache-airflow-providers-snowflake sh pynndescent
lance-namespace-urllib3-client lancedb fake-useragent jinja2-humanize-extension aws-msk-iam-sasl-signer-python lance-namespace pyluach python-decouple langchain-mcp-adapters
asteval rustworkx rasterio rlp msgraph-sdk django-phonenumber-field numcodecs latex2mathml umap-learn starkbank-ecdsa python3-openid pygtrie python-stdnum poethepoet
apache-tvm-ffi allure-python-commons aws-cdk-asset-node-proxy-agent-v6 strawberry-graphql bedrock-agentcore aws-cdk-cloud-assembly-schema affine marko osqp tokenize-rt pyfiglet
google-cloud-batch python-crfsuite kaitaistruct mangum weaviate-client hexbytes google-cloud-bigquery-datatransfer catboost thriftpy2 bashlex channels titlecase nats-py
openai-whisper django-ipware ciso8601 rouge-score types-tqdm optree types-webencodings types-pymysql opentelemetry-instrumentation-kafka-python func-timeout browser-use-sdk
aliyun-python-sdk-kms asynctest azure-keyvault rdkit editorconfig rapidocr azure-mgmt-authorization codespell sphinx-rtd-theme slackclient dataclasses kestra pyzstd
django-allauth jq bubus opentelemetry-sdk-extension-aws timezonefinder pulumi apache-airflow apache-airflow-providers-common-compat python-oxmsg exa-py pydantic-ai pulp nanoid
dagster-postgres enum-compat phonenumberslite presidio-analyzer mypy-boto3-glue webdriver-manager google-cloud-storage-transfer dbt-snowflake numpy-financial
daytona-analytics-api-client-async daytona-analytics-api-client fastapi-sso databricks-labs-dqx imagehash azure-mgmt-cosmosdb anytree google-cloud-dataform gradio-client
jsbeautifier arabic-reshaper google-cloud-workflows fasttransport addict python-ipware diffusers timeout-decorator unicodecsv zarr tree-sitter-cpp gcloud-aio-bigquery selectolax
dlt jinxed gradio blobfile odfpy pastel firecrawl-py subprocess-tee allure-pytest schedule sphinxcontrib-jquery voluptuous turbopuffer construct eth-keys
opentelemetry-instrumentation-asyncio apache-airflow-providers-ssh tree-sitter-yaml codeowners azure-mgmt-containerregistry dirtyjson docker-pycreds flask-babel
google-cloud-redis django-oauth-toolkit eth-account databricks-connect exchange-calendars eth-rlp dspy llama-index-core opentelemetry-instrumentation-starlette apispec
avro-python3 pyhanko google-cloud-discoveryengine types-aioboto3 svglib probableparsing enum34 docling-core azure-mgmt-datafactory urwid oldest-supported-numpy
disposable-email-domains google-cloud-datacatalog valkey lxml-stubs azure-mgmt-network myst-parser glfw bokeh apache-airflow-providers-mysql grpcio-gcp types-defusedxml
discord-py azure-storage-common usaddress eth-keyfile cross-web publicsuffix2 azure-mgmt-keyvault azure-appconfiguration pydicom jieba azure-mgmt-containerservice
tensorflow-estimator ckzg mujoco torchaudio pyhive nose a2wsgi opentelemetry-instrumentation-pymongo pyhanko-certvalidator sgmllib3k pyhcl shellcheck-py choreographer
functions-framework pydantic-monty pympler publicsuffixlist celery-redbeat github3-py kernels diff-match-patch unittest-xml-reporting lru-dict pyyaml-ft litellm-proxy-extras
ansible-compat clarabel dictdiffer cligj social-auth-core appium-python-client litellm-enterprise opentelemetry-exporter-gcp-monitoring aioresponses orderedmultidict parver scs
python-box cvxpy libtmux furl yt-dlp-ejs opentelemetry-instrumentation-sqlite3 google-cloud-dataflow-client azure-mgmt-monitor stamina imbalanced-learn oci channels-redis
configobj curlify tablib opencensus-ext-azure polib spdx-tools geoalchemy2 python-tds vtk meteorjson google-cloud-orchestration-airflow azure-mgmt-containerinstance
tree-sitter-language-pack zxing-cpp google-cloud-automl gguf google-cloud-memcache azure-search-documents premailer jaxtyping google-cloud-os-login wadler-lindig
backports-asyncio-runner stringcase applicationinsights django-simple-history social-auth-app-django nvidia-cutlass-dsl-libs-base latex2sympy2-extended xgrammar tach
pytest-dotenv yapf arq biopython checkov pyside6-essentials mistral-common pydantic-ai-harness zxcvbn azure-mgmt-web moviepy google-cloud-dataproc-metastore django-otp web3 mpire
pyaml dynaconf expression port-for pyiceberg-core schemathesis sly proglog pyhumps math-verify intervaltree lmnr setuptools-rust hypothesis-graphql namex pipdeptree
nvidia-nvshmem-cu12 rfc3987 azure-functions janus pytest-forked flask-jwt-extended voyageai pytest-order google-analytics-data pydantic-monty-runtime azure-mgmt-msi pylsqpack
opentelemetry-util-genai flask-session harfile dependency-groups google-analytics-admin gprof2dot dbt-postgres aioquic pytest-aiohttp cuda-python donfig daphne ndg-httpsclient
pyarrow-stubs word2number multimethod ultralytics apache-airflow-providers-google tree-sitter-ruby mypy-boto3-ssm opentelemetry-processor-baggage anyascii lmnr-claude-code-proxy
memory-profiler pytest-recording thrift-sasl apache-airflow-providers-smtp yaspin tensorboardx doclang regress django-celery-results pyhocon pyshp azure-mgmt-sql azure-ai-agents
mirakuru ansible-lint shiboken6 banks cuda-core semchunk asgi-correlation-id celery-types pi-heif tree-sitter-php mypy-boto3-bedrock-runtime pygit2 llama-index-workflows logistro
sqlparams apache-airflow-providers-slack flask-caching pymsteams bc-detect-secrets django-model-utils apache-airflow-providers-databricks pydantic-monty-client pycurl
azure-mgmt-redis autoflake docling-parse aiohttp-socks icdiff patch-ng nvidia-cutlass-dsl django-appconf pyaes safehttpx teradatasql django-ninja distributed
opentelemetry-instrumentation-aiokafka mail-parser pex rapidocr-onnxruntime aiomultiprocess llama-index-instrumentation mitmproxy pytest-icdiff blockbuster
apache-airflow-providers-cncf-kubernetes rembg reductoai llguidance pure-sasl bitstring policy-sentry azure-mgmt-cognitiveservices azure-devops pymatting requests-cache
dagster-cloud-cli azure-mgmt-loganalytics opentelemetry-instrumentation-jinja2 google-cloud-datastore flask-appbuilder types-retry pyte patchright django-csp clang-format
types-six structlog-sentry bc-python-hcl2 cloudsplaining pycep-parser pytest-postgresql hatch apache-airflow-providers-http opentelemetry-instrumentation-boto3sqs httpx-aiohttp
lightning ultralytics-thop iso3166 cftime asyncstdlib opentelemetry-exporter-gcp-logging dagster-aws marshmallow-sqlalchemy dbt-spark pathlib polyleven databricks-agents
autoevals jaconv docx2txt atomicwrites azure-mgmt-datalake-store python-on-whales pinecone pip-licenses prance docxtpl scipy-stubs openhands-sdk livekit-agents webob optype
wirerope multipledispatch lingua-language-detector gymnasium bc-jsonpath-ng types-docutils tinytag hubspot-api-client django-axes py-cpuinfo2 pypandoc livekit-blingfire
mypy-boto3-iam formulas azure-mgmt-applicationinsights methodtools pkgconfig schedula editor azure-mgmt-recoveryservices pulumi-aws typing sherpa-onnx fastapi-pagination uamqp
sherpa-onnx-core xmod tom-swe azure-mgmt-recoveryservicesbackup openhands-tools pwdlib opentelemetry-propagator-b3 magicattr geomet docling-ibm-models azure-mgmt-rdbms
facebook-business azure-eventgrid newrelic groovy azure-mgmt-eventhub types-python-slugify compressed-tensors netcdf4 cerberus snowflake-core django-prometheus terminaltables
marshmallow-dataclass azure-nspkg py-key-value-shared dbt-bigquery parsy boto azure-mgmt-servicebus numpy-typing-compat pysbd hatch-fancy-pypi-readme bluetooth-data-tools
elasticsearch-dsl aws-encryption-sdk inquirer vercel-runtime fixedint docling-slim runs segment-analytics-python backports-zoneinfo python-keycloak google-cloud-vectorsearch nox
portkey-ai dbos azure-mgmt-cdn djlint mypy-boto3-ecs click-log mypy-boto3-ecr requests-futures aiologic ipython-genutils openfeature-sdk farama-notifications sql-metadata
pytest-subtests azure-kusto-ingest xai-sdk zeroconf apache-airflow-providers-fab types-simplejson torch-c-dlpack-ext opentelemetry-instrumentation-tortoiseorm pyusb
openlineage-python interegular pytest-httpserver azure-mgmt-eventgrid pydocstyle pyside6-addons torchcodec sqlglotrs multipart outlines-core flask-migrate openapi-python-client
asyncpg-stubs python-rapidjson cmdstanpy dagster-k8s azure-mgmt-search notion-client datasketch apache-airflow-providers-common-io tableauserverclient chdb hjson reactivex
opentelemetry-instrumentation-tornado encutils decli pyairtable azure-mgmt-managementgroups cssbeautifier xhtml2pdf ast-grep-cli capstone onepassword-sdk dbt-databricks
pycomposefile nvidia-cudnn-frontend opentelemetry-instrumentation-aws-lambda django-structlog ua-parser-rs statsig-python-core culsans langgraph-checkpoint-sqlite docling
jupytext grpc-stubs azure-mgmt-trafficmanager prophet pinecone-plugin-interface azure-mgmt-batch azure-mgmt-privatedns safety pytest-bdd intelhex autograd behave check-jsonschema
opentelemetry-instrumentation-langchain googlemaps fastexcel accessible-pygments django-migration-linter tinydb hf-transfer nvidia-cutlass-dsl-libs-cu12 manifold3d pathlib2
gherkin-official deepgram-sdk wasmtime scrapy modelscope pyside6 pdfkit pylance opentelemetry-instrumentation-pika livekit-local-inference azure-mgmt-iothub cadwyn types-pillow
aiostream connexion pipx pycocotools pebble astropy azure-mgmt-appcontainers presidio-anonymizer forbiddenfruit telethon django-formtools robotframework pypandoc-binary
types-beautifulsoup4 mdformat sacrebleu nvidia-cutlass-dsl-libs-cu13 injector logfire-sdk flatten-dict django-anymail click-aliases azure-mgmt-marketplaceordering
azure-mgmt-advisor azure-synapse-artifacts igraph conan knack simple-gcp-object-downloader types-aiobotocore-sqs scapy logbook bitsandbytes awslambdaric flashinfer-python
azure-mgmt-policyinsights types-regex legacy-cgi dagster-cloud hdfs restructuredtext-lint tensorflow-serving-api azure-mgmt-servicefabric python-xlib sagemaker-core google base58
pyjson5 freetype-py opentelemetry-instrumentation-pymysql djangorestframework-csv pystache nvidia-cutlass-dsl-libs-core tox-uv signxml apache-airflow-providers-amazon
azure-graphrbac azure-mgmt-signalr stanio mypy-boto3-sns opentelemetry-instrumentation-openai parallel-web jiwer environs convertdate commitizen django-health-check
opentelemetry-instrumentation-falcon fido2 azure-mgmt-datamigration nameparser azure-ai-inference azure-mgmt-billing opentelemetry-instrumentation-aio-pika zict azure-mgmt-media
opentelemetry-instrumentation-confluent-kafka statsig apache-beam e2b-code-interpreter cadquery-ocp-proxy azure-mgmt-maps azure-mgmt-iothubprovisioningservices
opentelemetry-instrumentation-anthropic azure-mgmt-batchai tensorflow-text google-cloud-documentai azure-mgmt-iotcentral pytest-unordered azure-communication-email optax
pytest-github-actions-annotate-failures sphinx-copybutton tzfpy mitmproxy-rs django-linear-migrations opentelemetry-instrumentation-pyramid casadi casbin betterproto
procrastinate nulltype pdfrw azure-synapse-spark nvidia-nvvm prison pymilvus pdm-backend ibis-framework opentelemetry-instrumentation-mysqlclient shtab nvidia-cuda-nvcc dm-tree
pyunormalize pyerfa clerk-backend-api hishel plaid-python quack-kernels yq nvidia-cuda-crt cadquery-ocp svgwrite pylint-plugin-utils snapshot-restore-py azure-mgmt-apimanagement
google-cloud-alloydb duckduckgo-search cvss inspect-ai recurring-ical-events tree-sitter-json openapi-core geojson unstructured-client types-httplib2 svcs x-wr-timezone
mssql-python openinference-instrumentation-langchain async-generator pymeeus gcovr parsel marisa-trie onnx-ir types-lxml fiona pyloudnorm espeakng-loader
google-cloud-artifact-registry gdown typepy mcap tensorflow-io-gcs-filesystem mbstrdecoder bullmq json-schema-to-pydantic uharfbuzz chdb-core json-merge-patch resampy
zipfile-zstd kazoo httpx-retries alembic-postgresql-enum assemblyai livekit-plugins-silero hijridate tree-sitter-kotlin dagster-dg-cli css-inline
opentelemetry-instrumentation-mysql pysmb pymongo-auth-aws dagster-dg-core ipaddress mypy-boto3-kms tox-uv-bare ip3country pytimeparse2 renderers hf-gradio astropy-iers-data
pytest-check arxiv jdcal dlinfo pytest-random-order greenback types-boto3-ses types-pygments wget standard-aifc standard-chunk pyspellchecker tilelang commonmark lmdb
uncertainties lark-parser h5netcdf prime-pydantic-config dagster-slack yappi aws-bedrock-token-generator deepeval opentelemetry-instrumentation-pymemcache flaky rjsmin fal-client
python-can flask-compress influxdb-client img2pdf multi-key-dict keras-applications pycrdt pyfakefs sqlalchemy-redshift connect-python google-api-python-client-stubs pydispatcher
apache-airflow-providers-imap promise psygnal julius apache-airflow-providers-ftp pytest-factoryboy opentelemetry-instrumentation-cassandra us json-log-formatter cloudscraper
opentelemetry-instrumentation-aiopg azure-mgmt-postgresqlflexibleservers cuda-tile llama-index-embeddings-openai xsdata browserbase opentelemetry-instrumentation-remoulade honcho
azure-ai-ml playwright-stealth dirty-equals lsprotocol drf-spectacular-sidecar zlib-ng piper-tts devtools haversine pyzbar rfc3161-client javaproperties
tree-sitter-embedded-template databricks-labs-lsql easydict python-barcode tensorstore databricks-sqlalchemy click-spinner pylibsrtp pynamodb orbax-checkpoint tree-sitter-swift
python-ldap aiogram tweepy securesystemslib aioice evaluate sphinxcontrib-mermaid hatch-requirements-txt mediapipe gspread-dataframe sphinx-design azure-mgmt-security aiortc
zipstream-ng dparse llama-cloud ibm-db django-two-factor-auth pyod suds-community mypy-boto3-stepfunctions minimal-snowplow-tracker sqlglotc fastapi-mcp mss bpy flit puccinialin
snakeviz jinja2-simple-tags onnxscript apache-airflow-providers-sqlite azure-cli-core ddsketch sarif-om rstr llama-index-llms-openai quart ffmpy language-data pydantic-yaml
dotty-dict tuf concurrent-log-handler comfyui-frontend-package textual-speedups tibs azure-mgmt-appconfiguration py-ecc python-iso639 pykakasi marshmallow-oneofschema
pip-system-certs pystac docker-image-py simsimd comfyui-workflow-templates magic-filter prime-sandboxes azure-mgmt-resource-deployments types-boto3-sqs sqlfluff-templater-dbt
dbt-duckdb textblob pycairo pymemcache anywidget azure-mgmt-hdinsight alive-progress boxsdk jwt flake8-bugbear salesforce-bulk openinference-instrumentation-openai vercel-oidc
isal blosc2 expandvars google-cloud about-time types-boto3-rds yaml-config gensim mypy-boto3-athena usaddress-scourgify pydantic-xml munch langgraph-cli django-import-export
comfyui-workflow-templates-core vercel-headers comfyui-workflow-templates-json azure-mgmt-synapse versioneer onnxruntime-gpu fhir-resources opentelemetry-propagator-jaeger
mypy-boto3-logs apted gotrue qdldl mcp-for-blender gitignore-parser sqlacodegen apify-client comfy-kitchen adbc-driver-manager vllm cx-oracle azure-cognitiveservices-speech
apache-airflow-providers-standard algoliasearch rcssmin prime-tunnel kornia azure-mgmt-mysqlflexibleservers crcmod-plus html-to-markdown email-reply-parser zss pytest-dependency
cassandra-driver nlopt lm-format-enforcer pdpyras rarfile types-boto3-ec2 tree-sitter-elixir opentelemetry-instrumentation-vertexai loro marimo browser-cookie3
types-boto3-dynamodb coincurve livekit-plugins-openai modelscope-hub result portpicker tree-sitter-powershell microsoft-security-utilities-secret-masker free-email-domains
types-ujson opentelemetry-propagator-ot-trace requests-aws-sign redis-py-cluster pypinyin cloudflare depyf types-freezegun mssql-python-odbc python-jenkins json-logic ecs-logging
pygls editdistance flatten-json openlineage-sql pyautogui flupy apache-airflow-core pytweening mapbox-earcut azure-cli-telemetry djangorestframework-dataclasses azure-cli
nanobind clickclick asana pytest-instafail piexif azure-mgmt-subscription typed-ast inputimeout pulumi-command azure-mgmt-redhatopenshift flax tbb configupdater pyhamcrest chess
pygetwindow qtpy uuid lark-oapi grandalf django-hijack openlineage-integration-common pymsgbox tree-sitter-scala types-boto3-lambda azure-mgmt-netapp aiosmtpd wordfreq queuelib
webvtt-py pytest-celery futures pygame biotite pyrect pyscreeze azure-mgmt-sqlvirtualmachine prefect-aws pytest-shard sqlalchemy-jsonfield types-grpcio pyglet pykwalify
azure-keyvault-administration pysaml2 aws-opentelemetry-distro pytest-custom-exit-code unstructured array-api-compat oras django-js-asset aws-secretsmanager-caching python-arango
python-whois cron-converter crewai asciinema nvtx supafunc kfp-server-api azure-mgmt-servicefabricmanagedclusters pusher arviz ccxt asynch kornia-rs azure-synapse-accesscontrol
mouseinfo python-statemachine pywinrm sigstore locate hijri-converter azure-mgmt-imagebuilder azure-mgmt-botservice aws-psycopg2 dataproperty itemadapter
azure-mgmt-extendedlocation azure-synapse-managedprivateendpoints unearth pytest-codspeed rust-just types-markupsafe cloudinary dbus-fast o365 azure-mgmt-servicelinker
sigstore-models types-jinja2 inline-snapshot databricks-pypi1 djangorestframework-api-key itemloaders pytz-deprecation-shim ndindex typst sigstore-rekor-types
google-cloud-pubsublite datadog-lambda timezonefinder-data zc-lockfile opentelemetry-instrumentation-openai-v2 markdown-to-mrkdwn py-deviceid pydantic-handlebars arpeggio
cucumber-tag-expressions asn1 google-cloud-managedkafka pgserver tabledata hashids openfga-sdk pytest-docker kgb albumentations django-polymorphic iterative-telemetry branca
zensical kfp-pipeline-spec braceexpand cheroot flask-socketio opentelemetry-instrumentation-bedrock scandir model-hosting-container-standards pytest-docker-tools
opentelemetry-instrumentation-google-generativeai libsass types-mock tcmlib folium hypothesis-jsonschema django-crispy-forms trame-server pytablewriter repoze-lru
clickhouse-sqlalchemy trame-client pytest-durations hdbcli langgraph-api trame-vtk trame-common wslink capi-param-builder-python opentelemetry-instrumentation-crewai trl
pandas-market-calendars toons pulumi-random alembic-utils trame zenpy pytest-retry flashtext types-boto3-cloudformation alibabacloud-oss-v2 bibtexparser pycron mini-racer
pillow-avif-plugin drf-nested-routers apache-airflow-task-sdk django-silk azure-mgmt-nspkg mypy-boto3-cloudwatch acme jproperties tree-sitter-lua hdbscan vl-convert-python
django-ratelimit influxdb agno drf-yasg language-tags pythonnet spake2 anysqlite fhir-core langgraph-runtime-inmem types-colorama textdistance clr-loader bitstruct
flake8-pyproject tree-sitter-groovy requests-unixsocket opentelemetry-instrumentation-qdrant keyrings-codeartifact sqlalchemy-json fcache unleashclient humming-kernels
strands-agents-tools txtorcon dkimpy inject furo ultralytics-platform cucumber-expressions types-docker pyyaml-include opentelemetry-instrumentation-cohere ziglang magic-wormhole
sparsediffpy mitmproxy-linux mypy-boto3-ses mathruler scim2-filter-parser opencc-python-reimplemented opentelemetry-instrumentation-llamaindex flufl-lock appnope netifaces
azure-keyvault-securitydomain avro-gen3 yamale pkce comfyui-embedded-docs undetected-chromedriver impit appier sgqlc presto-python-client readerwriterlock imagecodecs pystac-core
opentelemetry-instrumentation-ollama opentelemetry-instrumentation-transformers bleak azure-mgmt-resource-deploymentstacks langchain-ollama iterable-io mistral-vibe trame-vuetify
mdformat-gfm opentelemetry-instrumentation-replicate opentelemetry-instrumentation-weaviate opentelemetry-instrumentation-mistralai dagster-docker
opentelemetry-instrumentation-watsonx opentelemetry-instrumentation-together pystac-ext-file pystac-ext-projection pystac-ext-raster pystac-ext-version pystac-ext-xarray-assets
pystac-ext-mlm pystac-ext-label pystac-ext-table pystac-ext-grid pystac-ext-storage pystac-ext-classification pystac-ext-view pystac-ext-item-assets pystac-ext-eo mistletoe
pystac-ext-sat pystac-ext-mgrs pystac-ext-sar pystac-ext-scientific pystac-ext-timestamps pystac-ext-pointcloud pystac-ext-datacube mypy-boto3-kinesis
opentelemetry-instrumentation-sagemaker pystac-ext-render opentelemetry-instrumentation-chromadb opentelemetry-instrumentation-alephalpha alibabacloud-tea-openapi docopt-ng
sphinx-basic-ng vercel opentelemetry-instrumentation-marqo infisicalsdk opentelemetry-instrumentation-lancedb update-checker aiodataloader comtypes phonemizer mem0ai torchao
josepy python-debian pywinpty sphinx-autodoc-typehints cadquery opentelemetry-instrumentation-haystack owlrl tokenspeed-triton apsw opentelemetry-instrumentation-groq cwevals
taskiq snowflake pdm opik pyreadstat azure-mgmt-resource-templatespecs azure-mgmt-resource-deploymentscripts opentelemetry-instrumentation-mcp oyaml
opentelemetry-instrumentation-milvus dash-bootstrap-components llama-index pytest-lazy-fixtures loky opentelemetry-instrumentation-pinecone wikipedia-api backports-strenum
pre-commit-hooks datacompy alibabacloud-credentials opencv-contrib-python-headless tuspy sparkmeasure pydata-sphinx-theme starlette-context async-property eventlet pymupdfb
protovalidate jinja2-ansible-filters snowflake-legacy mimesis runtype django-compressor taskiq-dependencies alibabacloud-tea treescope kokoro-onnx
comfyui-workflow-templates-media-assets-02 google-api perfetto leb128 tables flask-restful pandasql pytest-memray openai-codex-cli-bin querystring-parser
apify-fingerprint-datapoints azure-mgmt-resourcegraph svgelements azure-mgmt-datalake-nspkg envs pymediainfo crowdstrike-falconpy stone pycasbin testfixtures copier pastedeploy
hatchet-sdk duckdb-engine aws-lambda-typing azure-monitor-ingestion dep-logic types-aiobotocore-lambda sagemaker-mlflow pytube tree-sitter-zig chex types-click columnar
pulumi-tls nvidia-cuda-nvdisasm emr-notebooks-magics win32-setctime venusian browserforge traceloop-sdk dataclass-wizard livekit-plugins-elevenlabs pyshacl graphifyy properdocs
casefy openai-codex protoc-gen-openapiv2 dropbox nibabel stringzilla transitions yggdrasil-engine starlette-testclient array-record kagglesdk lameenc evergreen-py ml-collections
tokenspeed-mla composio-client tcolorpy pulumi-gcp filterpy tree-sitter-objc pycognito types-authlib python-jsonpath pylint-django openmed comfy-aimdo xgboost-cpu esptool
application-properties mongomock-motor dogpile-cache gsutil e2b-dockerfile-utils lizard cyclonedx-bom descope redo vobject django-pydantic-field albucore aiocsv python-pkcs11
dbt-redshift easyocr typeshed-client aiohttp-fast-zlib braintrust-core utilsforecast immutables pymarkdownlnt opentelemetry-instrumentation-google-genai openrouter
google-cloud-recaptcha-enterprise tink tree-sitter-julia braintree qh3 django-reversion slackblocks pyvmomi nccl4py pytest-vcr types-aiobotocore-dynamodb hupper
google-cloud-modelarmor redisvl lifelines towncrier prometheus-flask-exporter databricks-pypi2 squawk-cli opentelemetry-instrumentation-openai-agents scalar-fastapi pywebview
analytics-python dbutils html-for-docx opentelemetry-propagator-gcp python-baseconv aws-embedded-metrics fast-depends django-scim2 jcs django-admin-sortable2 sagemaker-studio
uwsgi pyqt5 ase ast-grep-py mdutils dashscope livekit-plugins-deepgram open-clip-torch composio dagster-dbt python-liquid python-nvd3 roman-numerals-py tree-sitter-verilog
apache-airflow-providers-microsoft-mssql marshmallow-union line-profiler jaraco-text html5rdf pulumi-kubernetes tree-sitter-fortran llama-parse dramatiq objsize safety-schemas
types-tzlocal django-countries webargs azure-mgmt-containerregistrytasks iopath nab-index checkdigit laspy funcsigs proxy-tools nab-resolver gnupg linkedin-api-client
opentelemetry-instrumentation-voyageai soda-core latexcodec livekit-plugins-cartesia fastsafetensors google-cloud-recommendations-ai pybtex astral google-cloud-scheduler
scrubadub pyqt5-sip zope-deprecation astronomer-cosmos triad quickjs azure-mgmt-dns keyrings-alt poetry-dynamic-versioning pytest-profiling vercel-cache vercel-internal-telemetry
django-admin-inline-paginator jschema-to-python mizani spglib autograd-gamma types-werkzeug opentelemetry-instrumentation-writer cfn-flip brotlicffi reedsolo crewai-core
crewai-cli scrapy-playwright tantivy plotnine growthbook apify-shared simple-parsing trame-components py-walk django-ses arize-phoenix-otel pynvml pynput retry2 types-networkx
application-file-scanner opentelemetry-instrumentation-agno cma fugue sqlalchemy-stubs scooby types-pyasn1 coreforecast pytest-ordering fasttext python-pam import-deps pyqt5-qt5
dicttoxml ibm-cloud-sdk-core silero-vad nab-provider nab-project camelot-py app-store-server-library pygltflib llama-index-readers-file psd-tools skl2onnx coredis adagio
pytest-snapshot sudachidict-core warp-lang geocoder nbstripout ratelim portion pyvis django-object-actions model-bakery rerun-sdk dynamodb-json dataset usd-core sqltrie secure
dagster-celery flask-talisman pyrage pinecone-plugin-assistant nbclassic pyupgrade google-cloud-sql sphinx-autobuild progress yara-python apache-airflow-providers-sftp
docxcompose microsoft-agents-activity submitit chispa s3path commentjson anndata mypy-boto3-apigateway pytorch-metric-learning langchain-experimental
livekit-plugins-noise-cancellation django-loginas azure-mgmt-domainregistration palettable chroma-hnswlib airportsdata cadquery-ocp-novtk ifcopenshell types-bleach pydantic-avro
mido translationstring ulid-py pymodbus xarray-einstats gputil crewai-tools pycollada boostedblob androguard kagglehub rx svgpathtools posthoganalytics mypy-boto3-lakeformation
prometheus-api-client alphashape findspark gemmi mrml aiohttp-jinja2 open3d django-unfold taskipy mcp-proxy-for-aws litestar configcat-client django-cacheops hogql-parser lit
unicorn pvlib comfyui-workflow-templates-media-assets-01 types-boto3-sesv2 apkinspector tree-sitter-toml pyquaternion strawberry-graphql-django pyramid m3u8 requests-sigv4
verifiers starlette-exporter statsforecast sudachipy webdataset sparqlwrapper pyside6-webengine dvc prefect-cloud microsoft-agents-hosting-core mutf8 braintrust-langchain
qtconsole nab-markersets pyqt6-qt6 fasttext-predict argparse-addons stpyv8 django-admin-list-filter-dropdown dbt-clickhouse cloup ariadne fast-simplification drf-exceptions-hog
ossdata dotmap django-pgactivity lazy-model dbl-tempo pep8-naming expecttest jsonata-python fpdf pytest-datadir github-copilot-sdk litestar-htmx anybadge pytest-watcher beanie
opentelemetry-instrumentation-elasticsearch jsonargparse dvc-objects clickhouse-pool django-pglock onnxconverter-common ntplib flask-sock dvc-data google-apitools
types-aiobotocore-secretsmanager sqlalchemy2-stubs complexipy dvc-studio-client pyvista deltalite tree-sitter-sql hogql-parser-rs nebius together django-waffle pixelhog
pyside6-pdf pytest-alembic mypy-boto3-signer keras-preprocessing posthog-hogland coolprop databricks-ai-search django-taggit actionlint-py scmrepo spandrel llama-cloud-services
pystemmer pyobjc-core tensordict pygeohash tinker pyreadline3 pysher hyperopt mssql-python-rs types-aiobotocore-ec2 mongoengine crontab sacremoses plaster-pastedeploy plaster
pyvirtualdisplay nab azure-cosmosdb-table pytest-pretty macholib pynvvideocodec mypy-boto3-xray mypy-boto3-events pyobjc-framework-cocoa django-safedelete connectorx
alibabacloud-endpoint-util embreex pdbr dvc-render logging-azure-rest django-htmx ruyaml compact-json vercel-internal-core dominate graphemeu pyqt6-sip taskiq-redis
sqlalchemy-adapter pysam ajsonrpc aiodocker pagerduty types-passlib boto3-type-annotations flagsmith-flag-engine shrub-py azure-cosmosdb-nspkg dvc-task warcio dvc-http
readability-lxml trustme flagsmith vertica-python faststream moreorless tf-keras backports-functools-lru-cache stagehand pytest-watch pmdarima imapclient agentmail pyqt6
urllib3-future graphframes opentelemetry-instrumentation-openai-agents-v2 googlesearch-python eccodes category-encoders types-aiobotocore-sts fasttext-wheel turbohtml pipecat-ai
gto trailrunner opsgenie-sdk python-semantic-release pyleak better-profanity strip-hints bm25s types-dateparser sqlitedict types-chardet pyvers
opentelemetry-instrumentation-aiohttp-server inscriptis lazy-imports deep-translator jh2 kedro solders pyscaffold databento-dbn pydruid coloraide python-editor
google-search-results replicate aioredis django-postgres-copy skypilot pygsheets zipfile-deflate64 molecule circular-dict tensorboard-plugin-wit types-flask sqlakeyset pybase62
lib-detect-testenv sklearn plum-dispatch aioodbc statshog model2vec mkdocs-redirects crccheck azure-storage-file playa-pdf django-auditlog numbers-parser fastwarc
tensorflow-metadata cli-exit-tools nvidia-cublas-cu11 sglang fla-core kopf rauth ephem django-pgtrigger srt ansi2html langchain-postgres xattr perplexityai
django-rest-polymorphic enrich camel-converter elastic-apm saxonche evdev crawl4ai plotext niquests falcon dpkt frostwork pdf2docx resiliparse whatthepatch esprima
pyre-extensions psycopg-c jsonalias tensorflow-cpu wassima findlibs mozilla-django-oidc twirp git-filter-repo mlx anys swagger-ui-bundle price-parser libusb-package zipcodes
openinference-instrumentation-openai-agents torchsde polyline pyannote-core opentracing flask-shell-ipython apache-airflow-microsoft-fabric-plugin platformio gzip-stream
ansible-runner mcpo enum-tools agent-framework-core types-xmltodict ibm-cos-sdk tsdownsample singer-sdk liccheck bump2version azure-ai-formrecognizer trampoline tabula-py
python-consul nvidia-cudnn-cu11 patito ably botframework-connector proxy-py tree-sitter-html pyannote-metrics botbuilder-schema apache-airflow-providers-microsoft-fabric
keystoneauth1 stdlib-list django-types pyannote-database testpath sklearn-compat brotlipy flask-admin pinecone-client alibabacloud-gateway-spi biotraj django-admin-rangefilter
cleanco tree-sitter-css langchain-groq torchdata datefinder testing-common-database singledispatch mypy-boto3-cognito-idp qwen-vl-utils stactools-met-office-deterministic treelib
jwskate equinox webrtcvad-wheels legacy-api-wrap jsmin typos einx mercantile scikit-base leidenalg setuptools-download tree-sitter-markdown googletrans
alibabacloud-credentials-api binapy eckitlib dataframely detect-test-pollution azure-ai-contentunderstanding xenon cowsay eccodeslib cuid requests-oauth2client gtts asyncmy
flake8-docstrings param backports-datetime-fromisoformat types-boto3-iam types-reportlab habluetooth opensandbox dify-plugin wordcloud types-oauthlib scylla-driver text2num rope
cmd2 python3-xlib zhon pytensor django-widget-tweaks fastapi-users path stdlibs mypy-boto3-schemas mkdocs-macros-plugin watchdog-gevent intuit-oauth ibm-cos-sdk-core collectfasta
pyslang tree-sitter-xml django-vite botbuilder-core flask-restx numpydoc versioningit opentelemetry-instrumentation-boto botframework-streaming fireworks-ai kedro-datasets
interrogate primepy pathlib-mate azure-mgmt-logic taskgroup amazon-textract-response-parser django-libsass wrapt-timeout-decorator yacs objprint awkward colour ytsaurus-client
html-text databricks-dlt pyramid-mako pytest-freezer aiomqtt agnoctl ndjson pytest-circleci-coverage clang glob2 os-service-types praw django-json-widget pgeocode grapheme
microsoft-agents-authentication-msal miniaudio mlx-metal alibabacloud-tea-util docusign-esign awkward-cpp python-lsp-jsonrpc prawcore rtoml meshio gssapi textparser
django-nested-admin pyroscope-otel simple-term-menu pytest-sftpserver pyramid-debugtoolbar super-collections dateutils splunk-sdk geojson-pydantic country-converter grain
valkey-glide sortedcontainers-stubs python-monkey-business hanzidentifier flatdict uipath ebooklib autocommand databricks polling2 python-chess pyramid-jinja2 argh
mkdocs-monorepo-plugin cupy-cuda12x problog scenedetect types-greenlet flask-marshmallow opentelemetry-instrumentation-click rpyc flask-httpauth mdx-truly-sane-lists chonkie
azure-mgmt-devtestlabs livekit-plugins-turn-detector ct3 decopatch py-moneyed aws-sam-cli prefixdate darabonba-core google-cloud-os-config smartsheet-python-sdk jaro-winkler
google-cloud-org-policy viztracer drf-extensions usort amazon-transcribe esp-pylib pysnmp pyquery asteroid-filterbanks docstring-parser-fork django-pgmigrate
azure-mgmt-reservations types-python-jose types-aiobotocore-sns docker-py k8s-agent-sandbox psycogreen torch-pitch-shift django-fernet-fields-v2 codemagic-cli-tools optimum
torch-audiomentations coremltools pytest-timeouts typed-argument-parser csvw pytest-flakefinder swesmith schwifty construct-typing lib3mf mockito soda-core-spark ocpsvg
telnetlib3 google-cloud-asset hyperpyyaml asyncache aws-lambda-builders django-deprecate-fields google-cloud-access-context-manager whoosh edgartools databricks-vectorsearch
build123d mkdocs-git-revision-date-localized-plugin dagster-rest-resources docstring-to-markdown pytest-flask icecream openevals py-ubjson databricks-api pymc kafka-python-ng
pydevd cdk-nag pylibjpeg confusable-homoglyphs nvidia-cuda-runtime-cu11 textfsm safe-pysha3 jsoncomparison algoliasearch-django pyspark-client cel-expr-python trianglesolver
lithic polling azureml-mlflow sparklines databricks-feature-engineering ipympl pyannote-pipeline measurement outlines returns colorcet cloudcruise mux-python ocp-gordon c7n
django-adminplus swe-rex pylibjpeg-openjpeg speechbrain sphinx-click testing-postgresql pdbpp colored awsume llama-index-indices-managed-llama-cloud asynciolimiter pyswisseph
session-info2 bce-python-sdk lief nvidia-cuda-nvrtc-cu11 splink dataclasses-json-speakeasy panel paddleocr google-cloud-parametermanager soda-core-spark-df torch-geometric
inngest decord segments json-stream-rs-tokenizer maison standard-sunau qpsolvers scrapling fancycompleter types-aiobotocore-rds wand fastapi-users-db-sqlalchemy pubchempy
databento djangorestframework-role-filters geonamescache syllapy csp-toolkit azure-mgmt-datalake-analytics find-libpython django-treebeard dishka
comfyui-workflow-templates-media-video flake8-import-order msgpack-types asciitree robotframework-pythonlibcore randomname markdown-exec comfyui-workflow-templates-media-image
flask-mail nccl-extensions ufmt ldaptor node-semver orb-billing paypalrestsdk openinference-instrumentation-claude-agent-sdk pybacklogpy comfyui-workflow-templates-media-other
deepl fs adbc-driver-postgresql types-shapely azure-ai-contentsafety apache-sedona livekit-plugins-google nvidia-cuda-nvcc-cu12 typed-settings vosk pyngrok flask-bcrypt moderngl
lunardate comfyui-workflow-templates-media-api pyobjc-framework-quartz jsonnet teradatasqlalchemy exchangelib mcp-atlassian ahocorasick-rs browsermob-proxy mypy-boto3-elbv2
contextvars pyexcel-io mleap vercel-sandbox glcontext open-webui customerio ragas pyannote-audio pact-python flashinfer-cubin proxy-protocol docformatter pyomo pixelmatch
dohq-artifactory fastapi-limiter ibm-cos-sdk-s3transfer json-stream tree-sitter-regex roman databricks-ai-bridge pymp4 pdoc synapseml alpaca-py types-cryptography lmfit kr8s
verspec prisma ocrmypdf unicodedata2 mypy-boto3-bedrock s3cmd mkdocs-gen-files oslo-utils dbt-athena west mypy-boto3-codebuild contree-sdk calver sunshine-conversations-client
svg-path uptime-kuma-api buildkite-sdk pylibjpeg-libjpeg asyncio-atexit lml tqdm-loggable ruptures dydantic kernels-data chargebee supervision csscompressor sgp4
python-lsp-server llama-index-readers-llama-parse arize-phoenix-client typesense akshare datasketches jsonpath-rw nicegui arsenic cmeel-boost mypy-boto3-autoscaling dbfread
pystray spinners aaaaaaaaa sphinx-tabs clandestined authzed vercel-workers airtable fastcrc openstacksdk ptpython iterfzf shellescape log-symbols pymongocrypt llama-index-cli
pystack creosote seleniumbase python-vagrant lintrunner pytoolconfig trustcall dagster-pandas pulumi-datadog oslo-i18n cog sigfig jsonfield pyqrcode pytest-messenger
types-confluent-kafka lm-eval dnslib graphframes-py box-sdk-gen eigenpy azure-mgmt-consumption scikit-build markdown-to-confluence zipfile36 panzi-json-logic langchain-tests
modin hidapi tableauhyperapi ddt opencc vercel-queue redis-entraid loudness instanttensor sqlite-utils langchain-litellm pyaudio kedro-viz comfy-angle hera pydantic-ai-skills
msgpack-numpy yattag lazrs skillsaw iso4217 pytrends fast-langdetect sqlite-fts4 django-mptt azure-mgmt-notificationhubs
"""
