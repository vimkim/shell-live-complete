<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/hero-light.svg">
    <img src="./assets/readme/hero-light.svg" width="100%" alt="shell-live-complete: Bash와 Zsh용 Carapace 실시간 필터링 자동완성">
  </picture>
</p>

<p align="center"><a href="./README.md">English</a> · <strong>한국어</strong></p>

`shell-live-complete`는 Bash와 Zsh에서 [Carapace](https://carapace.sh/) 기반으로 Nushell과 비슷한 실시간 자동완성 메뉴를 띄웁니다. `Tab`을 누르면 Zsh(`zsh/complist`)와 Bash(미니멀 `ble.sh`)에서 editline을 유지한 채 입력마다 후보가 줄어들며, `ble.sh`가 없거나 비활성화한 Bash에서는 Carapace 설명을 포함한 `fzf` 팝업으로 전환됩니다.

## 동작 방식

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/how-it-works-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/how-it-works-light.svg">
    <img src="./assets/readme/how-it-works-light.svg" width="100%" alt="Zsh, Bash ble.sh, Bash fzf, Readline 폴백을 아우르는 shell-live-complete 동작 흐름">
  </picture>
</p>

Zsh는 내장 `zsh/complist`에 `menu select interactive`, `group-order`, `menuselect`용 `Tab`/`Shift-Tab` 이동을 묶어 타이핑과 메뉴 축소가 함께 일어납니다. Bash는 문법 강조와 상태 마커를 끈 미니멀 `ble.sh`에서 `complete_menu_filter=1`과 `progcomp_alias`를 켜고 `carapace _carapace bash-ble`를 연결합니다. `ble.sh`가 없거나 `BASH_DISABLE_BLESH=1`이 설정되면 `carapace-fzf-complete`가 현재 명령 구간을 파싱해 alias를 펼치고 `carapace <cmd> export` JSON을 `fzf`에 넘기며, Carapace 대상이 아닌 입력은 종료 코드 `10`으로 외부 `fzf_bash_completion`이나 내장 MIT `compgen` 폴백에 넘깁니다.

## 빠른 시작

저장소를 복제한 뒤 사용 중인 셸 설정에 연결합니다:

```bash
git clone https://github.com/vimkim/shell-live-complete.git ~/.local/share/shell-live-complete
```

Zsh는 `~/.zshrc`에서 `compinit`과 Oh My Zsh 또는 플러그인 매니저 로드 뒤에 추가합니다:

```zsh
source "$HOME/.local/share/shell-live-complete/zsh/init.zsh"
```

Bash는 `~/.bashrc` 앞부분(Readline `bind` 전)에 `bash/preinit.bash`를, 맨 끝에 `bash/init.bash`를 추가합니다:

```bash
# 대화형 ~/.bashrc 앞부분
source "$HOME/.local/share/shell-live-complete/bash/preinit.bash"

# ~/.bashrc 맨 끝
source "$HOME/.local/share/shell-live-complete/bash/init.bash"
```

저장소 안에서 `just --choose`를 실행하면 문법 검사, 테스트, 다이어그램 재생성, 데모 녹화 레시피를 골라 실행할 수 있습니다.

## 실제 사용기

두 데모 모두 `git checko<Tab>`으로 `checkout`을 완성한 뒤, `<Tab>`으로 커밋 설명이 붙은 브랜치 목록을 열고, 계속 타이핑해 `feat/live-filter`로 좁혀 `git checkout feat/live-filter`를 실행하는 과정입니다.

### Zsh (`zsh/complist` 인터랙티브 메뉴)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/demo-zsh-dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/demo-zsh-light.gif">
    <img src="./assets/readme/demo-zsh-light.gif" width="100%" alt="Zsh git checkout 실시간 필터링 완성 데모">
  </picture>
</p>

### Bash (미니멀 `ble.sh` 라이브 메뉴)

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/readme/demo-bash-dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="./assets/readme/demo-bash-light.gif">
    <img src="./assets/readme/demo-bash-light.gif" width="100%" alt="Bash 미니멀 ble.sh git checkout 실시간 필터링 완성 데모">
  </picture>
</p>

## 사용법과 설정

### 셸·모드별 동작 비교

| 셸 / 모드 | editline 유지 | 타이핑 시 실시간 축소 | Carapace 설명 | 비고 |
|---|:---:|:---:|:---:|---|
| Zsh (`zsh/init.zsh`) | O | O (대소문자 무시, 부분 문자열) | O | 내장 `zsh/complist` (`menu select interactive`), 외부 플러그인 불필요 |
| Bash + 미니멀 `ble.sh` | O | O (`complete_menu_filter=1`) | O (`bash-ble`) | 강조·고스트 텍스트·마커 비활성, alias(`progcomp_alias`) 확장 |
| Bash + `fzf` 폴백 | X (모달) | O (`fzf` 내부) | O (`carapace ... export`) | `ble.sh` 없이 동작, alias 확장 및 `compgen` + `fzf` 폴백 포함 |
| Bash + Readline 폴백 | O | X (`menu-complete`) | `Alt-?` | 외부 UI 의존성 없음 |

### 사전 요구사항

- [carapace-bin](https://carapace.sh/) (`carapace >= 1.0`)
- Zsh: Zsh 5.x (내장 `zsh/complist` 사용)
- Bash 라이브 메뉴: Bash 4+ (`progcomp_alias`는 5+) 및 [ble.sh](https://github.com/akinomyoga/ble.sh) (선택 사항, 자동 감지)
- Bash `fzf` 폴백: `fzf`, `python3` (`~/.config/bash/fzf-bash-completion.sh`가 있으면 자동 연동하고, 없으면 내장 MIT `compgen` + `fzf` 사용)

### 키 바인딩

- Zsh (`menuselect`): `Tab` / `↓`는 다음 후보, `Shift-Tab` / `↑`는 이전 후보로 이동하고, 계속 타이핑하면 메뉴가 실시간으로 줄어듭니다. `Enter`는 실행하지 않고 editline에 후보를 채우며 `Ctrl-G`는 취소합니다.
- Bash (`ble.sh`): `Tab`으로 메뉴를 열거나 강조된 후보를 완성하고, 계속 타이핑하면 메뉴가 실시간으로 줄어듭니다. `Enter`는 확정 실행, `Ctrl-G`는 취소입니다.

### 환경 변수

| 변수 | 기본값 | 설명 |
|---|---|---|
| `BASH_DISABLE_BLESH` | 미설정 | `1`로 설정하면 `ble.sh` 대신 `fzf` 팝업 모드 사용 |
| `SHELL_LIVE_COMPLETE_MODE` | `auto` | `auto`, `ble`, `fzf`, `readline` 중 선택 |
| `SHELL_LIVE_COMPLETE_BLESH` | 자동 탐색 | `ble.sh` 커스텀 경로 |
| `SHELL_LIVE_COMPLETE_FZF_BASH_COMPLETION` | `~/.config/bash/fzf-bash-completion.sh` | Carapace 외 명령용 선택적 외부 GPL-3.0 `fzf-bash-completion.sh` 경로 |
| `SHELL_LIVE_COMPLETE_SKIP_CARAPACE` | 미설정 | `carapace _carapace`를 직접 호출할 때 `1`로 설정 |
| `SHELL_LIVE_COMPLETE_MENU_COMPLETE` | `1` | Zsh 전용: `0`으로 두면 1차 `Tab`은 공통 접두사 완성, 2차 `Tab`에서 `interactive` 메뉴 진입 |

`wt config shell init bash`보다 먼저 Carapace를 로드해야 하면 원하는 위치에 `bash/carapace.bash`를 `source`하세요. 이미 `_carapace_completer`나 `_carapace_completer_ble`가 정의돼 있으면 `bash/init.bash`가 중복 로드를 건너뜁니다.

## 개발과 라이선스

구문 검사와 단위·PTY 테스트를 실행합니다:

```bash
just check
```

Archify 아키텍처 SVG를 다시 생성하거나 Zsh·Bash 데모 GIF를 다시 녹화합니다:

```bash
just readme-diagrams
just record-demos
```

[MIT 라이선스](LICENSE)를 따릅니다.
