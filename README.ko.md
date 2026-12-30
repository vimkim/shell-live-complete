# shell-live-complete

[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[English](README.md)

**Bash**와 **Zsh**에서 [Carapace](https://carapace.sh/) 기반으로 Nushell과 유사한 실시간 필터링 자동완성 메뉴를 제공합니다.

`Tab`을 눌렀을 때(Zsh 및 Bash + `ble.sh`) editline을 유지한 채 계속 타이핑하면 Carapace 설명이 포함된 후보 목록이 실시간으로 줄어들며, `ble.sh`가 없거나 비활성화한 Bash에서는 Carapace 설명과 색상을 띄우는 `fzf` 팝업으로 깔끔하게 폴백합니다.

## 셸별 동작

| 셸 / 모드 | editline 유지 | 타이핑 시 실시간 축소 | Carapace 설명 | 비고 |
|---|:---:|:---:|:---:|---|
| **Zsh** (`zsh/init.zsh`) | O | O (대소문자 무시·부분 문자열) | O | 내장 `zsh/complist` (`menu select interactive`), 외부 플러그인 불필요 |
| **Bash + 미니멀 `ble.sh`** | O | O (`complete_menu_filter=1`) | O (`bash-ble`) | 하이라이팅·고스트 텍스트·상태 마커를 끄고 메뉴 필터만 활성, alias(`progcomp_alias`) 지원 |
| **Bash + `fzf` 폴백** | X (모달) | O (`fzf` 내부 퍼지 검색) | O (`carapace ... export`) | `ble.sh` 없이 동작, Bash alias 지원 및 `compgen` + `fzf` 폴백 포함 |
| **Bash + Readline 폴백** | O | X (`menu-complete`) | `Alt-?` | 외부 UI 의존성 없음 |

## 사전 요구사항

- [carapace-bin](https://carapace.sh/) (`carapace >= 1.0`)
- **Zsh**: Zsh 5.x (내장 `zsh/complist` 사용)
- **Bash 라이브 메뉴**: Bash 4+ (`progcomp_alias`는 5+) + [ble.sh](https://github.com/akinomyoga/ble.sh) (선택 사항, 자동 감지)
- **Bash `fzf` 폴백**: `fzf` + `python3` ([fzf-tab-completion](https://github.com/lincheney/fzf-tab-completion)을 별도 배치한 경우 자동 연동, 없으면 내장 MIT `compgen` + `fzf` 폴백 사용)

## 설치

```bash
git clone https://github.com/vimkim/shell-live-complete.git ~/.local/share/shell-live-complete
```

### Zsh (`~/.zshrc`)

`compinit` 및 Oh My Zsh / 플러그인 매니저 로드 뒤에 추가합니다:

```zsh
source "$HOME/.local/share/shell-live-complete/zsh/init.zsh"
```

Carapace를 별도 캐시 등으로 직접 초기화한다면 `SHELL_LIVE_COMPLETE_SKIP_CARAPACE=1`을 설정한 뒤 `zsh/init.zsh`를 로드하세요.

### Bash (`~/.bashrc`)

`bash/preinit.bash`는 미니멀 `ble.sh --noattach`와 `progcomp_alias`를 켜고, `bash/init.bash`는 Readline 기본값·Carapace·`ble-attach`(또는 `fzf` 폴백)를 연결합니다:

```bash
# 대화형 ~/.bashrc 앞부분 (Readline bind 설정 전)
source "$HOME/.local/share/shell-live-complete/bash/preinit.bash"

# ... alias, PATH, starship / atuin / wt 초기화 ...

# ~/.bashrc 맨 끝
source "$HOME/.local/share/shell-live-complete/bash/init.bash"
```

`wt` 등 다른 도구보다 앞서 Carapace를 로드해야 하면 원하는 위치에 `bash/carapace.bash`를 먼저 `source`하세요 (`bash/init.bash`가 중복 로드를 건너뜁니다).

## 키 바인딩

- **Zsh (`menuselect`)**:
  - `Tab` / `↓`: 다음 후보
  - `Shift-Tab` / `↑`: 이전 후보
  - 계속 타이핑: editline이 바뀌면서 메뉴가 실시간으로 축소
  - `Enter`: 실행하지 않고 editline에 후보 확정
  - `Ctrl-G`: 취소
- **Bash (`ble.sh`)**:
  - `Tab`: 메뉴 열기 / 강조된 후보 완성
  - 계속 타이핑: editline이 바뀌면서 메뉴가 실시간으로 축소
  - `Enter`: 후보 확정
  - `Ctrl-G`: 취소

## 환경 변수 옵션

| 변수 | 기본값 | 설명 |
|---|---|---|
| `BASH_DISABLE_BLESH` | 미설정 | `1`로 설정하면 `ble.sh` 대신 `fzf` 팝업 모드 사용 |
| `SHELL_LIVE_COMPLETE_MODE` | `auto` | `auto`, `ble`, `fzf`, `readline` 중 선택 |
| `SHELL_LIVE_COMPLETE_BLESH` | 자동 탐색 | `ble.sh` 커스텀 경로 |
| `SHELL_LIVE_COMPLETE_FZF_BASH_COMPLETION` | `~/.config/bash/fzf-bash-completion.sh` | Carapace 외 명령용 선택적 외부 `fzf-bash-completion.sh` 경로 |
| `SHELL_LIVE_COMPLETE_SKIP_CARAPACE` | 미설정 | `1`이면 `carapace _carapace` 호출 생략 |
| `SHELL_LIVE_COMPLETE_MENU_COMPLETE` | `1` | Zsh 전용: `0`으로 두면 1차 `Tab`은 공통 접두사 완성, 2차 `Tab`에서 `interactive` 메뉴 진입 |

## 테스트

```bash
just check
# 또는
python3 -m unittest discover -s tests -v
```

## 라이선스

[MIT](LICENSE)
