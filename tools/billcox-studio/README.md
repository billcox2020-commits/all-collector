# BILLCOX 2027 제작 도구

FFmpeg/FFprobe, Python 3.11 이상, Pillow, Noto Sans CJK 한국어 글꼴이 필요합니다. 시스템 글꼴 경로는 `pipeline.py`의 `font`에 지정했습니다.

```sh
python3 pipeline.py archive /path/to/source
python3 pipeline.py render /path/to/review/story.json
python3 pipeline.py convert /path/to/input.mov /path/to/new-output.mp4 --ratio 9:16
python3 studio.py
```

`archive` 기본값은 `private`입니다. SHA-256으로 원본 바이트를 보관하고 파일명으로 분야를 제안합니다. 검토용 입력은 별도 폴더에 추려서 `--visibility review`와 함께 가져오거나, 검토용 이미지와 `access: review`를 명시한 manifest로 편집합니다. Dashboard는 검토 결과물 폴더만 제공합니다. 자체 서버는 한 명이 쓰는 로컬 도구이며 Cloud에서는 소유자 인증 프리뷰로만 노출합니다.

샘플은 AI로 만든 가상 쿠페 사진을 4개 구도로 재편집한 18초 무음 영상입니다. 렌더링 시 9:16 Shorts/Reels, 16:9 롱폼 템플릿, 4:5 게시물/캐러셀, 썸네일, 한국어·영어 SRT와 게시물 초안이 생성됩니다. 대사는 입력 원고에서 타임라인과 SRT를 생성합니다. 번역과 음성 받아쓰기에는 별도 작업이 필요합니다. 기존 영상은 `convert`에서 영상·오디오를 유지하며 새 비율로 인코딩합니다. 촬영 영상의 스틸을 슬라이드로 쓸 경우 manifest 항목에 `at`으로 초 위치를 지정합니다.

공개 ALL COLLECTOR 스냅샷을 읽는 `collector_bridge.py`는 숨김 및 판매 상태와 관리자 수정값을 적용합니다. 사용자가 선별한 로컬 사진과 영어 제목으로 상품 ID가 연결된 초안을 만들고 플랫폼별 UTM을 붙입니다. 상품 ID는 조회용이며 기존 가격이나 상품을 수정하지 않습니다. 대상 사이트에서 UTM을 실제로 기록하려면 측정 도구가 필요합니다.

```sh
python3 collector_bridge.py /path/to/all-collector PRODUCT-ID --title-en "English title" \
  --photo /path/to/review-image.jpg --folder /path/to/new-story --review-url https://example.com/product
python3 pipeline.py render /path/to/new-story/story.json
python3 platform_probe.py
```

계정 읽기 시험은 사전 연결된 읽기 전용 자격 증명으로 실행합니다. 환경 변수는 `BILLCOX_YOUTUBE_TOKEN`, `BILLCOX_INSTAGRAM_TOKEN`, `BILLCOX_META_API_VERSION`이며 코드나 저장소에 값을 넣지 않습니다. 대시보드의 발행 예정일과 승인 상태는 내부 검토 기록입니다. 새 렌더 버전에는 기존 승인 기록을 승계하지 않습니다.
