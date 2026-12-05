# 초기 사업성 검토

| 분야 | 관찰한 사례 | BILLCOX 실험 |
|---|---|---|
| JDM·GT-R·슈퍼카 | Larry Chen은 차량·빌드·현장 방문을 중심으로 자동차 문화를 기록합니다. 국내에서는 모트라인 등 리뷰 채널이 공개 활동 중입니다. | 국내에는 보유·정비 이력, 해외에는 영어 자막을 붙인 한국 JDM 현장과 한 차량의 경과. Shorts 재생 후 롱폼 시청 및 아카이브 이동을 측정합니다. |
| 빈티지·희귀 컬렉션 | 슈프라이즈의 콘텐츠에는 발매·협업 및 문화 행사가 있고, Rose Anvil은 실제 제품의 구조를 보여줍니다. | 1980~2000년대 실물 한 점의 연식·디테일·발굴 기록. 캐러셀 저장, 상품 링크 클릭과 문의를 측정합니다. |
| 복원·소재·커스텀 | Rose Anvil식 소재 관찰과 제품 비교가 형식 참고 사례입니다. | 전·중·후의 조건과 공개 가능한 결과를 비교합니다. 공법 및 배합은 검토 자료에서 분리합니다. |
| AI·브랜드 | AI 활용 분야와 CHESS & FOX 유사 브랜드의 직접 비교는 추가 표본이 필요합니다. | 실제 작업의 시행착오·측정 결과를 제작 사례로 남기고, 반복 반응이 있는 주제로 협업 및 소량 자체 상품을 검토합니다. |

[ Larry Chen](https://www.youtube.com/@LarryChenPhoto) · [슈프라이즈](https://www.youtube.com/@shoe-prize) · [Rose Anvil](https://www.youtube.com/@RoseAnvil)

초기 관심층은 국내 자동차·빈티지 수집자, 영어권 JDM·스니커즈 시청자로 가정합니다. 같은 주제의 한국어·영어 편집본에 동일한 측정 기간을 적용하고, YouTube는 국가·시청 시간·구독자 증가, Instagram은 도달·저장·클릭, 상품 페이지는 UTM 유입·문의·판매를 봅니다. 플랫폼 원시 조회수는 집계 방식이 달라 플랫폼 내 기간 비교에 사용합니다.

국내 기존 판매 채널은 번개장터·후르츠패밀리입니다. 해외는 Instagram에서 영문 상품 페이지와 문의로 연결한 뒤 실측, 상품 상태, 배송비와 반품 조건을 확인합니다. 해외 판매 플랫폼 입점과 협업은 배송·수수료·반품 차감 후 주문당 기여이익을 확인한 뒤 검토합니다.

YouTube 광고 수익 기준은 공식 YPP 문서의 구독자 1,000명과 최근 12개월 유효 공개 시청시간 4,000시간 또는 최근 90일 유효 공개 Shorts 조회수 1,000만 회입니다. 한국의 확대 YPP는 팬 지원·쇼핑의 별도 진입 기준이 있습니다. 2027년 2월 적용 예정인 Shorts 월별 수익 배분 기준과 약관 변경도 운영 전 다시 확인합니다. [YPP](https://support.google.com/youtube/answer/72851), [확대 YPP](https://support.google.com/youtube/answer/13429240), [2027 변경 안내](https://support.google.com/youtube/blog/451804019)

| 연동 경로 | 현재 판단 |
|---|---|
| YouTube Data + Analytics API | Data API는 영상·채널, Analytics는 조회수·시청 시간·구독 등 보고서에 사용합니다. 읽기 접근과 업로드 권한을 분리합니다. 업로드 공개 상태와 프로젝트 감사 요건을 운영 시험에서 확인합니다. |
| Instagram 공식 API | 프로페셔널 계정과 앱 권한 필요. 미디어 읽기·인사이트를 먼저 검사합니다. Reels·캐러셀 게시에는 계정 유형, 승인 권한과 Meta가 읽을 수 있는 미디어 전달 방식이 필요합니다. |
| Meta Business Suite | 내부 운영 및 수동 인사이트 확인 경로입니다. |
| Windsor.ai / Supermetrics | 다채널 BI용으로 비교할 수 있습니다. 스키마와 내보내기 대상, 권한 범위, 총비용은 계정 연결 승인 뒤 시험합니다. |

[YouTube Data](https://developers.google.com/youtube/v3/docs/videos/insert), [YouTube Analytics](https://developers.google.com/youtube/analytics/reference/reports/query), [Instagram 게시](https://developers.facebook.com/documentation/instagram-platform/content-publishing), [Meta Insights](https://developers.facebook.com/docs/insights/overview/), [Windsor.ai](https://windsor.ai/connectors/instagram/), [Supermetrics](https://supermetrics.com/connectors)

이번 렌더링의 유료 구독·외부 API 과금 발생은 확인되지 않았으며, 영상 변환 라이선스 신규 지출은 0원입니다. Cloud 및 저장 서비스의 장기 단가는 산정하지 않았습니다. 월 4개 원본을 만드는 가정에서 원본당 2시간, 시간당 25,000원이면 월 인건비는 200,000원입니다. 실제 운영에서는 상품별 매출에서 매입·배송·수수료·환불을 차감한 기여이익, 콘텐츠별 편집 시간, 저장·클라우드 비용을 별도로 기록합니다. 조회수 기반 광고수익은 실측 전까지 수익 예측에 넣지 않습니다.
