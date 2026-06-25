# 온반(Onban) 주문 시스템

엄마의 정성처럼 따뜻한 집밥 반찬 배달 주문 웹앱.
설계서 `온반_詳細設計書_日本語版_v2` 기준 구현 (Express + MySQL + SSE).

## 구성

| 파일 | 역할 |
|---|---|
| `index.html` | 포털(SCR-001) — 도선 카드 3종 + 관리자 PW 게이트 |
| `onban01.html` | 고객 주문 SPA — 메뉴/장바구니/결제/주문내역 |
| `menu-manager.html` | 관리자 — 메뉴·재고 등록 / 주문관리(배지) / 설정 |
| `server/server.js` | Express REST API(22개) + SSE + MySQL 풀 + 스키마 자동생성/마이그레이션 |
| `gas/sms_proxy4onban.gs` | Solapi 알림톡/SMS 발송 프록시 (HMAC-SHA256) |
| `gas/onban_sheet.gs` | 주문자 정보 Google Sheets 등록 |
| `assets/theme.css` | 공통 테마 (teal/amber, Noto Sans KR) |

## 로컬 실행

```bash
# 1) 의존성 설치
npm install

# 2) 환경변수
cp .env.example .env      # MySQL 접속정보·ADMIN_PW 입력

# 3) MySQL 준비 (예: Docker)
docker run -d --name onban-db -e MYSQL_ROOT_PASSWORD=pw -e MYSQL_DATABASE=onban -p 3306:3306 mysql:8

# 4) 서버 기동 (스키마 자동 생성)
npm start
# → http://localhost:3000
```

기동 시 `initDB()`가 `orders / daily_menus / menus / customers / settings / access_log` 테이블을 자동 생성하고 기본 설정을 시드합니다.

## 사용 순서

1. 포털(`/`)에서 **관리자 메뉴** → 비밀번호(`ADMIN_PW`, 기본 `onban1234`) 입력
2. 관리자 화면에서 오늘 날짜 **메뉴·재고 등록 → 저장**
3. 포털 → **고객 메뉴**에서 주문 → 장바구니 → 주문확정 → 계좌이체 안내
4. 관리자 **주문 관리** 탭에서 접수 → 배송확정 → 배송완료 처리, 답변

## 핵심 비즈니스 규칙 (설계서 §3.1)

- 금액 단위: **천원** (DB `total`/`price`는 천원 단위, 화면은 원으로 환산 표시)
- 배송료: 매장픽업 외 + 상품합계 ≥ 20천원 → **+1천원**, 그 외 0
- 2만원 미만 제약: 매장픽업 외 + 상품합계 < 20천원 → 주문/재주문 불가
- 재주문: 신규 주문 생성 + 원주문 취소(취소 시 재고 복원)
- 실시간: SSE 푸시 + 클라이언트 500ms 디바운스 재렌더, 5s 자동재접속

## 배포 (Railway)

- GitHub push → Railway 자동 배포 (별도 CI/CD 없음)
- Railway MySQL 플러그인 추가 시 `MYSQL_URL` 자동 주입 → 서버가 인식
- 환경변수 `ADMIN_PW`, `ADMIN_PHONE` 설정 권장

## 알림(GAS) 연동

`gas/` 두 파일을 Google Apps Script에 각각 배포(웹앱) 후,
- `sms_proxy4onban.gs` 배포 URL을 관리자 **설정 → GAS 알림 프록시 URL**에 입력
- Apps Script 스크립트 속성에 `SOLAPI_API_KEY / SOLAPI_API_SECRET / SENDER` 등록
- 미설정 시 알림은 자동 스킵되며 주문 기능은 정상 동작

## 미구현 (To-Be, 설계서 §10)

QR 테이블오더 / 멀티테넌트 SaaS는 현 시스템 범위 밖.
