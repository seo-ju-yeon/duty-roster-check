# Duty Roster Check

가상의 간호사 근무표를 읽고 데이터 오류와 배정 규칙 위반을 검사하는 Python 프로젝트입니다.
작은 테스트 자료로 검사 기능을 구현한 뒤, 표 데이터 분석과 OR-Tools·LLM 생성 근무표 비교로 확장할 예정입니다.
모든 배정 규칙은 학습을 위해 정한 가상 기준이며, 실제 병원 규정이나 법적 기준이 아닙니다.

## 현재 진행 상황

2026-12-14 코드 기준입니다. 현재는 **1단계의 입력 검사, 배정 규칙 검사, 결과 저장과 자동 테스트**를 구현한 상태입니다.

| 작업 | 상태 |
| --- | --- |
| 작은 테스트 자료와 예상 결과 준비 | 작성됨. 설정상 자료 검토 상태는 `pending_user_review` |
| TOML 설정 읽기 | 검사 기간, 근무 상태, 기준 간호사 수, 연속 근무 상한, 금지 전환 사용 |
| 간호사 CSV 읽기·입력 검사 | 구현됨 |
| 근무표 CSV 읽기·입력 검사 | 구현됨. 아래 목록 참고 |
| 같은 간호사·날짜의 중복 기록 검사 | 구현됨 |
| 간호사·날짜 기록 누락 검사 | 구현됨. 명시적 휴무 O와 누락 구분 |
| 필요 인원·근무 불가 CSV 읽기·입력 검사 | 구현됨 |
| 인원 부족·근무 불가·연속 근무·금지 전환 검사 | 구현됨 |
| 배정 위반 상세 CSV·검사 요약 CSV 저장 | 구현됨. 입력 오류 시에는 검사 미실행 요약 저장 |
| 예상 결과와 자동 비교 | 배정 상세 결과 5개 사례, 검사 요약 8개 사례 비교 |
| 대표 데이터 12명 × 14일, pandas 분석 | 예정 |
| OR-Tools 생성·LLM 응답 파일 검사·비교 | 예정 |

현재 구현된 입력 검사는 다음과 같습니다.

| 대상 | 검사 내용 |
| --- | --- |
| 네 CSV 공통 | 헤더 존재, 필수 열, 중복 열 이름, 행별 열 개수, 필수값의 빈 문자열·공백 |
| 간호사 목록 | 중복 간호사 ID, 설정의 기준 인원수와 실제 인원수 일치 |
| 근무표 | D/E/N/O 허용값, 실제 존재하는 날짜, 정확한 `YYYY-MM-DD` 형식, 검사 기간 포함 여부 |
| 근무표와 간호사 목록 대조 | 기준 목록에 없는 간호사 ID |
| 근무표 전체 행 대조 | 같은 간호사·날짜 기록 중복과 등록된 모든 간호사·기간 내 날짜 조합의 누락 |
| 필요 인원 | D/E/N 허용값, 날짜 형식·실제 날짜·검사 기간, 최소 인원의 정수·범위, 날짜·근무조 조합의 중복·누락 |
| 근무 불가 날짜 | 날짜 형식·실제 날짜·검사 기간, 미등록 간호사 ID, 간호사·날짜 중복 |
| 기간 설정 | 시작일이 종료일보다 늦은지 확인 |

CSV 입력 검사에서는 처음 발견한 오류에서 중단합니다. 값·구조 오류는 `ValueError`, 없는 파일 경로는 `FileNotFoundError`가 발생합니다.
입력 오류 시 `INVALID` / `NOT_RUN` 요약을 저장하고 예외를 다시 발생시킵니다. 잘못된 값을 수정하거나 일부 행을 제외해 검사를 계속하지 않습니다.
입력이 모두 유효할 때만 네 가지 배정 검사를 수행합니다. 배정 위반은 규칙 ID·위치·이유를 출력하고 상세 CSV로 저장합니다.

## 코드와 처리 흐름

파일 읽기, 배정 검사, 결과 저장과 실행 흐름을 다음과 같이 나눴습니다.

| 파일 | 입력 | 처리와 출력 |
| --- | --- | --- |
| `main.py` | 프로젝트 경로, 근무표 경로, 출력 폴더 | `run_validation()`에서 설정 읽기 → 네 CSV 입력 검사 → 배정 검사 → 결과 저장 |
| `csv_readers.py` | CSV 경로와 검사에 필요한 설정·기준 ID | 네 종류 CSV를 읽고 입력을 검사해 딕셔너리 리스트 반환 |
| `assignment_checks.py` | 입력 검사를 통과한 행 리스트와 규칙 값 | 네 가지 배정 규칙을 검사해 위반 사건의 딕셔너리 리스트 반환 |
| `result_writer.py` | 저장 경로와 위반 목록 또는 요약 딕셔너리 | 폴더 생성 후 상세 CSV 또는 요약 CSV 저장 |
| `tests/` | 고정 사례, 예상 결과, 검사 함수 | 실제 결과와 기대값 비교 및 오류 시 실행 중단 흐름 검증 |

`csv_readers.py`에는 `read_nurses()`, `read_schedule()`, `read_requirements()`, `read_unavailability()`가 있습니다.
날짜와 최소 인원은 검사할 때 날짜 객체와 정수로 해석하며, 반환하는 행에는 원래 CSV 문자열을 유지합니다.
근무표는 행별 값과 참조가 유효한지 확인한 뒤 중복과 필수 조합 누락을 확인합니다.

`main.py`의 실행 부분은 경로를 정하고 `run_validation()`을 호출합니다.
입력이 유효하면 함수는 결과 CSV를 저장한 뒤 요약 딕셔너리를 반환합니다. 입력 오류 시에는 요약을 저장하고 예외를 발생시킵니다.

## 데이터 구성

현재 자료는 `data/fixtures/small/` 아래에 있으며, 모두 UTF-8 CSV입니다.
각 파일의 첫 줄은 열 이름입니다. 아래 행 수는 헤더를 제외한 데이터 행 수입니다.

```text
duty-roster-check/
├── main.py
├── csv_readers.py
├── assignment_checks.py
├── result_writer.py
├── config.toml
├── README.md
├── tests/                  # 입력 검사·배정 결과·실행 흐름·요약 결과 테스트
├── outputs/small/          # 실행 결과 저장 폴더
├── docs/
│   └── rules.md
└── data/fixtures/small/
    ├── nurses.csv
    ├── requirements.csv
    ├── unavailability.csv
    ├── base/
    │   └── schedule.csv
    ├── input_cases/
    │   ├── nurses/       # 간호사 CSV의 구조·값·인원수 확인 자료
    │   ├── schedule/     # 근무표 CSV의 구조·값 확인 자료
    │   ├── requirements/ # 필요 인원 CSV의 구조·값·날짜·조합 확인 자료
    │   └── unavailability/ # 근무 불가 CSV의 구조·값·날짜·ID 확인 자료
    ├── cases/            # 기본 근무표에서 독립적으로 만든 오류 사례
    ├── expected_issues.csv
    └── expected_summary.csv
```

### 기준 자료와 예상 결과

| 파일 | 한 행의 의미·존재 이유 | 행 수 | 현재 사용 여부 |
| --- | --- | --- | --- |
| `nurses.csv` | `nurse_id`로 식별하는 간호사 한 명. 유효한 ID와 인원수를 확인하는 기준 | 4 | 읽기·검사에 사용 |
| `base/schedule.csv` | `nurse_id,date,shift`로 표현한 간호사 한 명의 특정 날짜 상태. 정상 기준 후보이자 오류 사례의 출발점 | 12 | 입력 검사·배정 검사·자동 테스트에 사용 |
| `requirements.csv` | `date,shift,min_staff`로 표현한 날짜·근무조별 최소 필요 인원 | 9 | 입력 검사·인원 부족 검사에 사용 |
| `unavailability.csv` | `nurse_id,date`로 표현한 근무할 수 없는 하루 | 1 | 입력 검사·근무 불가 날짜 배정 검사에 사용 |
| `expected_issues.csv` | 예상 오류 사건 하나의 규칙 ID, 위치, 실제 값, 기준, 이유 | 8 | 배정 위반 상세 결과의 기대값으로 사용. 입력 오류 기대값도 포함 |
| `expected_summary.csv` | 기본 근무표와 오류 사례별 예상 행 수, 입력 상태, 위반 사건 수 | 8 | 8개 사례의 검사 상태·오류 수·위반 수 자동 비교에 사용 |

작은 자료는 N01~N04의 **4명 × 3일 = 12행**입니다. D는 주간, E는 오후, N은 야간, O는 휴무입니다.
휴무도 O로 한 행을 기록하며, 행 자체가 없는 것은 배정 누락입니다.
대표 자료는 **12명 × 14일 = 168행**으로 계획하고 있으며, 아직 파일을 작성하지 않았습니다.

기본 근무표를 날짜별로 펼치면 다음과 같습니다.

| 간호사 | 2026-11-01 | 2026-11-02 | 2026-11-03 |
| --- | --- | --- | --- |
| N01 | D | D | O |
| N02 | O | O | D |
| N03 | N | N | O |
| N04 | O | E | N |

기본 근무표와 예상 결과는 검토 후 고정할 테스트 자료이며, 현재 설정의 검토 상태는 `pending_user_review`입니다.
`expected_issues.csv`와 `expected_summary.csv`는 검사기 구현 전에 정한 기대값입니다.
예상 결과를 실제 결과 파일로 덮어쓰지 않습니다. 자동 테스트 통과와 별도로 직접 행을 대조해 검토할 수 있습니다.
이 두 예상 결과 파일의 범위는 기본 근무표와 `cases/`의 7개 사례입니다. `input_cases/`는 포함하지 않습니다.

### 간호사 입력 확인 자료

아래 파일은 `input_cases/nurses/`에 있습니다. `nurses_path`에 지정하며, 근무표 경로에는 지정하지 않습니다.

| 파일 | 만든 이유 | 기대 결과 |
| --- | --- | --- |
| `too_many_fields.csv` | 헤더는 1열인데 데이터에 값 2개를 입력 | `read_nurses()`에서 2번째 줄의 값 개수 초과 오류 |
| `too_few_fields.csv` | 헤더는 `nurse_id,memo`인데 데이터에는 N01만 입력 | `read_nurses()`에서 2번째 줄의 값 개수 부족 오류 |
| `empty_memo.csv` | `N01,`처럼 선택 열 `memo`의 자리만 남기고 값을 비움 | `read_nurses()` 통과. 전체 실행에서는 기준 4명 대비 실제 1명이므로 인원수 오류 |
| `empty_nurse_id.csv` | 필수값인 `nurse_id`를 비움 | `read_nurses()`에서 2번째 줄의 필수값 누락 오류 |
| `duplicate_nurse_id.csv` | N01을 두 번 기록 | `read_nurses()`에서 5번째 줄의 중복 ID 오류 |
| `too_few_nurses.csv` | 서로 다른 간호사 3명만 기록 | `read_nurses()` 통과 후 실행 부분에서 기준 4명과 인원수 불일치 오류 |

`empty_memo.csv`는 선택 열의 빈 값을 허용하는지 확인하는 **함수 단독 확인용 자료**입니다.
`too_few_fields.csv`의 `N01`과 `empty_memo.csv`의 `N01,`는 쉼표 유무가 다릅니다.
전자는 열 하나가 부족하고, 후자는 열 개수는 맞지만 선택값이 비어 있습니다.

### 근무표 입력 확인 자료

아래 파일은 `input_cases/schedule/`에 있습니다. 기준 간호사 목록을 사용하고 `schedule_path`에 지정합니다.

| 파일 | 만든 이유 | 기대 결과 |
| --- | --- | --- |
| `too_many_fields.csv` | 3열 헤더에 값 4개를 입력 | 2번째 줄의 값 개수 초과 오류 |
| `empty_shift.csv` | 필수값인 `shift`를 비움 | 2번째 줄의 `shift` 필수값 누락 오류 |
| `invalid_date.csv` | 존재하지 않는 날짜인 2026-11-31을 입력 | 2번째 줄의 날짜 오류 |

각 파일은 특정 입력 검사를 확인하기 위한 1행짜리 자료입니다. 완전한 12행 근무표로 사용하지 않습니다.

### 필요 인원 입력 확인 자료

아래 파일은 `input_cases/requirements/`에 있습니다. `run_validation()` 안의 `requirements_path`에 지정합니다.

| 파일 | 만든 이유·기대 결과 |
| --- | --- |
| `missing_column.csv`, `duplicate_column.csv` | 필수 열 누락, 중복된 열 이름을 각각 탐지 |
| `too_many_fields.csv`, `too_few_fields.csv` | 헤더 대비 데이터 값 개수 초과·부족을 각각 탐지 |
| `empty_min_staff.csv` | 필수값인 `min_staff` 누락 탐지 |
| `invalid_shift.csv` | 필요 인원 대상이 아닌 O 근무조 탐지 |
| `decimal_min_staff.csv`, `negative_min_staff.csv`, `excess_min_staff.csv` | 소수 1.5, 음수 -1, 기준 간호사 수를 넘는 5명 탐지 |
| `invalid_date.csv`, `invalid_date_format.csv` | 존재하지 않는 날짜와 `YYYY-MM-DD`가 아닌 형식을 각각 탐지 |
| `date_before_period.csv`, `date_after_period.csv` | 검사 시작일 이전·종료일 이후 날짜 탐지 |
| `duplicate_date_shift.csv`, `missing_date_shift.csv` | 날짜·근무조 중복과 필수 조합 누락을 각각 탐지 |

### 근무 불가 날짜 입력 확인 자료

아래 파일은 `input_cases/unavailability/`에 있습니다. `run_validation()` 안의 `unavailability_path`에 지정합니다.

| 파일 | 만든 이유·기대 결과 |
| --- | --- |
| `missing_column.csv`, `duplicate_column.csv` | 필수 열 누락, 중복된 열 이름을 각각 탐지 |
| `too_many_fields.csv`, `too_few_fields.csv` | 헤더 대비 데이터 값 개수 초과·부족을 각각 탐지 |
| `empty_nurse_id.csv`, `empty_date.csv` | 각각의 필수값 누락 탐지 |
| `invalid_date.csv`, `invalid_date_format.csv` | 존재하지 않는 날짜와 잘못된 날짜 형식 탐지 |
| `date_before_period.csv`, `date_after_period.csv` | 검사 기간 밖 날짜 탐지 |
| `unknown_nurse.csv`, `duplicate_nurse_date.csv` | 미등록 간호사 ID와 간호사·날짜 중복을 각각 탐지 |
| `header_only.csv` | 근무 불가 제한이 없는 경우. 헤더만 있는 파일을 읽어 빈 리스트 반환 |

입력 확인 자료 중 일부는 오류 지점만 확인하도록 적은 행으로 구성되어 있습니다.
해당 오류를 검출하지 못하면 다른 누락 오류가 뒤이어 발생할 수 있으므로, 예상한 오류 메시지까지 대조합니다.

### 기본 근무표를 변경한 오류 사례

아래 파일은 `cases/`에 있습니다. 각 파일은 `base/schedule.csv`를 기준으로 독립적으로 변경했으며,
오류 사례끼리 변경 내용을 누적하지 않았습니다. `schedule_path`에 지정해 확인합니다.

| 파일 | 변경 내용 | 예상 오류·위반 | 배정 검사 상태 |
| --- | --- | --- | --- |
| `unknown_nurse.csv` | 11월 1일 N02의 ID를 N99로 변경 | 기준 목록에 없는 N99 참조 1건 | `NOT_RUN` |
| `duplicate.csv` | N01의 11월 1일 D 기록을 마지막에 추가 | 2번째·14번째 줄의 간호사·날짜 중복 1건 | `NOT_RUN` |
| `missing.csv` | N01의 11월 3일 O 기록을 삭제 | N01의 해당 날짜 기록 누락 1건 | `NOT_RUN` |
| `understaffed.csv` | N03의 11월 1일 N을 O로 변경 | 해당 날짜 N 인원이 최소 1명에서 실제 0명으로 부족 1건 | `FAIL` |
| `unavailable.csv` | N02의 11월 2일 O를 E로 변경 | 근무 불가 날짜 배정 1건 | `FAIL` |
| `consecutive.csv` | N01의 11월 3일 O를 E로 변경 | D,D,E로 3일 연속 근무해 상한 2일 초과 1건 | `FAIL` |
| `forbidden_transition.csv` | N03의 11월 2일 N을 D로 변경 | N→D 금지 전환 1건과 해당 날짜 N 인원 부족 1건, 총 2건 | `FAIL` |

미등록 ID 사례는 참조 오류를 먼저 확인하므로 N02의 기록 누락까지 연쇄 집계하지 않는 기준입니다.
중복 1건은 중복된 간호사·날짜 조합 하나를 뜻하며, 관련 CSV 행은 2개입니다.
금지 전환 사례처럼 변경 하나가 여러 위반을 일으킬 수 있습니다. 예상 결과의 집계 단위는 **오류·위반 사건 수**입니다.

`base/schedule.csv`의 기대 상태는 `VALID` / `PASS`, 배정 위반 0건입니다.
`NOT_RUN`은 입력 오류 때문에 배정 검사를 수행하지 않았다는 뜻이며, 요약 CSV의 배정 위반 수는 빈칸으로 저장합니다.

## 설정과 가상 규칙

기간·인원수·근무 상태·연속 근무 상한은 `config.toml`에서 관리합니다.
날짜·근무조별 최소 인원은 `requirements.csv`, 근무 불가 날짜는 `unavailability.csv`가 기준입니다.

| 항목 | 현재 작은 자료의 기준 | 코드 적용 상태 |
| --- | --- | --- |
| 기간 | 2026-11-01~2026-11-03, 양 끝 포함 | 적용됨 |
| 간호사 수 | 4명 | 적용됨 |
| 허용 근무 상태 | D / E / N / O | 적용됨 |
| 매일 최소 인원 | D 1명, E 0명, N 1명 | `R_MIN_STAFF` |
| 최대 연속 근무 | D/E/N을 근무일로 세어 최대 2일, O가 나오면 연속 종료 | `R_MAX_CONSECUTIVE` |
| 금지 전환 | N 다음 달력 날짜의 D 금지 | `R_FORBIDDEN_TRANSITION` |
| 근무 불가 | N02의 2026-11-02는 O만 허용 | `R_UNAVAILABLE` |

`min_staff`는 최소 인원이며 초과 배정을 허용합니다. O는 필요 인원 검사 대상에서 제외합니다.
근무 불가 목록에 없는 간호사·날짜는 배정 가능하다고 가정합니다.
기간 밖 이력이 없으므로 경계를 넘어선 연속 근무와 근무 전환은 완전히 판단할 수 없습니다.

자세한 검사 의미는 [검사 기준 초안](docs/rules.md)에 정리되어 있습니다.
해당 초안에는 오류 전체 수집, 입력 오류의 규칙 ID, 상세 CSV의 줄 번호 등 아직 구현하지 않은 설계도 포함되어 있습니다.
현재 실행 동작과 결과 열은 이 README의 설명을 기준으로 확인합니다.

## 실행 및 수동 확인

Python 3.11 이상이 필요하며, 현재 확인한 버전은 **Python 3.11.9**입니다.
CSV 처리, TOML 설정 읽기, 날짜 계산, 파일 저장과 테스트에 Python 표준 라이브러리를 사용합니다.
현재 기능에 필요한 외부 패키지는 없습니다.

프로젝트 루트에서 프로젝트 가상환경으로 실행합니다.

```bash
.venv/bin/python main.py
```

**작성 시점의 `main.py`에는 `cases/unknown_nurse.csv` 경로가 활성화되어 있습니다.**
경로를 바꾸지 않고 실행하면 미등록 간호사 ID 오류와 traceback이 나오고, 검사 미실행 요약이 저장됩니다.

### 기본 근무표 확인

`main.py` 아래쪽의 `if __name__ == "__main__":` 안에서 기본 경로의 주석을 해제하고, 다른 근무표 경로는 주석 처리합니다.
`schedule_path`는 한 줄만 활성화합니다.

```python
schedule_path = project_dir / "data/fixtures/small/base/schedule.csv"
# schedule_path = project_dir / "data/fixtures/small/cases/unknown_nurse.csv"
```

간호사 목록·필요 인원·근무 불가 날짜 경로는 `run_validation()` 안에 있으며 기본 파일을 사용합니다.
실행 출력 중 다음 값을 확인합니다. 각 파일의 첫 행과 규칙별 위반 수도 함께 출력됩니다.

```text
읽은 간호사 행 수: 4
읽은 행 수: 12
읽은 필요 인원 행 수: 9
읽은 근무 불가 날짜 행 수: 1
전체 배정 위반 사건 수: 0
```

결과는 `outputs/small/schedule_assignment_issues.csv`와 `outputs/small/schedule_summary.csv`에 저장됩니다.
상세 CSV는 위반이 없어 헤더만 있고, 요약은 `VALID` / `PASS`, 배정 위반 0건이어야 합니다.

### 입력 오류와 배정 위반 확인

같은 위치의 `schedule_path`를 아래 사례 중 하나로 교체한 뒤 실행합니다.

```python
schedule_path = project_dir / "data/fixtures/small/cases/unknown_nurse.csv"
# schedule_path = project_dir / "data/fixtures/small/cases/forbidden_transition.csv"
```

- `unknown_nurse.csv`: 입력 검사가 N99를 발견해 중단합니다. `unknown_nurse_summary.csv`는 `INVALID` / `NOT_RUN`이고 배정 위반 수는 빈칸입니다. 예외를 다시 발생시키므로 traceback이 나오는 것이 기대 동작입니다.
- `forbidden_transition.csv`: 입력은 통과하고 금지 전환 1건·최소 인원 부족 1건을 찾습니다. 요약은 `VALID` / `FAIL`, 배정 위반 수는 2입니다. 상세 CSV에도 두 사건이 저장됩니다.

배정 위반을 발견한 경우에는 예외 없이 결과 저장까지 진행하므로, 실행 종료 여부와 함께 요약의 `assignment_status`를 확인합니다.
다른 입력 CSV를 수동 확인할 때는 `run_validation()` 안의 해당 경로만 변경합니다. 확인 후에는 기본 경로로 복원합니다.

## 결과 CSV

결과 파일명은 선택한 근무표의 확장자를 제외한 이름으로 정합니다. 예를 들어 `forbidden_transition.csv`를 검사하면 다음 파일을 만듭니다.

```text
outputs/small/forbidden_transition_assignment_issues.csv
outputs/small/forbidden_transition_summary.csv
```

### 배정 위반 상세

`*_assignment_issues.csv`의 한 행은 배정 위반 사건 하나입니다.

```text
rule_id,file,nurse_id,date,end_date,shift,actual,expected,reason
```

- `rule_id`: 위반한 배정 규칙. `file`은 프로젝트 기준의 근무표 상대 경로입니다.
- `nurse_id`, `date`, `end_date`, `shift`: 관련 간호사·날짜·구간·근무조입니다. 인원 부족의 `nurse_id`처럼 특정할 수 없거나 해당하지 않는 값은 빈칸입니다.
- `actual`, `expected`, `reason`: 실제 값, 기준과 위반 이유입니다.

인원 부족은 날짜·근무조당 1사건, 근무 불가 날짜 배정은 간호사·날짜당 1사건으로 셉니다.
연속 근무는 상한을 초과한 전체 연속 구간당 1사건, 금지 전환은 인접한 날짜 쌍당 1사건입니다.
위반 사건 수는 관련 CSV 행 수나 영향을 받은 간호사 수와 다를 수 있습니다.

### 검사 요약

`*_summary.csv`는 헤더와 검사 실행 결과 한 행으로 구성됩니다.

```text
schedule_file,input_status,input_issue_count,assignment_status,assignment_issue_count,input_error
```

| 상황 | `input_status` | `input_issue_count` | `assignment_status` | `assignment_issue_count` |
| --- | --- | --- | --- | --- |
| 입력 정상, 배정 위반 없음 | `VALID` | 0 | `PASS` | 0 |
| 입력 정상, 배정 위반 있음 | `VALID` | 0 | `FAIL` | 발견한 사건 수 |
| CSV 읽기·입력 검사 오류 | `INVALID` | 1 | `NOT_RUN` | 빈칸 |

`schedule_file`은 근무표 상대 경로이며, `input_error`는 입력 오류 메시지입니다. 입력이 유효하면 오류 메시지는 빈칸입니다.
입력 오류를 처음 발견한 시점에 중단하므로 `input_issue_count=1`은 **기록한 첫 오류 한 건**을 뜻합니다. 파일에 있는 전체 오류 수를 센 값은 아닙니다.
`NOT_RUN`의 배정 위반 수는 Python에서 `None`으로 두고 CSV에는 빈칸으로 저장합니다.

같은 이름의 결과 파일은 재실행 시 덮어씁니다. 입력 오류가 나면 상세 CSV는 새로 저장하지 않습니다.
이전 실행의 상세 CSV가 남아 있을 수 있으므로, 해당 실행의 배정 검사 수행 여부는 요약 CSV의 상태로 확인합니다.

## 자동 테스트

프로젝트 루트에서 실행합니다. 수동 확인용 `schedule_path`를 바꾸지 않고 실행할 수 있습니다.

```bash
.venv/bin/python -m unittest discover -s tests -v
```

| 테스트 파일 | 확인하는 내용 |
| --- | --- |
| `test_schedule_input_errors.py` | 미등록 ID, 간호사·날짜 중복과 누락 |
| `test_nurses_input_errors.py` | 행별 열 개수, 필수값, 중복 ID, 선택 열의 빈 값 허용 |
| `test_requirements_input_errors.py` | 정상 입력, 구조·값·날짜·검사 기간·날짜와 근무조 조합 오류 |
| `test_unavailability_input_errors.py` | 정상·헤더만 있는 입력, 구조·필수값·날짜·기간·ID·중복 오류 |
| `test_assignment_results.py` | 기본 근무표와 네 배정 위반 사례의 상세 CSV를 예상 결과와 비교 |
| `test_main_input_errors.py` | 각 CSV 읽기 함수에 오류를 발생시켜 배정 검사·상세 저장 중단과 미실행 요약 저장 확인 |
| `test_validation_summary.py` | 실제 고정 사례 8개를 실행해 요약 CSV의 상태·오류 수·위반 수를 예상 결과와 비교 |

현재 테스트 메서드는 17개이며, 일부 메서드는 여러 하위 사례를 검사합니다. 모두 통과하면 마지막에 `OK`가 나옵니다.
결과 CSV 비교 테스트는 임시 폴더에 저장하므로 `outputs/small/`의 기존 결과를 덮어쓰지 않습니다.
배정 상세 비교에서는 행 순서와 이유 문장 끝의 마침표 차이를 허용합니다.
`expected_summary.csv`의 `expected_schedule_rows`는 참고값이며, 현재 요약 CSV 비교 대상에는 포함하지 않습니다.

## 현재 한계

- 작은 자료 4명 × 3일을 대상으로 구현했습니다. `run_validation()`은 현재 `datasets.small` 설정과 작은 기준 CSV 경로를 사용합니다.
- 자동 테스트는 작성된 고정 사례를 확인합니다. 아직 모든 입력 오류와 규칙 조합을 검증한 것은 아닙니다. 자료 검토 상태도 설정상 `pending_user_review`입니다.
- 기간 밖 이력이 없어 시작일 이전과 종료일 이후로 이어지는 연속 근무·전환은 완전히 판단할 수 없습니다. `PASS`는 기간 내부에서 검사한 가상 규칙을 통과했다는 뜻입니다.
- CSV 입력 오류는 첫 오류만 기록합니다. 설정 파일 읽기·설정 날짜 오류와 결과 저장 실패는 현재 CSV 입력 오류 요약 처리 범위 밖입니다.
- 숙련도·간호사 관계·선호도는 검사하지 않습니다. 근무 시간·공정성 지표도 아직 계산하지 않습니다.
- 대표 데이터, pandas 분석, OR-Tools 생성과 LLM 결과 비교는 아직 구현하지 않았습니다.

## 다음 작업

1. 대표 자료 12명 × 14일의 조건과 예상 집계를 정하고, 정상 근무표가 존재하는지 확인해 파일을 구성합니다.
2. 작은 자료와 대표 자료를 구분해 검사할 수 있도록 설정·입력 경로 선택을 확장합니다.
3. pandas로 자료형·누락·중복·참조 확인, 표 연결과 간호사별·날짜별 집계를 구현합니다.
4. 집계가 원본 행 수·근무 건수와 맞는지 검증하고 분석 CSV와 그래프를 저장합니다.
5. OR-Tools 생성 근무표와 LLM 응답 파일을 공통 형식으로 검사·분석합니다.

향후 사용하는 자료는 다음과 같이 구분합니다.

| 자료 | 목적과 확인 방법 |
| --- | --- |
| 검증용 고정 테스트 자료 | 검사기가 정해진 오류를 찾는지 확인. 실행 전에 정한 기대값과 비교 |
| OR-Tools 생성 근무표 | 제약조건을 표현해 생성한 결과가 규칙을 지키는지 확인하고 배정 분포 분석 |
| LLM 생성 응답 파일 | 테스트용 정답표·검사 결과를 제공하지 않은 별도 문맥에서 생성한 최초 응답의 형식과 규칙 준수 평가 |

LLM은 처음에는 외부에서 받은 응답 파일을 입력으로 사용합니다. 원본과 변환 파일을 구분하고,
형식 변환과 배정 수정, 도구 사용 여부를 기록할 예정입니다. 수정 결과는 최초 결과와 분리합니다.
검사기 검증용 오류 사례는 생성 방식 비교에 포함하지 않으며, 동일한 조건의 생성 결과끼리 비교합니다.
