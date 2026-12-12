/* --------------------------------------- the labs and the agents -- */
// Who the year was worked with: a board for the labs, a sheet of stickers for the agents. They read DATA.labs, DATA.agents
// and DATA.model_count (standup_labs.py). Runs inside wrapped() in template.html, before months.js, and uses its drawing helpers.
// The marks are from LobeHub Icons (github.com/lobehub/lobe-icons, MIT), as published. Each is its owner's trademark and is
// used here only to name that product or company.
const MARKS = {
  claude: '<path clip-rule="evenodd" d="M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18V8.102h-1.49v2.847z"></path>',
  cowork: '<path d="M4.709 15.955l4.72-2.647.08-.23-.08-.128H9.2l-.79-.048-2.698-.073-2.339-.097-2.266-.122-.571-.121L0 11.784l.055-.352.48-.321.686.06 1.52.103 2.278.158 1.652.097 2.449.255h.389l.055-.157-.134-.098-.103-.097-2.358-1.596-2.552-1.688-1.336-.972-.724-.491-.364-.462-.158-1.008.656-.722.881.06.225.061.893.686 1.908 1.476 2.491 1.833.365.304.145-.103.019-.073-.164-.274-1.355-2.446-1.446-2.49-.644-1.032-.17-.619a2.97 2.97 0 01-.104-.729L6.283.134 6.696 0l.996.134.42.364.62 1.414 1.002 2.229 1.555 3.03.456.898.243.832.091.255h.158V9.01l.128-1.706.237-2.095.23-2.695.08-.76.376-.91.747-.492.584.28.48.685-.067.444-.286 1.851-.559 2.903-.364 1.942h.212l.243-.242.985-1.306 1.652-2.064.73-.82.85-.904.547-.431h1.033l.76 1.129-.34 1.166-1.064 1.347-.881 1.142-1.264 1.7-.79 1.36.073.11.188-.02 2.856-.606 1.543-.28 1.841-.315.833.388.091.395-.328.807-1.969.486-2.309.462-3.439.813-.042.03.049.061 1.549.146.662.036h1.622l3.02.225.79.522.474.638-.079.485-1.215.62-1.64-.389-3.829-.91-1.312-.329h-.182v.11l1.093 1.068 2.006 1.81 2.509 2.33.127.578-.322.455-.34-.049-2.205-1.657-.851-.747-1.926-1.62h-.128v.17l.444.649 2.345 3.521.122 1.08-.17.353-.608.213-.668-.122-1.374-1.925-1.415-2.167-1.143-1.943-.14.08-.674 7.254-.316.37-.729.28-.607-.461-.322-.747.322-1.476.389-1.924.315-1.53.286-1.9.17-.632-.012-.042-.14.018-1.434 1.967-2.18 2.945-1.726 1.845-.414.164-.717-.37.067-.662.401-.589 2.388-3.036 1.44-1.882.93-1.086-.006-.158h-.055L4.132 18.56l-1.13.146-.487-.456.061-.746.231-.243 1.908-1.312-.006.006z"></path>',
  codex: '<path clip-rule="evenodd" d="M8.086.457a6.105 6.105 0 013.046-.415c1.333.153 2.521.72 3.564 1.7a.117.117 0 00.107.029c1.408-.346 2.762-.224 4.061.366l.063.03.154.076c1.357.703 2.33 1.77 2.918 3.198.278.679.418 1.388.421 2.126a5.655 5.655 0 01-.18 1.631.167.167 0 00.04.155 5.982 5.982 0 011.578 2.891c.385 1.901-.01 3.615-1.183 5.14l-.182.22a6.063 6.063 0 01-2.934 1.851.162.162 0 00-.108.102c-.255.736-.511 1.364-.987 1.992-1.199 1.582-2.962 2.462-4.948 2.451-1.583-.008-2.986-.587-4.21-1.736a.145.145 0 00-.14-.032c-.518.167-1.04.191-1.604.185a5.924 5.924 0 01-2.595-.622 6.058 6.058 0 01-2.146-1.781c-.203-.269-.404-.522-.551-.821a7.74 7.74 0 01-.495-1.283 6.11 6.11 0 01-.017-3.064.166.166 0 00.008-.074.115.115 0 00-.037-.064 5.958 5.958 0 01-1.38-2.202 5.196 5.196 0 01-.333-1.589 6.915 6.915 0 01.188-2.132c.45-1.484 1.309-2.648 2.577-3.493.282-.188.55-.334.802-.438.286-.12.573-.22.861-.304a.129.129 0 00.087-.087A6.016 6.016 0 015.635 2.31C6.315 1.464 7.132.846 8.086.457zm-.804 7.85a.848.848 0 00-1.473.842l1.694 2.965-1.688 2.848a.849.849 0 001.46.864l1.94-3.272a.849.849 0 00.007-.854l-1.94-3.393zm5.446 6.24a.849.849 0 000 1.695h4.848a.849.849 0 000-1.696h-4.848z"></path>',
  cursor: '<path d="M22.106 5.68L12.5.135a.998.998 0 00-.998 0L1.893 5.68a.84.84 0 00-.419.726v11.186c0 .3.16.577.42.727l9.607 5.547a.999.999 0 00.998 0l9.608-5.547a.84.84 0 00.42-.727V6.407a.84.84 0 00-.42-.726zm-.603 1.176L12.228 22.92c-.063.108-.228.064-.228-.061V12.34a.59.59 0 00-.295-.51l-9.11-5.26c-.107-.062-.063-.228.062-.228h18.55c.264 0 .428.286.296.514z"></path>',
  gemini: '<path d="M16.793 10.358v3.867L7.236 18.82v-2.8l7.751-3.728-7.75-3.728V5.763l9.556 4.595z"></path><path clip-rule="evenodd" d="M19.608 0A4.392 4.392 0 0124 4.392v15.216A4.392 4.392 0 0119.608 24H4.392A4.392 4.392 0 010 19.608V4.392A4.392 4.392 0 014.392 0h15.216zM4.26 1.444A2.816 2.816 0 001.444 4.26v15.48a2.816 2.816 0 002.816 2.816h15.48a2.816 2.816 0 002.816-2.816V4.26a2.816 2.816 0 00-2.816-2.816H4.26z"></path>',
  antigravity: '<path d="M21.751 22.607c1.34 1.005 3.35.335 1.508-1.508C17.73 15.74 18.904 1 12.037 1 5.17 1 6.342 15.74.815 21.1c-2.01 2.009.167 2.511 1.507 1.506 5.192-3.517 4.857-9.714 9.715-9.714 4.857 0 4.522 6.197 9.714 9.715z"></path>',
  grok: '<path d="M9.27 15.29l7.978-5.897c.391-.29.95-.177 1.137.272.98 2.369.542 5.215-1.41 7.169-1.951 1.954-4.667 2.382-7.149 1.406l-2.711 1.257c3.889 2.661 8.611 2.003 11.562-.953 2.341-2.344 3.066-5.539 2.388-8.42l.006.007c-.983-4.232.242-5.924 2.75-9.383.06-.082.12-.164.179-.248l-3.301 3.305v-.01L9.267 15.292M7.623 16.723c-2.792-2.67-2.31-6.801.071-9.184 1.761-1.763 4.647-2.483 7.166-1.425l2.705-1.25a7.808 7.808 0 00-1.829-1A8.975 8.975 0 005.984 5.83c-2.533 2.536-3.33 6.436-1.962 9.764 1.022 2.487-.653 4.246-2.34 6.022-.599.63-1.199 1.259-1.682 1.925l7.62-6.815"></path>',
  opencode: '<path d="M16 6H8v12h8V6zm4 16H4V2h16v20z"></path>',
  anthropic: '<path d="M13.827 3.52h3.603L24 20h-3.603l-6.57-16.48zm-7.258 0h3.767L16.906 20h-3.674l-1.343-3.461H5.017l-1.344 3.46H0L6.57 3.522zm4.132 9.959L8.453 7.687 6.205 13.48H10.7z"></path>',
  openai: '<path d="M9.205 8.658v-2.26c0-.19.072-.333.238-.428l4.543-2.616c.619-.357 1.356-.523 2.117-.523 2.854 0 4.662 2.212 4.662 4.566 0 .167 0 .357-.024.547l-4.71-2.759a.797.797 0 00-.856 0l-5.97 3.473zm10.609 8.8V12.06c0-.333-.143-.57-.429-.737l-5.97-3.473 1.95-1.118a.433.433 0 01.476 0l4.543 2.617c1.309.76 2.189 2.378 2.189 3.948 0 1.808-1.07 3.473-2.76 4.163zM7.802 12.703l-1.95-1.142c-.167-.095-.239-.238-.239-.428V5.899c0-2.545 1.95-4.472 4.591-4.472 1 0 1.927.333 2.712.928L8.23 5.067c-.285.166-.428.404-.428.737v6.898zM12 15.128l-2.795-1.57v-3.33L12 8.658l2.795 1.57v3.33L12 15.128zm1.796 7.23c-1 0-1.927-.332-2.712-.927l4.686-2.712c.285-.166.428-.404.428-.737v-6.898l1.974 1.142c.167.095.238.238.238.428v5.233c0 2.545-1.974 4.472-4.614 4.472zm-5.637-5.303l-4.544-2.617c-1.308-.761-2.188-2.378-2.188-3.948A4.482 4.482 0 014.21 6.327v5.423c0 .333.143.571.428.738l5.947 3.449-1.95 1.118a.432.432 0 01-.476 0zm-.262 3.9c-2.688 0-4.662-2.021-4.662-4.519 0-.19.024-.38.047-.57l4.686 2.71c.286.167.571.167.856 0l5.97-3.448v2.26c0 .19-.07.333-.237.428l-4.543 2.616c-.619.357-1.356.523-2.117.523zm5.899 2.83a5.947 5.947 0 005.827-4.756C22.287 18.339 24 15.84 24 13.296c0-1.665-.713-3.282-1.998-4.448.119-.5.19-.999.19-1.498 0-3.401-2.759-5.947-5.946-5.947-.642 0-1.26.095-1.88.31A5.962 5.962 0 0010.205 0a5.947 5.947 0 00-5.827 4.757C1.713 5.447 0 7.945 0 10.49c0 1.666.713 3.283 1.998 4.448-.119.5-.19 1-.19 1.499 0 3.401 2.759 5.946 5.946 5.946.642 0 1.26-.095 1.88-.309a5.96 5.96 0 004.162 1.713z"></path>',
  google: '<path d="M23 12.245c0-.905-.075-1.565-.236-2.25h-10.54v4.083h6.186c-.124 1.014-.797 2.542-2.294 3.569l-.021.136 3.332 2.53.23.022C21.779 18.417 23 15.593 23 12.245z"></path><path d="M12.225 23c3.03 0 5.574-.978 7.433-2.665l-3.542-2.688c-.948.648-2.22 1.1-3.891 1.1a6.745 6.745 0 01-6.386-4.572l-.132.011-3.465 2.628-.045.124C4.043 20.531 7.835 23 12.225 23z"></path><path d="M5.84 14.175A6.65 6.65 0 015.463 12c0-.758.138-1.491.361-2.175l-.006-.147-3.508-2.67-.115.054A10.831 10.831 0 001 12c0 1.772.436 3.447 1.197 4.938l3.642-2.763z"></path><path d="M12.225 5.253c2.108 0 3.529.892 4.34 1.638l3.167-3.031C17.787 2.088 15.255 1 12.225 1 7.834 1 4.043 3.469 2.197 7.062l3.63 2.763a6.77 6.77 0 016.398-4.572z"></path>',
  xai: '<path d="M6.469 8.776L16.512 23h-4.464L2.005 8.776H6.47zm-.004 7.9l2.233 3.164L6.467 23H2l4.465-6.324zM22 2.582V23h-3.659V7.764L22 2.582zM22 1l-9.952 14.095-2.233-3.163L17.533 1H22z"></path>',
  deepseek: '<path d="M23.748 4.482c-.254-.124-.364.113-.512.234-.051.039-.094.09-.137.136-.372.397-.806.657-1.373.626-.829-.046-1.537.214-2.163.848-.133-.782-.575-1.248-1.247-1.548-.352-.156-.708-.311-.955-.65-.172-.241-.219-.51-.305-.774-.055-.16-.11-.323-.293-.35-.2-.031-.278.136-.356.276-.313.572-.434 1.202-.422 1.84.027 1.436.633 2.58 1.838 3.393.137.093.172.187.129.323-.082.28-.18.552-.266.833-.055.179-.137.217-.329.14a5.526 5.526 0 01-1.736-1.18c-.857-.828-1.631-1.742-2.597-2.458a11.365 11.365 0 00-.689-.471c-.985-.957.13-1.743.388-1.836.27-.098.093-.432-.779-.428-.872.004-1.67.295-2.687.684a3.055 3.055 0 01-.465.137 9.597 9.597 0 00-2.883-.102c-1.885.21-3.39 1.102-4.497 2.623C.082 8.606-.231 10.684.152 12.85c.403 2.284 1.569 4.175 3.36 5.653 1.858 1.533 3.997 2.284 6.438 2.14 1.482-.085 3.133-.284 4.994-1.86.47.234.962.327 1.78.397.63.059 1.236-.03 1.705-.128.735-.156.684-.837.419-.961-2.155-1.004-1.682-.595-2.113-.926 1.096-1.296 2.746-2.642 3.392-7.003.05-.347.007-.565 0-.845-.004-.17.035-.237.23-.256a4.173 4.173 0 001.545-.475c1.396-.763 1.96-2.015 2.093-3.517.02-.23-.004-.467-.247-.588zM11.581 18c-2.089-1.642-3.102-2.183-3.52-2.16-.392.024-.321.471-.235.763.09.288.207.486.371.739.114.167.192.416-.113.603-.673.416-1.842-.14-1.897-.167-1.361-.802-2.5-1.86-3.301-3.307-.774-1.393-1.224-2.887-1.298-4.482-.02-.386.093-.522.477-.592a4.696 4.696 0 011.529-.039c2.132.312 3.946 1.265 5.468 2.774.868.86 1.525 1.887 2.202 2.891.72 1.066 1.494 2.082 2.48 2.914.348.292.625.514.891.677-.802.09-2.14.11-3.054-.614zm1-6.44a.306.306 0 01.415-.287.302.302 0 01.2.288.306.306 0 01-.31.307.303.303 0 01-.304-.308zm3.11 1.596c-.2.081-.399.151-.59.16a1.245 1.245 0 01-.798-.254c-.274-.23-.47-.358-.552-.758a1.73 1.73 0 01.016-.588c.07-.327-.008-.537-.239-.727-.187-.156-.426-.199-.688-.199a.559.559 0 01-.254-.078c-.11-.054-.2-.19-.114-.358.028-.054.16-.186.192-.21.356-.202.767-.136 1.146.016.352.144.618.408 1.001.782.391.451.462.576.685.914.176.265.336.537.445.848.067.195-.019.354-.25.452z"></path>',
  qwen: '<path d="M19.713 2.825h-5.907c0-.251-.066-.503-.196-.728L12.819.728A1.46 1.46 0 0 0 11.559 0h-1.58c-.52 0-1 .275-1.26.728l-2.42 4.19a1.45 1.45 0 0 0 0 1.453l.791 1.37c.26.448.74.727 1.26.727h11.36c.52 0 1-.275 1.26-.728l.79-1.37a1.45 1.45 0 0 0 0-1.451l-.79-1.37a1.46 1.46 0 0 0-1.26-.728zM.195 9.905l2.951 5.115a1.46 1.46 0 0 0-.531.531l-.791 1.37a1.45 1.45 0 0 0 0 1.452l.79 1.37c.26.448.74.727 1.26.727h4.84c.52 0 1-.275 1.26-.728l.79-1.37a1.45 1.45 0 0 0 0-1.451L5.086 7.083a1.46 1.46 0 0 0-1.26-.728h-1.58c-.52 0-1 .276-1.26.728l-.79 1.37a1.45 1.45 0 0 0 0 1.452m15.888 13.367 2.951-5.115c.217.125.469.196.728.196h1.582c.52 0 1-.275 1.26-.728l.79-1.37a1.45 1.45 0 0 0 0-1.451l-2.42-4.191a1.46 1.46 0 0 0-1.259-.728h-1.582c-.52 0-1 .276-1.259.728l-5.678 9.838a1.45 1.45 0 0 0 0 1.452l.79 1.37c.26.448.74.727 1.26.727h1.582c.52 0 1-.275 1.26-.728z"></path>',
  moonshot: '<path d="M1.052 16.916l9.539 2.552a21.007 21.007 0 00.06 2.033l5.956 1.593a11.997 11.997 0 01-5.586.865l-.18-.016-.044-.004-.084-.009-.094-.01a11.605 11.605 0 01-.157-.02l-.107-.014-.11-.016a11.962 11.962 0 01-.32-.051l-.042-.008-.075-.013-.107-.02-.07-.015-.093-.019-.075-.016-.095-.02-.097-.023-.094-.022-.068-.017-.088-.022-.09-.024-.095-.025-.082-.023-.109-.03-.062-.02-.084-.025-.093-.028-.105-.034-.058-.019-.08-.026-.09-.031-.066-.024a6.293 6.293 0 01-.044-.015l-.068-.025-.101-.037-.057-.022-.08-.03-.087-.035-.088-.035-.079-.032-.095-.04-.063-.028-.063-.027a5.655 5.655 0 01-.041-.018l-.066-.03-.103-.047-.052-.024-.096-.046-.062-.03-.084-.04-.086-.044-.093-.047-.052-.027-.103-.055-.057-.03-.058-.032a6.49 6.49 0 01-.046-.026l-.094-.053-.06-.034-.051-.03-.072-.041-.082-.05-.093-.056-.052-.032-.084-.053-.061-.039-.079-.05-.07-.047-.053-.035a7.785 7.785 0 01-.054-.036l-.044-.03-.044-.03a6.066 6.066 0 01-.04-.028l-.057-.04-.076-.054-.069-.05-.074-.054-.056-.042-.076-.057-.076-.059-.086-.067-.045-.035-.064-.052-.074-.06-.089-.073-.046-.039-.046-.039a7.516 7.516 0 01-.043-.037l-.045-.04-.061-.053-.07-.062-.068-.06-.062-.058-.067-.062-.053-.05-.088-.084a13.28 13.28 0 01-.099-.097l-.029-.028-.041-.042-.069-.07-.05-.051-.05-.053a6.457 6.457 0 01-.168-.179l-.08-.088-.062-.07-.071-.08-.042-.049-.053-.062-.058-.068-.046-.056a7.175 7.175 0 01-.027-.033l-.045-.055-.066-.082-.041-.052-.05-.064-.02-.025a11.99 11.99 0 01-1.44-2.402zm-1.02-5.794l11.353 3.037a20.468 20.468 0 00-.469 2.011l10.817 2.894a12.076 12.076 0 01-1.845 2.005L.657 15.923l-.016-.046-.035-.104a11.965 11.965 0 01-.05-.153l-.007-.023a11.896 11.896 0 01-.207-.741l-.03-.126-.018-.08-.021-.097-.018-.081-.018-.09-.017-.084-.018-.094c-.026-.141-.05-.283-.071-.426l-.017-.118-.011-.083-.013-.102a12.01 12.01 0 01-.019-.161l-.005-.047a12.12 12.12 0 01-.034-2.145zm1.593-5.15l11.948 3.196c-.368.605-.705 1.231-1.01 1.875l11.295 3.022c-.142.82-.368 1.612-.668 2.365l-11.55-3.09L.124 10.26l.015-.1.008-.049.01-.067.015-.087.018-.098c.026-.148.056-.295.088-.442l.028-.124.02-.085.024-.097c.022-.09.045-.18.07-.268l.028-.102.023-.083.03-.1.025-.082.03-.096.026-.082.031-.095a11.896 11.896 0 011.01-2.232zm4.442-4.4L17.352 4.59a20.77 20.77 0 00-1.688 1.721l7.823 2.093c.267.852.442 1.744.513 2.665L2.106 5.213l.045-.065.027-.04.04-.055.046-.065.055-.076.054-.072.064-.086.05-.065.057-.073.055-.07.06-.074.055-.069.065-.077.054-.066.066-.077.053-.06.072-.082.053-.06.067-.074.054-.058.073-.078.058-.06.063-.067.168-.17.1-.098.059-.056.076-.071a12.084 12.084 0 012.272-1.677zM12.017 0h.097l.082.001.069.001.054.002.068.002.046.001.076.003.047.002.06.003.054.002.087.005.105.007.144.011.088.007.044.004.077.008.082.008.047.005.102.012.05.006.108.014.081.01.042.006.065.01.207.032.07.012.065.011.14.026.092.018.11.022.046.01.075.016.041.01L14.7.3l.042.01.065.015.049.012.071.017.096.024.112.03.113.03.113.032.05.015.07.02.078.024.073.023.05.016.05.016.076.025.099.033.102.036.048.017.064.023.093.034.11.041.116.045.1.04.047.02.06.024.041.018.063.026.04.018.057.025.11.048.1.046.074.035.075.036.06.028.092.046.091.045.102.052.053.028.049.026.046.024.06.033.041.022.052.029.088.05.106.06.087.051.057.034.053.032.096.059.088.055.098.062.036.024.064.041.084.056.04.027.062.042.062.043.023.017c.054.037.108.075.161.114l.083.06.065.048.056.043.086.065.082.064.04.03.05.041.086.069.079.065.085.071c.712.6 1.353 1.283 1.909 2.031L7.222.994l.062-.027.065-.028.081-.034.086-.035c.113-.045.227-.09.341-.131l.096-.035.093-.033.084-.03.096-.031c.087-.03.176-.058.264-.085l.091-.027.086-.025.102-.03.085-.023.1-.026L9.04.37l.09-.023.091-.022.095-.022.09-.02.098-.021.091-.02.095-.018.092-.018.1-.018.091-.016.098-.017.092-.014.097-.015.092-.013.102-.013.091-.012.105-.012.09-.01.105-.01c.093-.01.186-.018.28-.024l.106-.008.09-.005.11-.006.093-.004.1-.004.097-.002.099-.002.197-.002z"></path>',
  zai: '<path d="M12.105 2L9.927 4.953H.653L2.83 2h9.276zM23.254 19.048L21.078 22h-9.242l2.174-2.952h9.244zM24 2L9.264 22H0L14.736 2H24z"></path>',
  mistral: '<path clip-rule="evenodd" d="M3.428 3.4h3.429v3.428h3.429v3.429h-.002 3.431V6.828h3.427V3.4h3.43v13.714H24v3.429H13.714v-3.428h-3.428v-3.429h-3.43v3.428h3.43v3.429H0v-3.429h3.428V3.4zm10.286 13.715h3.428v-3.429h-3.427v3.429z"></path>',
  meta: '<path d="M6.897 4c1.915 0 3.516.932 5.43 3.376l.282-.373c.19-.246.383-.484.58-.71l.313-.35C14.588 4.788 15.792 4 17.225 4c1.273 0 2.469.557 3.491 1.516l.218.213c1.73 1.765 2.917 4.71 3.053 8.026l.011.392.002.25c0 1.501-.28 2.759-.818 3.7l-.14.23-.108.153c-.301.42-.664.758-1.086 1.009l-.265.142-.087.04a3.493 3.493 0 01-.302.118 4.117 4.117 0 01-1.33.208c-.524 0-.996-.067-1.438-.215-.614-.204-1.163-.56-1.726-1.116l-.227-.235c-.753-.812-1.534-1.976-2.493-3.586l-1.43-2.41-.544-.895-1.766 3.13-.343.592C7.597 19.156 6.227 20 4.356 20c-1.21 0-2.205-.42-2.936-1.182l-.168-.184c-.484-.573-.837-1.311-1.043-2.189l-.067-.32a8.69 8.69 0 01-.136-1.288L0 14.468c.002-.745.06-1.49.174-2.23l.1-.573c.298-1.53.828-2.958 1.536-4.157l.209-.34c1.177-1.83 2.789-3.053 4.615-3.16L6.897 4zm-.033 2.615l-.201.01c-.83.083-1.606.673-2.252 1.577l-.138.199-.01.018c-.67 1.017-1.185 2.378-1.456 3.845l-.004.022a12.591 12.591 0 00-.207 2.254l.002.188c.004.18.017.36.04.54l.043.291c.092.503.257.908.486 1.208l.117.137c.303.323.698.492 1.17.492 1.1 0 1.796-.676 3.696-3.641l2.175-3.4.454-.701-.139-.198C9.11 7.3 8.084 6.616 6.864 6.616zm10.196-.552l-.176.007c-.635.048-1.223.359-1.82.933l-.196.198c-.439.462-.887 1.064-1.367 1.807l.266.398c.18.274.362.56.55.858l.293.475 1.396 2.335.695 1.114c.583.926 1.03 1.6 1.408 2.082l.213.262c.282.326.529.54.777.673l.102.05c.227.1.457.138.718.138.176.002.35-.023.518-.073.338-.104.61-.32.813-.637l.095-.163.077-.162c.194-.459.29-1.06.29-1.785l-.006-.449c-.08-2.871-.938-5.372-2.2-6.798l-.176-.189c-.67-.683-1.444-1.074-2.27-1.074z"></path>',
  minimax: '<path d="M16.278 2c1.156 0 2.093.927 2.093 2.07v12.501a.74.74 0 00.744.709.74.74 0 00.743-.709V9.099a2.06 2.06 0 012.071-2.049A2.06 2.06 0 0124 9.1v6.561a.649.649 0 01-.652.645.649.649 0 01-.653-.645V9.1a.762.762 0 00-.766-.758.762.762 0 00-.766.758v7.472a2.037 2.037 0 01-2.048 2.026 2.037 2.037 0 01-2.048-2.026v-12.5a.785.785 0 00-.788-.753.785.785 0 00-.789.752l-.001 15.904A2.037 2.037 0 0113.441 22a2.037 2.037 0 01-2.048-2.026V18.04c0-.356.292-.645.652-.645.36 0 .652.289.652.645v1.934c0 .263.142.506.372.638.23.131.514.131.744 0a.734.734 0 00.372-.638V4.07c0-1.143.937-2.07 2.093-2.07zm-5.674 0c1.156 0 2.093.927 2.093 2.07v11.523a.648.648 0 01-.652.645.648.648 0 01-.652-.645V4.07a.785.785 0 00-.789-.78.785.785 0 00-.789.78v14.013a2.06 2.06 0 01-2.07 2.048 2.06 2.06 0 01-2.071-2.048V9.1a.762.762 0 00-.766-.758.762.762 0 00-.766.758v3.8a2.06 2.06 0 01-2.071 2.049A2.06 2.06 0 010 12.9v-1.378c0-.357.292-.646.652-.646.36 0 .653.29.653.646V12.9c0 .418.343.757.766.757s.766-.339.766-.757V9.099a2.06 2.06 0 012.07-2.048 2.06 2.06 0 012.071 2.048v8.984c0 .419.343.758.767.758.423 0 .766-.339.766-.758V4.07c0-1.143.937-2.07 2.093-2.07z"></path>',
};
// Standup's own, for the counts.
Object.assign(MARKS, {
  day: '<circle cx="12" cy="12" r="5.4"/><path d="M11 1h2v4h-2zM11 19h2v4h-2zM1 11h4v2H1zM19 11h4v2h-4zM3.5 4.9l1.4-1.4 2.8 2.8-1.4 1.4zM16.3 17.7l1.4-1.4 2.8 2.8-1.4 1.4zM3.5 19.1l2.8-2.8 1.4 1.4-2.8 2.8zM16.3 6.3l2.8-2.8 1.4 1.4-2.8 2.8z"/>',
  talk: '<path d="M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-8l-6 5v-5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/>',
  ship: '<path d="M1 11h6.1a5 5 0 0 1 9.8 0H23v2h-6.1a5 5 0 0 1-9.8 0H1z"/>',
  ask: '<path d="M12 1a11 11 0 1 1 0 22 11 11 0 0 1 0-22zm-1.2 15.6V19h2.4v-2.4zM12 5.2A4.3 4.3 0 0 0 7.7 9.5h2.3a2 2 0 1 1 3 1.8c-1.2.7-2.2 1.6-2.2 3.3h2.4c0-.6.4-1 1.2-1.5A4.3 4.3 0 0 0 12 5.2z"/>',
  heart: '<path d="M12 21.5S1.5 15.2 1.5 8.3A5.7 5.7 0 0 1 12 5.2a5.7 5.7 0 0 1 10.5 3.1C22.5 15.2 12 21.5 12 21.5z"/>',
  no: '<path d="M12 1a11 11 0 1 1 0 22 11 11 0 0 1 0-22zM6 10.5v3h12v-3z"/>',
  grid: '<path d="M2 2h9v9H2zM13 2h9v9h-9zM2 13h9v9H2zM13 13h9v9h-9z"/>',
  pen: '<path d="M16.5 1.5l6 6L8 22l-7 1 1-7z"/>',
});
const LABS = DATA.labs || [], AGENTS = DATA.agents || [], MODELS = LABS.flatMap((l) => l.models.map((m) => ({ ...m, lab: l.name, mark: l.mark }))).sort((a, b) => b.output - a.output);
const LAB_INK = { Anthropic: '#ff6a1f', Google: '#2f7bff', OpenAI: '#35d45c', xAI: '#ffd21f', Cursor: '#f55bb4' }, SPARE = ['#ff3b30', '#8a5cff', '#19c8d8', '#b8e02a', '#c9a27a'];
const labInk = (name) => LAB_INK[name] || SPARE[Math.max(0, LABS.filter((l) => !LAB_INK[l.name]).findIndex((l) => l.name === name)) % SPARE.length];
// A mark in a box of `size` around a point; a letter where there is no mark.
const mark = (key, cx, cy, size, fill, name = '') => (MARKS[key]
  ? `<g transform="translate(${(cx - size / 2).toFixed(1)} ${(cy - size / 2).toFixed(1)}) scale(${(size / 24).toFixed(4)})" fill="${fill}" fill-rule="evenodd">${MARKS[key]}</g>`
  : t(cx, cy + capOf('its') * size / 2, (name[0] || '?').toUpperCase(), 'its', size, { fill, anchor: 'middle' }));

// The labs, after the "Friends From The City" brand guidelines (e2c41a): a board of black and cream panels. The counts in
// large letters, the lab that wrote the most, the labs in order, the models as stripes in their lab's colour, and a row for
// each agent with a disc for every month it was used, larger the more days it was (with one agent, a disc for every day).
function mLabs() {
  const ink = '#0c0c0c', cream = '#fdf9f0', gap = 6, x1 = W - M, gw = W - 2 * M, half = (W - gap) / 2, real = LABS.filter((l) => l.name !== 'Other labs'), top = LABS[0], one = LABS.length === 1;
  let s = rect(0, 0, W, H, '#b9b9b6');
  const people = AGENTS.slice(0, 8), months = []; for (let d = new Date(day0.getFullYear(), day0.getMonth(), 1, 12), e = isoDate(DATA.end); d <= e && months.length < 12; d = new Date(d.getFullYear(), d.getMonth() + 1, 1, 12)) months.push(d);
  const solo = AGENTS.length === 1, rh = solo ? 33 : Math.min(74, 360 / people.length), gridH = (solo ? 48 : 74) + rh * (solo ? months.length : people.length) + 106, stripes = one ? [] : MODELS.slice(0, 5), sh = 52, p4 = H - gridH, p3 = p4 - (stripes.length ? stripes.length * sh + gap : 0);
  // The counts.
  const words = [plural(real.length || LABS.length, 'lab'), plural(AGENTS.length, 'agent'), plural(DATA.model_count, 'model')].filter((w) => !w.startsWith('0 '));
  if (!MODELS.length) words.push(plural(Object.keys(A.days).length, 'day'));
  const ts = Math.min(236, ...words.map((w) => fit(w, 'its', gw + 10))), tl = ts * 0.88, t0 = 150 + capOf('its') * ts, p1 = t0 + tl * (words.length - 1) + 62;
  s += rect(0, 0, W, p1, ink) + furniture(0, '#ffffff', false);
  words.forEach((w, i) => { s += t(M - ts * 0.05, t0 + i * tl, w, 'its', ts, { fill: '#ffffff', c: 'rise', d: i * 90 }); });
  // The lab that wrote the most, and all of them in order (with one lab, its models).
  const y2 = p1 + gap, h2 = p3 - gap - y2, ms = Math.min(300, h2 * 0.42);
  s += rect(0, y2, half, h2, cream) + `<g class="pop" style="--d:260ms">${mark(top.mark, M + ms / 2, y2 + 44 + ms / 2, ms, ink, top.name)}</g>`;
  const said = top.output ? `${share(top.output, sum(LABS.map((l) => l.output)))} of all tokens written` : plural(top.prompts, 'prompt');
  s += t(M, y2 + h2 - 92, clip(top.name, 'its', 76, half - M - 30), 'its', Math.min(76, fit(top.name, 'its', half - M - 30)), { fill: ink, c: 'fade', d: 320 }) + t(M, y2 + h2 - 44, said, 'itm', Math.min(36, fit(said, 'itm', half - M - 24)), { fill: ink, c: 'fade', d: 360 });
  const list = one ? MODELS.slice(0, 6).map((m) => [m.name, m.output_human, m.mark]) : LABS.slice(0, 6).map((l) => [l.name, l.output ? share(l.output, sum(LABS.map((v) => v.output))) : plural(l.prompts, 'prompt'), l.mark]);
  const xr = half + gap, lh = Math.min(116, (h2 - 60) / Math.max(1, list.length)), ly = y2 + h2 - 26 - lh * list.length, listed = x1 - (half + gap) - 34 - lh * 0.66 - 18 - 20;
  const z = Math.min(46, lh * 0.5, ...list.map(([name, n]) => 100 * listed / (tw(name, 'its', 100) + tw(n, 'itm', 100))));
  s += rect(xr, y2, half, h2, ink);
  list.forEach(([name, n, mk], i) => {
    const cy = ly + lh * i + lh / 2, r = lh * 0.33, col = one ? Object.values(LAB_INK)[i % 5] : labInk(name), nw = tw(n, 'itm', z);
    s += `<g class="fade" style="--d:${300 + i * 70}ms">` + path(`M ${xr + 34} ${(cy - lh / 2).toFixed(1)} H ${x1}`, '#ffffff', 1.5, 'opacity="0.35"') + circle(xr + 34 + r, cy, r, col) + (one ? t(xr + 34 + r, cy + capOf('its') * r * 0.5, String(i + 1), 'its', r, { fill: ink, anchor: 'middle' }) : mark(mk, xr + 34 + r, cy, r * 1.16, ink, name))
      + t(xr + 34 + r * 2 + 18, cy + capOf('its') * z / 2, clip(name, 'its', z, x1 - nw - 20 - (xr + 34 + r * 2 + 18)), 'its', z, { fill: '#ffffff' }) + t(x1, cy + capOf('its') * z / 2, n, 'itm', z, { fill: '#ffffff', anchor: 'end' }) + '</g>';
  });
  // The models, a stripe each.
  stripes.forEach((m, i) => {
    const y = p3 + i * sh;
    s += rect(0, y, W, sh + 0.5, labInk(m.lab), `class="growx" style="--d:${380 + i * 70}ms"`) + `<g class="fade" style="--d:${520 + i * 70}ms">` + t(M, y + sh / 2 + capOf('its') * 17, m.name, 'its', 34, { fill: ink }) + t(W / 2 + gap / 2 + 34, y + sh / 2 + capOf('its') * 17, m.lab, 'itm', 34, { fill: ink }) + t(x1, y + sh / 2 + capOf('its') * 17, `${m.output_human} tokens`, 'itm', 34, { fill: ink, anchor: 'end' }) + (i ? line(0, y, W, y, ink, 1.5, 'opacity="0.35"') : '') + '</g>';
  });
  s += rect(0, p4, W, gridH, cream);
  const foot = (what) => t(M, H - 46, what, 'itm', 26, { fill: ink }) + t(x1, H - 46, HOME, 'm', 22, { fill: ink, anchor: 'end' });
  if (solo) { // one agent: a disc for each day
    const cw = (gw - 70) / 31, big = Math.max(1, ...Object.values(A.days)), col = labInk(AGENTS[0].lab);
    months.forEach((d, k) => {
      const cy = p4 + 48 + rh * (k + 0.5), end = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
      s += t(M, cy + capOf('its') * 13, Mon(d), 'its', 26, { fill: ink });
      for (let i = 0; i < end; i++) { const n = A.days[`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(i + 1).padStart(2, '0')}`], cx = M + 70 + cw * (i + 0.5); s += n ? circle(cx.toFixed(1), cy.toFixed(1), (13 * (0.42 + 0.58 * Math.sqrt(n / big))).toFixed(1), col, `class="pop" style="--d:${500 + k * 30 + i * 8}ms"`) : circle(cx.toFixed(1), cy.toFixed(1), 2.5, ink, 'opacity="0.3"'); }
    });
    return s + foot('A disc is a day. Larger means more prompts.');
  }
  // The agents, a disc for each month.
  const nx = M, cx0 = M + 300, cw = (x1 - cx0) / months.length, gy = p4 + 74, r0 = Math.min(cw, rh) / 2 - 2;
  months.forEach((d, i) => { s += t(cx0 + cw * (i + 0.5), p4 + 50, months.length > 8 ? MONTH[d.getMonth()][0] : Mon(d), 'its', 30, { fill: ink, anchor: 'middle' }); });
  people.forEach((a, k) => {
    const cy = gy + rh * (k + 0.5), z = Math.min(36, rh * 0.74), col = a.lab ? labInk(a.lab) : '#bdbab2', most = Math.max(1, ...AGENTS.flatMap((p) => Object.values(p.months)));
    s += t(nx, cy + capOf('its') * z / 2, clip(a.name, 'its', z, 284), 'its', z, { fill: ink, c: 'fade', d: 500 + k * 50 });
    months.forEach((d, i) => {
      const n = a.months[`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`] || 0, cx = cx0 + cw * (i + 0.5);
      if (!n) { s += circle(cx.toFixed(1), cy.toFixed(1), 3, ink, 'opacity="0.35"'); return; }
      const r = r0 * (0.62 + 0.38 * Math.sqrt(n / most));
      s += `<g class="pop" style="--d:${560 + k * 40 + i * 30}ms">` + circle(cx.toFixed(1), cy.toFixed(1), r.toFixed(1), col) + mark(a.mark, cx, cy, r * 1.14, ink, a.name) + '</g>';
    });
  });
  return s + foot('A disc is a month. Larger means more days.');
}

// The agents, after the sticker sheet (152af7): a sticker for each, the largest for the one given the most prompts. With few
// agents, the models and then the year's counts fill the sheet.
// Each shape, largest first, and the discs that cover it, so that the stickers can be kept off each other's words.
const turn = (r, from, to, n, size, dx, dy) => Array.from({ length: n }, (_, i) => { const a = Math.PI * (from + (to - from) * i / (n - 1)); return [dx + r * Math.cos(a), dy + r * Math.sin(a), size]; });
const STICKERS = [
  ['oval', [[-58, 0, 247], [58, 0, 247]]], ['arch', turn(175, -1, 0, 6, 94, 0, 70)], ['ring', [[0, 0, 165]]], ['cut', [[0, -30, 132], [-72, 104, 66], [72, 104, 66]]],
  ['label', [[-96, 0, 76], [0, 0, 76], [96, 0, 76]]], ['arrow', [...turn(360, 0.92, 0.64, 4, 86, 208, -262), [208 + 360 * Math.cos(Math.PI * 0.555), -262 + 360 * Math.sin(Math.PI * 0.555), 104]]],
  ['fan', turn(236, -0.71, -0.29, 4, 112, 0, 190)], ['seal', [[0, 0, 182]]], ['wavy', [[0, 0, 206]]], ['smile', turn(340, 0.38, 0.62, 4, 74, 0, -330)],
];
// Where the stickers land: thrown on the sheet at random, then pushed apart until hardly any overlap is left. The throw
// follows the numbers and Shuffle, so every year has its own.
const THROWS = {};
function thrown(n) {
  const key = `${n}-${SEED}`; if (THROWS[key]) return THROWS[key];
  const rnd = rng(SEED * 31 + n), still = [[0, 0, W, 112], [0, 112, 655, 372], [0, 1846, W, H]]; // the head, the title, the foot
  let best = null;
  for (const k of [1, 0.95, 0.9, 0.85, 0.8]) {
    for (let go = 0; go < 14; go++) {
      const put = STICKERS.slice(0, n).map(([, discs]) => { const a = (rnd() - 0.5) * 52, c = Math.cos(a * Math.PI / 180) * k, s = Math.sin(a * Math.PI / 180) * k; return { x: 130 + rnd() * (W - 260), y: 440 + rnd() * 1300, a, k, m: sum(discs.map((d) => d[2] ** 2)), discs: discs.map(([x, y, r]) => [x * c - y * s, x * s + y * c, r * k]) }; });
      let worst = 0;
      for (let step = 0; step < 260; step++) {
        worst = 0;
        put.forEach((p, i) => {
          p.discs.forEach(([px, py, pr]) => {
            for (let j = i + 1; j < put.length; j++) put[j].discs.forEach(([qx, qy, qr]) => {
              const dx = put[j].x + qx - p.x - px, dy = put[j].y + qy - p.y - py, d = Math.hypot(dx, dy) || 1, over = pr + qr - d;
              if (over <= 0) return;
              worst = Math.max(worst, over); const f = over * 0.5 / d, w = put[j].m / (p.m + put[j].m);
              p.x -= dx * f * w; p.y -= dy * f * w; put[j].x += dx * f * (1 - w); put[j].y += dy * f * (1 - w);
            });
            // The sides may cut a sliver off a sticker, never a word.
            const x = p.x + px, y = p.y + py, left = pr - 24 - x, right = x + pr - 24 - W; if (left > 0) p.x += left; if (right > 0) p.x -= right;
            still.forEach(([x0, y0, x2, y2]) => { const nx = Math.max(x0, Math.min(x2, x)), ny = Math.max(y0, Math.min(y2, y)), d = Math.hypot(x - nx, y - ny); if (d >= pr) return; if (d) { p.x += (x - nx) / d * (pr - d); p.y += (y - ny) / d * (pr - d); } else p.y += y0 > H / 2 ? y0 - pr - y : y2 + pr - y; worst = Math.max(worst, pr - d); });
          });
        });
        if (worst < 16) break;
      }
      // The arrow's head reaches past its disc: a throw that points it into the foot is thrown again.
      if (put[5] && put[5].y + put[5].discs[put[5].discs.length - 1][1] + 140 * k > 1850) worst += 60;
      if (!best || worst < best.worst) best = { worst, put };
      if (worst < 30) return (THROWS[key] = put);
    }
  }
  return (THROWS[key] = best.put);
}
const STICKER_INK = ['#3b66ff', '#ff8a1c', '#18f0f0', '#ff2bf1', '#ffc0f4', '#8a1cff', '#ff4057', '#3fe03a', '#ffe81c', '#16c06a'];
function sticker(kind, o, fill, ink) {
  // Every shape is cut a little larger than its line, as a sticker is.
  const cut = (d) => `<path d="${d}" fill="${fill}" stroke="${fill}" stroke-width="46" stroke-linejoin="round"/><path d="${d}" fill="${fill}" stroke="${ink}" stroke-width="8" stroke-linejoin="round"/>`;
  const oval = (rx, ry) => `M ${-rx} 0 A ${rx} ${ry} 0 1 1 ${rx} 0 A ${rx} ${ry} 0 1 1 ${-rx} 0 Z`;
  const wave = (r, amp, n) => { let d = ''; for (let i = 0; i <= n * 16; i++) { const a = i / (n * 16) * Math.PI * 2, q = r + amp * Math.cos(a * n); d += `${i ? 'L' : 'M'} ${(q * Math.cos(a)).toFixed(1)} ${(q * Math.sin(a)).toFixed(1)} `; } return d + 'Z'; };
  // Words along a curve, as large as it holds.
  const along = (d, len, str, max) => { const id = `r${++UID}`, z = Math.min(max, fit(str, 'geo', len)); return `<path id="${id}" d="${d}" fill="none"/><text class="geo" font-size="${z.toFixed(1)}" fill="${ink}" text-anchor="middle"><textPath href="#${id}" startOffset="50%">${esc(str)}</textPath></text>`; };
  const bow = (r, a0, a1, flip) => { const p = (a) => `${(r * Math.cos(a)).toFixed(1)} ${(r * Math.sin(a)).toFixed(1)}`; return flip ? `M ${p(a1)} A ${r} ${r} 0 0 0 ${p(a0)}` : `M ${p(a0)} A ${r} ${r} 0 ${a1 - a0 > Math.PI ? 1 : 0} 1 ${p(a1)}`; };
  const band = (r0, r1, a0, a1) => { const p = (r, a) => `${(r * Math.cos(a)).toFixed(1)} ${(r * Math.sin(a)).toFixed(1)}`; return `M ${p(r1, a0)} A ${r1} ${r1} 0 0 1 ${p(r1, a1)} L ${p(r0, a1)} A ${r0} ${r0} 0 0 0 ${p(r0, a0)} Z`; };
  const up = o.name.toUpperCase(), sub = o.sub.toUpperCase(), PI = Math.PI, line1 = (y, str, w, max) => { const z = Math.min(max, fit(str, 'geo', w)); return t(0, y + CAPS.geo * z / 2, str, 'geo', z, { fill: ink, anchor: 'middle' }); };
  const logo1 = (y, size, x = 0) => mark(o.mark, x, y, size, ink, o.name);
  if (kind === 'oval') { // text over and under the mark
    const rx = 282, ry = 226, arc = (k, flip) => `M ${flip ? -rx * k : -rx * k} 0 A ${rx * k} ${ry * k} 0 0 ${flip ? 0 : 1} ${rx * k} 0`;
    return cut(oval(rx, ry)) + along(arc(0.7), 410, up, 76) + logo1(0, 168) + along(arc(0.89, true), 470, sub, 56);
  }
  if (kind === 'ring') return cut(oval(142, 142)) + along(bow(96, -PI * 0.97, -PI * 0.03), 262, up, 46) + logo1(2, 88) + along(bow(126, PI * 0.12, PI * 0.88, true), 250, sub, 34);
  if (kind === 'arch') return `<g transform="translate(0 70)">` + cut(band(104, 246, -PI, 0)) + along(bow(156, -PI * 0.86, -PI * 0.14), 320, up, 62) + logo1(-34, 66, -175) + logo1(-34, 66, 175) + `</g>` + t(0, 62, o.sub, 'geo', Math.min(36, fit(o.sub, 'geo', 176)), { fill: ink, anchor: 'middle' });
  if (kind === 'cut') { // the mark itself, cut out
    if (!MARKS[o.mark]) return cut(oval(120, 120)) + logo1(-14, 110) + line1(76, up, 170, 34);
    const k = 190 / 24, g = (extra) => `<g transform="translate(-95 -125) scale(${k})" fill-rule="evenodd" stroke-linejoin="round" ${extra}>${MARKS[o.mark]}</g>`;
    return g(`fill="${fill}" stroke="${fill}" stroke-width="${76 / k}"`) + `<rect x="-128" y="62" width="256" height="84" rx="42" fill="${fill}"/>` + g(`fill="${ink}"`) + line1(92, up, 216, 38) + line1(126, sub, 200, 24);
  }
  if (kind === 'label') { const w = 300, h = 106, n = 20; return cut(`M ${-w / 2 + n} ${-h / 2} H ${w / 2 - n} Q ${w / 2 - n} ${-h / 2 + n} ${w / 2} ${-h / 2 + n} V ${h / 2 - n} Q ${w / 2 - n} ${h / 2 - n} ${w / 2 - n} ${h / 2} H ${-w / 2 + n} Q ${-w / 2 + n} ${h / 2 - n} ${-w / 2} ${h / 2 - n} V ${-h / 2 + n} Q ${-w / 2 + n} ${-h / 2 + n} ${-w / 2 + n} ${-h / 2} Z`) + logo1(0, 62, -100) + t(-56, 0, up, 'geo', Math.min(42, fit(up, 'geo', 184)), { fill: ink }) + t(-56, 34, sub, 'geo', Math.min(27, fit(sub, 'geo', 184)), { fill: ink }); }
  if (kind === 'arrow') { // a band that turns down and to the right, with a head
    const r0 = 300, r1 = 420, a0 = PI * 0.93, a1 = PI * 0.6, p = (r, a) => `${(r * Math.cos(a)).toFixed(1)} ${(r * Math.sin(a)).toFixed(1)}`;
    return `<g transform="translate(208 -262)">` + cut(`M ${p(r1, a0)} A ${r1} ${r1} 0 0 0 ${p(r1, a1)} L ${p(r1 + 54, a1)} L ${p((r0 + r1) / 2, a1 - 0.3)} L ${p(r0 - 54, a1)} L ${p(r0, a1)} A ${r0} ${r0} 0 0 1 ${p(r0, a0)} Z`) + along(`M ${p(366, a0 - 0.22)} A 366 366 0 0 0 ${p(366, a1 + 0.02)}`, 270, up, 58) + along(`M ${p(402, a0 - 0.22)} A 402 402 0 0 0 ${p(402, a1 + 0.02)}`, 250, sub, 28) + logo1(360 * Math.sin(a0 - 0.1), 56, 360 * Math.cos(a0 - 0.1)) + '</g>';
  }
  if (kind === 'fan') return `<g transform="translate(0 190)">` + cut(band(146, 326, -PI * 0.76, -PI * 0.24)) + logo1(-282, 56) + along(bow(196, -PI * 0.72, -PI * 0.25), 236, up, 56) + along(bow(163, -PI * 0.72, -PI * 0.25), 200, sub, 27) + '</g>';
  if (kind === 'seal') return cut(wave(152, 7, 22)) + along(bow(100, -PI * 0.95, -PI * 0.05), 250, up, 48) + logo1(2, 92) + along(bow(134, PI * 0.12, PI * 0.88, true), 270, sub, 36);
  if (kind === 'wavy') return cut(wave(172, 11, 10)) + logo1(-76, 96) + line1(22, up, 270, 66) + line1(78, sub, 230, 36);
  return `<g transform="translate(0 -330)">` + cut(band(290, 390, PI * 0.36, PI * 0.64)) + along(`M ${(340 * Math.cos(PI * 0.585)).toFixed(1)} ${(340 * Math.sin(PI * 0.585)).toFixed(1)} A 340 340 0 0 0 ${(340 * Math.cos(PI * 0.365)).toFixed(1)} ${(340 * Math.sin(PI * 0.365)).toFixed(1)}`, 190, up, 48) + along(`M ${(374 * Math.cos(PI * 0.585)).toFixed(1)} ${(374 * Math.sin(PI * 0.585)).toFixed(1)} A 374 374 0 0 0 ${(374 * Math.cos(PI * 0.365)).toFixed(1)} ${(374 * Math.sin(PI * 0.365)).toFixed(1)}`, 190, sub, 26) + logo1(344 * Math.sin(PI * 0.606), 46, 344 * Math.cos(PI * 0.606)) + '</g>'; // smile
}
function mAgents() {
  const bg = '#ccff00', ink = '#0b0b0b';
  const counts = [[Object.keys(A.days).length, 'day', 'together', 'day'], [A.conversations, 'chat', 'opened', 'talk'], [DATA.commits_total, 'commit', 'shipped', 'ship'], [WORK.project_count, 'project', 'worked on', 'grid'], [A.questions, 'question', 'asked', 'ask'], [A.polite, 'prompt', 'said please', 'heart'], [A.no, 'prompt', 'said no', 'no'], [(DATA.tokens || {}).output, 'token', 'written', 'pen']];
  const all = [...AGENTS.map((a) => ({ name: a.name, sub: plural(a.prompts, 'prompt'), mark: a.mark })), ...MODELS.map((m) => ({ name: m.name, sub: `${m.output_human} tokens`, mark: m.mark })),
    ...counts.filter(([n]) => n > 0).map(([n, one, sub, key]) => ({ name: n >= 1e5 ? `${human(n)} ${one}s` : plural(n, one), sub, mark: key }))].slice(0, STICKERS.length);
  const at = thrown(all.length);
  let s = rect(0, 0, W, H, bg) + furniture(0, ink);
  s += lines(M, 150 + capOf('its') * 108, ['Who you', 'worked with'], 'its', 108, 104, { fill: ink, c: 'rise' });
  all.forEach((o, i) => { const { x, y, a, k } = at[i]; s += `<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${a.toFixed(1)}) scale(${k})"><g class="pop" style="--d:${140 + i * 70}ms">${sticker(STICKERS[i][0], o, STICKER_INK[i], ink)}</g></g>`; });
  return s;
}
