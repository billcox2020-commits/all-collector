# BILLCOX 2027 운영 및 인수인계

BILLCOX 2027 → ALL COLLECTOR의 상품·판매·아카이브 + 콘텐츠 제작 시스템 → YouTube·Instagram·국내외 판매 → 수익·해외 유입 → CHESS & FOX 자체 상품과 브랜드 확장.

작업 상태와 역할은 [handoff.json](handoff.json), 시장 가설 및 비용은 [business.md](business.md)에 기록합니다. 매일 18시 종합 운영 보고에서는 이 기록의 기준 커밋, 검증 결과, 중단 원인과 다음 업무를 참조합니다. 이 저장소는 공개되어 있어 검토용 영상, 개인정보, 복원 공법, 계정 비밀, 구매자 데이터, 비공개 기록은 별도 보관소에 둡니다.

## BLOG & ARCHIVE

`blog/`의 검색과 연도·주제별 타임라인은 명시적으로 선택한 인덱스를 읽습니다. 브랜치의 인덱스에는 공개 선택 건이 0건입니다. 연관 상품 ID는 검토자가 지정할 수 있습니다.

```sh
python3 scripts/blog_archive.py --vault /absolute/private-vault --rss
python3 scripts/blog_archive.py --vault /absolute/private-vault --capture-post 'https://m.blog.naver.com/bnr34_jeff/POST_NUMBER'
python3 scripts/blog_archive.py --vault /absolute/private-vault --backup /path/to/backup.json
python3 scripts/blog_archive.py --vault /absolute/private-vault --export /path/to/reviewed-ids.json --output /path/to/public-index.json
```

백업 manifest 예시는 `{"items":[{"source_url":"https://m.blog.naver.com/bnr34_jeff/123","date":"2004-01-31","title":"보관 제목","body":"원문 텍스트","assets":["post.pdf","photo.jpg","video.mp4"]}]}`입니다. 첨부 경로는 manifest 폴더 기준입니다. PDF·사진·동영상은 원본 바이트를 해시로 보관하며, PDF에서 본문·영상 추출은 별도로 관리합니다. 같은 ID의 RSS, 사용자 백업, 공개 원문 캡처는 각각 보존합니다.

공개 선택 파일은 `{"123":{"excerpt":"공개 승인한 한 줄","product_ids":["ARCHIVE-EXAMPLE"]}}` 형식입니다. 이 파일로 생성된 인덱스는 공개 승인 이후 `blog/public-index.json`에 반영합니다. RSS 재실행은 신규·변경·동일·실패 건수를 냅니다. 원문 캡처는 RSS에 있는 개별 글을 선택하며 접근 가능 여부를 확인합니다. RSS 바깥 과거 글은 백업으로 보강할 수 있습니다. 네이버 블로그 검색 API는 검색 결과 서비스로, 소유 블로그 전체 원본 백업을 위해서는 RSS와 사용자 보유 원본을 활용합니다. [네이버 블로그 검색 API](https://developers.naver.com/docs/serviceapi/search/blog/blog.md), [네이버 글 백업 안내](https://help.naver.com/service/5593/contents/15293?lang=ko)

## 배포 및 에이전트

GitHub 브랜치에서 작업을 읽고, 변경 시 결과와 검증 근거를 담당 항목에 남깁니다. FOX는 원본 제공과 최종 승인, CHESS는 스토리와 검수, Codex는 개발과 기술 검증, Dot은 정리 및 성과·일정 확인을 맡습니다. 계정 사용 권한, 대외 게시, 상품 등록·삭제·가격 변경, 유료 가입, 운영 영향 변경은 FOX 승인이 적용됩니다.

배포 전에 네이버 인덱스 공개 승인, 모바일 메뉴·검색, 기존 ALL COLLECTOR 상품 페이지 및 수집 회귀 검사를 확인합니다. GitHub Pages 운영 브랜치로 병합하기 전에는 별도 브랜치에서 검사합니다.
