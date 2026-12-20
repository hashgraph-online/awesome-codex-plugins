# 프로젝트 스타일 연결

시안 파일은 시트 폴더(`~/.design-helper/sheets/<작업명>/`, 아래 `$WS`)에 있고 제품 저장소 밖이다. 프로젝트의 스타일을 이 폴더로 가져와 연결하며, 제품 저장소에는 설정 파일이든 진입 파일이든 아무것도 쓰지 않는다.

## 먼저 확인

대상 화면이 속한 프론트엔드 루트에서 패키지와 스타일 파일을 함께 찾는다. 모노레포에서는 관련 없는 루트 패키지가 아니라 대상의 루트를 본다.

    rg --files -g 'package.json' -g '*tailwind*' -g '*.css' -g '*.scss' -g '*theme*' -g '*tokens*' -g '!node_modules' -g '!dist' -g '!build'
    rg -n 'tailwindcss|styled-components|@emotion/|sass' package.json

Tailwind의 주 버전은 설정 파일이 아니라 설치된 패키지나 잠금 파일로 판단한다.

## Tailwind

프로젝트 루트에서 프로젝트의 Tailwind로 `$WS/styles.css`를 빌드하고, 시안 파일에서 링크한다. 감시 모드(`-w`)는 쓰지 않는다. 꺼 줄 주체가 없는 프로세스가 남기 때문이다. 대신 시안 파일을 고칠 때마다 같은 명령으로 다시 빌드한다.

**v3**: 프로젝트 설정을 그대로 쓰고 스캔 대상만 시안 파일로 바꾼다. `-i`는 `@tailwind`가 들어 있는 프로젝트 CSS다.

    npx tailwindcss -c tailwind.config.ts -i src/index.css \
      --content "$WS/*.html" -o "$WS/styles.css"

**v4**: `$WS`에 진입 파일을 만들어 프로젝트 CSS를 절대 경로로 가져오고 스캔 대상을 `$WS`로 지정한다. 프로젝트 CSS의 `@theme`, `@source`, `@config`가 함께 따라온다. CLI는 프로젝트의 `tailwindcss`와 같은 버전으로 고정한다.

    V=$(node -p "require('./node_modules/tailwindcss/package.json').version")
    printf '@import "%s/src/app.css";\n@source "%s";\n' "$PWD" "$WS" > "$WS/styles.in.css"
    npx "@tailwindcss/cli@$V" -i "$WS/styles.in.css" -o "$WS/styles.css"

CLI를 받을 수 없으면 `@theme`의 값을 읽어 CSS 변수로 옮겨 그리고, 시트에 그렇게 했다고 적는다.

## CSS 변수, 토큰 파일

대상이 쓰는 토큰 파일과 대상의 마크업을 꾸미는 스타일 파일을 `$WS`로 복사하고 상대 경로로 링크한다. 파일 시스템 경로는 시트 서버가 제공하지 않는다. 그 파일이 가져오는 다른 파일, 글꼴, 이미지도 상대 경로가 맞게 함께 복사한다. 테마 선택자(`[data-theme]`, `.dark` 등)는 시안의 최상위 요소에 그대로 둔다. 복사본은 프로젝트 수정을 따라가지 않으므로, 프로젝트 스타일이 바뀌었으면 다시 복사한다.

## SCSS, CSS-in-JS

SCSS 변수와 `styled-components`, `@emotion`의 테마 값은 브라우저가 직접 읽을 수 없다. 값을 읽어 시안 파일의 CSS 변수로 옮기고, 컴포넌트의 스타일 규칙도 같은 값으로 옮겨 적는다.

## 연결하지 못한 것

글꼴, 아이콘, 이미지처럼 가져오지 못한 요소는 비슷한 것으로 대신하고 시트에 `실물과 다름`으로 표시한다.
