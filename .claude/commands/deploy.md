배포 전 점검을 해줘. 실제 배포 명령은 내가 "배포해"라고 할 때만 실행해.

1. 코드 · site 폴더에 API 키가 직접 적혀 있지 않은지 (sk- 패턴 검색, 값은 출력 금지)
2. `node scripts/build-site.js` 통과 여부
3. 비용 안전장치(_cache, RATE_LIMIT, DAILY_AI_LIMIT)와 "재미로 보는 운세" 문구가 그대로인지
4. 제휴 링크가 있으면 대가 표시 문구(affiliate_notice)가 있는지
5. OpenAI 결제 화면에서 월 사용 한도를 설정했는지 사용자에게 확인 (공개 사이트라 필수)

그 다음 `bash scripts/deploy.sh`(맥은 scripts/mac/deploy.sh) 한 번이면 된다고 안내해줘.
